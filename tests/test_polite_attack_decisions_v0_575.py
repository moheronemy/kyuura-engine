"""v0.575（docs/polite-attack-decisions-v0.575.md）: お上品攻撃（PMCG5-074）の減らす量を、場のポケモンに順に与えるダメージ・前の要素がダメージを与えたあとのダメージ・返すダメージでも選べる。"""

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import IllegalActionError
from tests import helpers as H
from tests.log_audit import observation_problems, s2a_problems, serialization_problems

POLITE = "PMCG5-074"
GRASS, PSYCHIC, LIGHTNING = "PMCG1-097", "PMCG1-101", "PMCG1-100"
URSARING = {"card": "neo4-096", "evolved_from": ["neo2-048"], "energy": [H.WATER, H.WATER]}  # わるいリングマ
CROBAT = {"card": "neo4-012", "evolved_from": ["PMCG4-002", "PMCG4-009"], "energy": [GRASS, GRASS]}
IVYSAUR = {"card": "PRN-039", "evolved_from": ["PMCG1-001"], "energy": [GRASS, GRASS]}  # わるいフシギソウ
HITMONCHAN = {"card": "PMCG5-054", "energy": [H.FIGHTING]}  # R団のエビワラー
MEWTWO = {"card": "neo4-068", "energy": [PSYCHIC, LIGHTNING]}  # ひかるミュウツー
HEADS, TAILS = CoinSide.HEADS, CoinSide.TAILS
SETS = (None, "CS-KYUURA-PLAY-TR171")


def board(active, opponent=H.CHANSEY, *, mine=(), theirs=(), key=None):
    side = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 3}
    state = H.build_test_state([{**side, "active": active, "bench": list(mine), "hand": [POLITE]}, {**side, "active": opponent, "bench": list(theirs)}], turn_number=7, seed=1)
    if key is not None:
        state.conventions = C.registered_identity((key, 1))
    return apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", POLITE)[0]))


def damages(state, player):
    p = state.players[player]
    return [q.damage for q in p.in_play()]


class Case(unittest.TestCase):
    def asked(self, state, player, options):
        """減らす量の決定が出ていて、保存・読み直しができる。読み直した状態を返す。"""
        d = state.decision
        self.assertEqual((d.kind, d.player, d.options, d.min_choices, d.max_choices), ("damage_reduction", player, options, 1, 1))
        self.assertEqual((check_invariants(state), observation_problems(state), serialization_problems(state)), ([], [], []))
        with self.assertRaises(IllegalActionError):
            apply_command(state, ResolveDecision(1 - player, d.id, (0,)))
        return SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state

    def answer(self, state, *choices):
        state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, choices))
        self.assertEqual((check_invariants(state), s2a_problems(state)), ([], []))
        return state


class ListedDamageTest(Case):
    def test_brawl(self):
        """「だいらんとう」: 相手の対戦ポケモンへのダメージだけを小さくできる。自分のポケモン・控えへのダメージは、そのまま。"""
        for key in SETS:
            for amount in (0, 10, 20):
                with self.subTest(key=key, amount=amount):
                    state = H.with_coin_results(board(URSARING, mine=[H.CHANSEY], theirs=[H.CHANSEY], key=key), HEADS, HEADS, HEADS, HEADS)
                    asked = self.asked(apply_command(state, UseAttack(0, 1)), 0, (0, 10, 20))
                    coins = sum(e["kind"] == "coin_flip" for e in asked.log)
                    done = self.answer(asked, amount)
                    self.assertIsNone(done.decision)
                    self.assertEqual((damages(done, 0), damages(done, 1)), ([20, 20], [20 - amount, 20]))
                    self.assertEqual(sum(e["kind"] == "coin_flip" for e in done.log), coins)  # 投げ直さない

    def test_not_asked_when_the_active_is_not_hit(self):
        state = H.with_coin_results(board(URSARING, theirs=[H.CHANSEY]), TAILS, TAILS, HEADS)
        done = apply_command(state, UseAttack(0, 1))
        self.assertIsNone(done.decision)

    def test_shell_armor_after_the_reduction(self):
        """減らす量を決めてから、受ける側が［シェルアーマー］を使うかを選ぶ。決めた量は、そのあとも残る。"""
        cloyster = {"card": "GD2-007", "evolved_from": ["GD2-006"]}
        state = H.with_coin_results(board(URSARING, cloyster), HEADS, HEADS)
        asked = self.asked(apply_command(state, UseAttack(0, 1)), 0, (0, 10, 20))
        for amount in (0, 10):
            with self.subTest(amount=amount):
                second = self.answer(asked, amount)
                d = second.decision
                self.assertEqual((d.kind, d.player, check_invariants(second)), ("damage_option", 1, []))
                self.assertEqual(self.answer(second).players[1].active.damage, 20 - amount)
                self.assertLess(self.answer(second, *d.options).players[1].active.damage, 20 - amount)

    def test_dark_drain_heals_the_dealt_amount(self):
        """「ダークドレイン」: 小さくしたあとの、与えたダメージの合計ぶんを回復する。"""
        for key in SETS:
            with self.subTest(key=key):
                state = H.with_coin_results(board({**CROBAT, "damage": 50}, theirs=[H.CHANSEY], key=key), HEADS, HEADS)
                asked = self.asked(apply_command(state, UseAttack(0, 0)), 0, (0, 10))
                for amount in (0, 10):
                    done = self.answer(asked, amount)
                    self.assertEqual((done.players[0].active.damage, damages(done, 1)), (50 - 20 + amount, [10 - amount, 10]))

    def test_chosen_by_the_opponent(self):
        """わるいフシギソウの「みだれうち」: 相手が選んだ数だけのダメージを、対戦ポケモンの分だけ小さくできる。"""
        state = apply_command(board(IVYSAUR, theirs=[H.CHANSEY]), UseAttack(0, 0))
        active = state.players[1].active.pokemon_id
        while state.decision.kind != "damage_reduction":
            self.assertEqual(state.decision.player, 1)
            state = self.answer(state, active if active in state.decision.options else state.decision.options[0])
        asked = self.asked(state, 0, state.decision.options)
        total = asked.decision.options[-1]
        self.assertEqual(damages(self.answer(asked, total), 1)[0], 0)
        self.assertEqual(damages(self.answer(asked, 0), 1)[0], total)


