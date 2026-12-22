"""v0.371（docs/bench-guard-entry-v0.371.md）: 手札からベンチに出したポケモンが［ヒートプレート］・ロケット団の爆発ジムのダメージを受けるとき、控えのタケシのサイドンの［ベンチガード］を
使うかを聞く（エンジンの未対応の直し。どの規約集合でも同じ動作）。"""

from __future__ import annotations

import unittest
from dataclasses import replace

from kyuura_engine import Phase, PlayBasicToBench, PlayTrainer, ResolveDecision, UnsupportedError, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from kyuura_engine.decisions import BENCH_GUARD
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS
RHYDON = {"card": H.BROCKS_RHYDON, "evolved_from": H.BROCKS_RHYHORN, "played_turn": 1, "evolved_turn": 3}
MAGCARGO, SLUGMA, ENTEI = "neo4-023", "neo3-008", "neo3-010"  # わるいマグカルゴ（［ヒートプレート］）・エンテイ（［おたけび］）
THEIRS = {"played_turn": 2, "evolved_turn": 4}  # プレイヤー 1 の場のポケモン（番の偶奇）
PLATE = {"card": MAGCARGO, "evolved_from": SLUGMA, **THEIRS}


def board(bench=(RHYDON,), *, plate=True, minefield=False, hand=(H.RATTATA,), sides=(), key=C.DEFAULT_SET, their_bench=(), active=H.CHANSEY):
    state = H.build_test_state([{"active": active, "bench": list(bench), "hand": list(hand), "deck": [H.WATER] * 12},
                                {"active": PLATE if plate else H.CHANSEY, "bench": list(their_bench), "deck": [H.WATER] * 12}], turn_number=5)
    if minefield:
        state = H.build_test_state([{"active": active, "bench": list(bench), "hand": [H.ROCKETS_MINEFIELD_GYM, *hand], "deck": [H.WATER] * 12},
                                    {"active": PLATE if plate else H.CHANSEY, "bench": list(their_bench), "deck": [H.WATER] * 12}], turn_number=5)
        state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.ROCKETS_MINEFIELD_GYM)[0]))
    return under(H.with_coin_results(state, *sides) if sides else state, key)


def put(state, card=H.RATTATA):
    return apply_command(state, PlayBasicToBench(0, H.uids(state, 0, "hand", card)[0]))


def pick(state, *choices):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, tuple(choices)))


def damages(state, player=0):
    return [p.damage for p in state.players[player].bench]


def since(old, new, *kinds):
    return [e["kind"] for e in new.log[len(old.log):] if e["kind"] in kinds]


class BenchGuardEntryTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((check_invariants(state), s2a_problems(state), observation_problems(state)), ([], [], []))
        self.assertEqual(snap(S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state))).state), snap(state))

    def asked(self, state, card=H.RATTATA):
        mid = put(state, card)
        self.assertEqual((mid.decision.kind, mid.decision.player, mid.decision.min_choices), (BENCH_GUARD, 0, 0))
        self.audited(mid)
        return mid

    def test_hot_plate(self):
        for key in (C.DEFAULT_SET, tr(77)):
            for use, expected in ((False, [0, 10]), (True, [10, 0])):
                with self.subTest(key=key[0], use=use):
                    mid = self.asked(board(key=key))
                    self.assertEqual((mid.decision.options, mid.decision.max_choices), ((mid.players[0].bench[0].pokemon_id,), 1))
                    done = pick(mid, *(mid.decision.options if use else ()))
                    self.assertEqual((damages(done), done.phase, done.decision), (expected, Phase.MAIN, None))
                    self.audited(done)

    def test_minefield(self):
        """コインが先。「おもて」なら聞かない。「うら」なら、20 のうちの 10 をかわりに受けられる。"""
        for use, expected in ((False, [0, 20]), (True, [10, 10])):
            state = board(plate=False, minefield=True, sides=(TL,))
            mid = self.asked(state)
            self.assertEqual(since(state, mid, "coin_flip", "stadium_damage"), ["coin_flip"])
            done = pick(mid, *(mid.decision.options if use else ()))
            self.assertEqual((damages(done), since(state, done, "coin_flip")), (expected, ["coin_flip"]))
            self.audited(done)
        heads = put(board(plate=False, minefield=True, sides=(HD,)))
        self.assertEqual((heads.decision, damages(heads)), (None, [0, 0]))

    def test_two_rhydon_take_all_of_the_minefield(self):
        mid = self.asked(board((RHYDON, RHYDON), plate=False, minefield=True, sides=(TL,)))
        self.assertEqual(mid.decision.max_choices, 2)
        done = pick(mid, *mid.decision.options)
        self.assertEqual(damages(done), [10, 10, 0])
        self.audited(done)

    def test_both_at_the_same_time(self):
        """［ヒートプレート］と爆発ジムは、番のプレイヤーが順番を選び、ダメージごとに聞く。"""
        for order in (0, 1):
            with self.subTest(order=order):
                state = board(minefield=True, sides=(TL,))
                current = pick(put(state), order)
                asked = 0
                while current.decision is not None:
                    self.assertEqual(current.decision.kind, BENCH_GUARD)
                    self.audited(current)
                    current, asked = pick(current, *current.decision.options), asked + 1
                self.assertEqual((asked, damages(current)), (2, [20, 10]))
                self.audited(current)

    def test_entry_power_follows(self):
        """爆発ジムだけなら、今までと同じ順で、そのあとに場に出たときの特殊能力（［おたけび］）の機会が来る。"""
        mid = self.asked(board(plate=False, minefield=True, sides=(TL,), hand=(ENTEI,)), ENTEI)
        after = pick(mid)
        self.assertEqual((after.decision.kind, damages(after)), ("entry_power", [0, 20]))
        self.audited(after)
        plain = put(board((), plate=False, minefield=True, sides=(TL,), hand=(ENTEI,)), ENTEI)
        self.assertEqual((plain.decision.kind, plain.decision.options), ("entry_power", plain.decision.options))

    def test_guard_can_save_or_knock_out(self):
        """HP 30 のディグダは、使えば残る。残りHP 10 のサイドンは、かわりに受けるときぜつする。"""
        state = board(minefield=True, sides=(TL,), hand=(H.DIGLETT,))
        lost = pick(put(state, H.DIGLETT), 0)
        while lost.decision is not None and lost.decision.kind == BENCH_GUARD:
            lost = pick(lost)
        self.assertEqual(since(state, lost, "knock_out"), ["knock_out"])
        self.audited(lost)
        weak = self.asked(board(({**RHYDON, "damage": 70},)))
        done = pick(weak, *weak.decision.options)
        self.assertEqual(since(weak, done, "bench_guard", "knock_out"), ["bench_guard", "knock_out"])
        self.audited(done)

    def test_knocked_out_guard_before_another_reaction(self):
        """先のダメージをかわりに受けたサイドンの残りHPがなくなり、同じ時点の反応が残るなら、その答えだけを受け付けない（RA1）。使わない答えは選べる。"""
        first = pick(put(board(({**RHYDON, "damage": 70},), minefield=True, sides=(TL,))), 0)
        before = snap(first)
        with self.assertRaises(UnsupportedError) as caught:
            pick(first, *first.decision.options)
        self.assertEqual((caught.exception.code, snap(first)), ("UNRESOLVED_REACTION_AFTER_KNOCKOUT", before))
        self.assertEqual(pick(first).decision.kind, BENCH_GUARD)

    def test_nothing_is_asked_without_a_usable_power(self):
        """サイドンがいない・バトル場にいる・出したのがサイドンでない控えだけなら、聞かずに進む。"""
        for bench, active in (((), H.CHANSEY), ((H.CHANSEY,), H.CHANSEY), ((), RHYDON)):
            done = put(board(bench, active=active))
            self.assertEqual((done.decision, damages(done)[-1]), (None, 10))

    def test_erikas_perfume(self):
        """エリカの香水で相手にベンチへ出させたときは、出したポケモンの持ち主（相手）が決める。トレーナーは 1 度だけ使い終える。"""
        for minefield, sides in ((False, ()), (True, (TL, TL))):
            with self.subTest(minefield=minefield):
                hand = [H.ERIKAS_PERFUME] + [H.ROCKETS_MINEFIELD_GYM] * minefield
                state = H.build_test_state([{"active": H.CHANSEY if minefield else {**PLATE, "played_turn": 1, "evolved_turn": 3}, "hand": hand, "deck": [H.WATER] * 12},
                                            {"active": H.CHANSEY, "bench": [{**RHYDON, **THEIRS}], "hand": [H.RATTATA, H.RATTATA], "deck": [H.WATER] * 12}], turn_number=5)
                if minefield:
                    state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.ROCKETS_MINEFIELD_GYM)[0]))
                    state = H.with_coin_results(state, *sides)
                current = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.ERIKAS_PERFUME)[0]))
                current = pick(current, *current.decision.options)
                asked = 0
                while current.decision is not None:
                    self.assertEqual((current.decision.kind, current.decision.player), (BENCH_GUARD, 1))
                    self.audited(current)
                    current, asked = pick(current, *current.decision.options), asked + 1
                self.assertEqual((asked, damages(current, 1)), (2, [20, 10, 10] if minefield else [20, 0, 0]))
                self.assertEqual((since(state, current, "discard_trainer"), current.phase), (["discard_trainer"], Phase.MAIN))
                self.audited(current)

    def test_waiting_decision_is_checked(self):
        mid = put(board())
        for label, change in (("options", {"options": (99,)}), ("max", {"max_choices": 2}), ("player", {"player": 1})):
            with self.subTest(label=label):
                bad = mid.clone()
                bad.decision = replace(bad.decision, **change)
                self.assertNotEqual(check_invariants(bad), [])

    def test_rainbow_energy_is_still_unsupported(self):
        """ほかの、ワザでないダメージ（特殊エネルギーなど）は、今までどおりエンジンの未対応。"""
        from kyuura_engine import AttachEnergy

        state = board((H.RATTATA, RHYDON), plate=False, hand=(H.RAINBOW_ENERGY,))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, AttachEnergy(0, state.players[0].hand[0], state.players[0].bench[0].card))
        self.assertEqual(caught.exception.code, "UNSUPPORTED_BENCH_GUARD_OUTSIDE_ATTACK")

    def game(self):
        """正式な対戦開始からの局: 控えのサイホーンがサイドンに進化したあと、爆発ジムの場にコラッタを出す（「うら」）。"""
        g = Game((deck({H.CHANSEY: 4, H.BROCKS_RHYHORN: 4, H.BROCKS_RHYDON: 4, H.RATTATA: 4, H.ROCKETS_MINEFIELD_GYM: 4}), deck({H.CHANSEY: 4})),
                 ((H.CHANSEY, H.BROCKS_RHYHORN, H.BROCKS_RHYDON, H.RATTATA, H.ROCKETS_MINEFIELD_GYM), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR77@1")
        g.place(0, H.CHANSEY, (H.BROCKS_RHYHORN,)).place(1, H.CHANSEY).start().end(2)
        from kyuura_engine import EvolvePokemon

        g.do(EvolvePokemon(0, g.uid(0, H.BROCKS_RHYDON), g.state.players[0].bench[0].pokemon_id)).trainer(0, H.ROCKETS_MINEFIELD_GYM)
        g.state = H.with_coin_results(g.state, TL)
        g.do(PlayBasicToBench(0, g.uid(0, H.RATTATA)))
        return g.answer().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual(damages(done), [10, 10])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        at = lambda log, kind: position(log, kind=kind)
        for label, change in (("amount", lambda log: log[at(log, "stadium_damage")].update(amount=20, total_damage=20)), ("no_guard", lambda log: log.pop(at(log, "bench_guard"))),
                              ("other_guard", lambda log: log[at(log, "stadium_damage")].update(bench_guard=((99, 10),))),
                              ("twice", lambda log: log[at(log, "stadium_damage")].update(bench_guard=((2, 10), (2, 10)), amount=0, total_damage=0))):
            with self.subTest(label=label):
                self.assertTrue(log_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
