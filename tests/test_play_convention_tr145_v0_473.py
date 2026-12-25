"""v0.473（docs/play-convention-tr145-v0.473.md）: ワザで手札からベンチに出したポケモンにも、「ロケット団の爆発ジム」のコインを投げる（HB1）プレイ用の続行規約 PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1
（開発用の集合 CS-KYUURA-PLAY-TR145@1）。

利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HB1, W, HD, TL = "UNRESOLVED_ATTACK_HAND_BENCH_REACTION", H.WATER, H.CoinSide.HEADS, H.CoinSide.TAILS
URSARING, TEDDIURSA, HOUNDOOM, HOUNDOUR, GYM, MAGCARGO, ENTEI = "neo4-096", "neo2-048", "neo4-229", "neo2-039", "PMCG6-092", "neo4-023", "neo3-010"
RHYDON = {"card": "PMCG5-055", "evolved_from": "PMCG5-049"}  # タケシのサイドン［ベンチガード］


def board(key, attack="provoke", *, theirs=(H.RATTATA, H.CHANSEY), mine=(H.HITMONCHAN,), opponent=H.CHANSEY, bench=(), gym=True):
    """プレイヤー 0 が爆発ジムを出したあと。``theirs``・``mine`` は手札。"""
    user = {"card": URSARING, "evolved_from": TEDDIURSA, "energy": [W, W]} if attack == "provoke" else {"card": HOUNDOOM, "evolved_from": HOUNDOUR, "energy": ["neo1-094"] * 3}
    state = H.build_test_state([{"active": user, "bench": [H.CHANSEY], "hand": [GYM, *mine], "deck": [W] * 9}, {"active": opponent, "bench": list(bench), "hand": list(theirs), "deck": [W] * 9}], turn_number=7)
    state = under(state, key)
    return apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", GYM)[0])) if gym else state


def use(state, *answers, sides=()):
    """ワザを使い、手札から出すカードの決定に ``answers``（選ぶカードの位置の並び）で答える。"""
    state = apply_command(state, UseAttack(0, 0))
    for picks in answers:
        d = state.decision
        state = apply_command(H.with_coin_results(state, *sides) if sides else state, ResolveDecision(d.player, d.id, tuple(d.options[i] for i in picks)))
        sides = ()
    return state


def after_look(state):
    log = [dict(e) for e in state.log]
    return log[max(i for i, e in enumerate(log) if e["kind"] == "look_at_hand") + 1:]


class MinefieldTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 145, "0.473.0", "PC-MINEFIELD-ON-ATTACK-HAND-BENCH", (HB1,)
    DOC, SHEET, CARDS = "play-convention-tr145-v0.473", "play-stop-decision-sheet-v0.470.md", (URSARING, HOUNDOOM, GYM)

    def stops(self):
        return [(attack, lambda key, attack=attack: board(key, attack), UseAttack(0, 0), HB1) for attack in ("provoke", "howl")]

    def test_one_coin_for_each_pokemon(self):
        for sides, damages in (((TL, HD), [20, 0]), ((HD, TL), [0, 20]), ((TL, TL), [20, 20]), ((HD, HD), [0, 0])):
            with self.subTest(sides=sides):
                state = use(board(tr(145)), (0, 1), sides=sides)
                self.assertEqual([p.damage for p in state.players[1].bench], damages)
                expected = [k for face in sides for k in ("attack_bench_from_hand", "convention_applied", "coin_flip", *(["stadium_damage"] if face is TL else []))]
                self.assertEqual([e["kind"] for e in after_look(state)], expected)
                self.assertEqual({e["player"] for e in after_look(state) if e["kind"] == "coin_flip"}, {1})  # 持ち主が投げる
                self.assertEqual([(r["player"], r["target_owner"], r["pokemon_id"], r["card"]) for r in records(state, self.CONV)],
                                 [(0, 1, p.pokemon_id, state.stadium.card) for p in state.players[1].bench])
                self.audited(state)

    def test_the_other_player_places_on_my_bench(self):
        state = use(board(tr(145)), ())
        self.assertEqual((records(state, self.CONV), state.decision.player), ([], 1))
        done = use(board(tr(145)), (), (0,))
        state = H.with_coin_results(state, TL)
        done = apply_command(state, ResolveDecision(1, state.decision.id, state.decision.options[:1]))
        self.assertEqual((done.players[0].bench[-1].damage, [e["player"] for e in after_look(done) if e["kind"] == "coin_flip"]), (20, [0]))
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["target_owner"]), (0, 0))
        self.audited(done)

    def test_howl_flips_before_the_switch(self):
        for side in (HD, TL):
            with self.subTest(side=side):
                done = use(board(tr(145), "howl"), (0,), sides=(side,))
                kinds = [e["kind"] for e in after_look(done)]
                self.assertLess(kinds.index("coin_flip"), kinds.index("forced_switch"))
                self.assertEqual((done.cards[done.players[1].active.card].card_id, done.players[1].active.damage), (H.RATTATA, 20 if side is TL else 0))
                self.audited(done)

    def test_scenes_that_still_stop(self):
        magcargo = {"card": MAGCARGO, "evolved_from": "neo3-008"}
        for name, options in (("hot_plate", {"opponent": magcargo}), ("bench_guard", {"bench": (RHYDON,)})):
            for attack in ("provoke", "howl"):
                with self.subTest(name=name, attack=attack):
                    with self.assertRaises(UnsupportedError) as caught:
                        apply_command(board(tr(145), attack, **options), UseAttack(0, 0))
                    self.assertEqual(caught.exception.code, HB1)
        asked = use(board(tr(145), theirs=(ENTEI, H.RATTATA)))
        entei = next(u for u in asked.decision.options if asked.cards[u].card_id == ENTEI)
        self.assertEqual((asked.decision.context_value("unresolved_choices"), asked.decision.context_value("unresolved_code")), ((entei,), HB1))

    def test_without_the_gym_nothing_changes(self):
        for attack, answers in (("provoke", ((0, 1), (0,))), ("howl", ((0,),))):
            with self.subTest(attack=attack):
                done = [use(board(tr(n), attack, gym=False), *answers) for n in (144, 145)]
                self.assertEqual(*[[dict(e) for e in state.log] for state in done])
                self.assertEqual(records(done[1], self.CONV), [])

    def game(self, *sides):
        """正式な対戦開始からの局: 「ちょうはつ」で、おたがいに 1 匹以上を出す。"""
        g = Game((deck({TEDDIURSA: 4, URSARING: 4, GYM: 4, H.CHANSEY: 4}), deck({H.CHANSEY: 4, H.RATTATA: 4})), ((TEDDIURSA, URSARING, GYM, H.CHANSEY, W), (H.CHANSEY, H.RATTATA, H.RATTATA)),
                 conventions="CS-KYUURA-PLAY-TR145@1")
        g.place(0, TEDDIURSA).place(1, H.CHANSEY).start().attach(0).end(2).evolve(0, URSARING).trainer(0, GYM).do(UseAttack(0, 0))
        g.state = H.with_coin_results(g.state, *sides)
        d = g.state.decision
        g.do(ResolveDecision(d.player, d.id, d.options[:2]))
        return g.answer_all().end(2).state

    def test_log_audit_from_the_start(self):
        for sides in ((TL, HD, TL), (HD, TL, HD)):
            with self.subTest(sides=sides):
                done = self.game(*sides)
                self.assertEqual(len(records(done, self.CONV)), 3)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game(TL, HD, TL)
        at = lambda log: position(log, convention=self.CONV)
        edit = lambda **fields: lambda log: log[at(log)].update(fields)
        for label, change in (("player", edit(player=1)), ("source", edit(source=f"{HOUNDOOM}#0")), ("owner", edit(target_owner=1)), ("pokemon", edit(pokemon_id=99)), ("card", edit(card=0)),
                              ("no_coin", lambda log: log.pop(at(log) + 1)), ("side", lambda log: log[at(log) + 1].update(result="heads")), ("no_damage", lambda log: log.pop(at(log) + 2)),
                              ("no_record", lambda log: log.pop(at(log)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