class LaterElementTest(Case):
    def test_two_damages_to_the_active(self):
        """エレブー（ES2-017）の「かみなりショック」: ワザのダメージと、マーカーの分のダメージを別々に受ける続行規約（HR1）のもとで、それぞれの量を選べる。"""
        state = board({"card": "ES2-017", "energy": [LIGHTNING] * 3}, {"card": H.CHANSEY, "markers": ["lightning_rod"]}, theirs=[H.CHANSEY], key="CS-KYUURA-PLAY-TR171")
        first = self.asked(apply_command(state, UseAttack(0, 1)), 0, (0, 10))
        for own in (0, 10):
            second = self.asked(self.answer(first, own), 0, (0, 10, 20))
            self.assertEqual(damages(second, 1), [10 - own, 0])
            for marked in (0, 10, 20):
                with self.subTest(own=own, marked=marked):
                    done = self.answer(second, marked)
                    self.assertEqual((done.decision, damages(done, 1)), (None, [30 - own - marked, 0]))


class ReturnedDamageTest(Case):
    def countered(self, active, coins, *, opponent=None, key=None, attack=0):
        """プレイヤー 0 の ``active`` が構えのワザを使い、プレイヤー 1 のエビワラーが「ジャブ」（20）を使う。"""
        opponent = opponent or {"card": H.HITMONCHAN, "energy": [H.FIGHTING]}
        state = apply_command(board(active, opponent, key=key), UseAttack(0, 0))
        return apply_command(H.with_coin_results(state, *coins), UseAttack(1, attack))

    def test_cross_counter(self):
        for key in SETS:
            asked = self.asked(self.countered(HITMONCHAN, (HEADS,), key=key), 0, (0, 10, 20, 30, 40))
            self.assertEqual(asked.players[1].active.damage, 0)  # まだ返していない
            for amount in asked.decision.options:
                with self.subTest(key=key, amount=amount):
                    done = self.answer(asked, amount)
                    self.assertIsNone(done.decision)
                    self.assertEqual((damages(done, 0), damages(done, 1), done.current_player), ([20], [40 - amount], 0))
                    self.assertEqual([sum(e["kind"] == k for e in done.log) for k in ("retaliation", "coin_flip")], [1, 1])  # コイン・返す処理は 1 回だけ
                    self.assertEqual([sum(state.cards[c].card_id == POLITE for c in state.players[0].hand) for state in (done,)], [1])  # 相手の番の終わりに手札へ

    def test_cross_counter_tails(self):
        done = self.countered(HITMONCHAN, (TAILS,))
        self.assertEqual((done.decision, damages(done, 1)), (None, [0]))

    def test_the_holder_may_be_knocked_out(self):
        """「きぜつ」するしないにかかわらず返す。減らす量も選べる。"""
        asked = self.asked(self.countered({**HITMONCHAN, "damage": 40}, (HEADS,)), 0, (0, 10, 20, 30, 40))
        done = self.answer(asked, 40)
        self.assertEqual((damages(done, 1), [e["player"] for e in done.log if e["kind"] == "knock_out"]), ([0], [0]))

    def test_knock_out_by_the_returned_damage(self):
        """返すダメージで相手がきぜつするかを、減らす量で選べる。"""
        opponent = {"card": H.HITMONCHAN, "energy": [H.FIGHTING], "damage": 40}
        asked = self.countered(HITMONCHAN, (HEADS,), opponent=opponent)
        self.assertEqual([[e["player"] for e in self.answer(asked, amount).log if e["kind"] == "knock_out"] for amount in (0, 10, 30, 40)], [[1], [1], [], []])

    def test_reflect_shield(self):
        asked = self.asked(self.countered(MEWTWO, (HEADS,)), 0, (0, 10, 20, 30, 40))  # 20 と、弱点の 2 倍
        self.assertEqual([damages(self.answer(asked, amount), 1) for amount in asked.decision.options], [[40], [30], [20], [10], [0]])
        self.assertEqual(damages(self.answer(asked, 0), 0), [0])


if __name__ == "__main__":
    unittest.main()
