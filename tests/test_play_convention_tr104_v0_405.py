"""v0.405（docs/play-convention-tr104-v0.405.md）: ワザの効果を受けない相手に「ペイント」を使うとき、コインは説明どおり投げ、結果は使わない（HC3）プレイ用の続行規約
PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR104@1。v0.268 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, Retreat, UseAttack, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_barrier_chosen_effect_coin_v0_218 as B
from tests import test_play_convention_tr21_v0_268 as T21
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HC3, HD, TL, GASTLY = T21.HC3, H.CoinSide.HEADS, H.CoinSide.TAILS, "PMCG3-029"
SMEARGLE, W, DRATINI, DRAGONAIR, DRAGONITE = "PRN-029", H.WATER, "PMCG1-065", "neo4-093", "neo4-094"  # ドーブル・ミニリュウ・やさしいハクリュー・やさしいカイリュー（ひかりのはどう）


def board(key, side=HD):
    """6 番のやさしいカイリューの「ひかりのはどう」（ゴースに 40）のあと、7 番にゴースがにげて、控えのドーブルが出たところ。"""
    state = H.build_test_state([{"active": GASTLY, "bench": [{"card": SMEARGLE, "energy": [W]}]},
                                {"active": {"card": DRAGONITE, "energy": [W, W, W], "evolved_from": [DRATINI, DRAGONAIR]}, "bench": [H.RATTATA]}], current_player=1, turn_number=6)
    state = apply_command(under(H.with_coin_results(state, side), key), UseAttack(1, 0))
    return apply_command(state, Retreat(0, (), state.players[0].bench[0].card))


class PaintCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 104, "0.405.0", "PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED", (HC3,), T21.CONV_ID
    PATHS, DOC, SHEET, CARDS = ("whole_attack_marker_coin",), "play-convention-tr104-v0.405", "play-stop-decision-sheet-v0.401.md", (SMEARGLE, DRAGONITE)

    def stops(self):
        return [("paint", board, UseAttack(0, 0), HC3)]

    def test_flips_without_the_color_choice(self):
        for side in (HD, TL):
            with self.subTest(side=side.value):
                state = board(tr(104), side)
                done = apply_command(state, UseAttack(0, 0))
                new = done.log[len(state.log):]
                kinds = [e["kind"] for e in new]
                self.assertEqual((kinds.count("coin_flip"), kinds.count("attack_color_chosen"), kinds.count("marker_added")), (1, 0, 0))
                self.assertEqual([e["element"] for e in new if e["kind"] == "effect_prevented"], [E.MARKER_ELEMENT] if side is HD else [])
                self.assertEqual((done.players[1].active.markers, done.decision, done.current_player), ((), None, 1))
                (record,) = records(done, self.CONV)
                self.assertEqual((record["player"], record["target_owner"], record["source"], record["pokemon_id"]), (0, 1, f"{SMEARGLE}#0", done.players[1].active.pokemon_id))
                self.audited(done)

    def test_other_targets_are_unchanged(self):
        for name, make in (("barrier", lambda: B.barrier_board(B.PAINT)), ("plain", lambda: B.plain_board(B.PAINT, H.RATTATA))):
            with self.subTest(name=name):
                logs = [[dict(e) for e in apply_command(H.with_coin_results(under(make(), tr(n)), HD), UseAttack(0, 0)).log] for n in (103, 104)]
                self.assertEqual(*logs)

    def test_earlier_sites_are_the_same(self):
        for scene in T21.SCENES:
            with self.subTest(scene=scene):
                logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(T21.board(scene, tr(n)), UseAttack(0, T21.SCENES[scene][0][1])).log] for n in (103, 104)]
                self.assertEqual(*logs)
                self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def game(self, side):
        """正式な対戦開始からの局: やさしいカイリューが「ひかりのはどう」を使った次の番に、ドーブルが「ペイント」を使う。"""
        g = Game((deck({SMEARGLE: 4, H.CHANSEY: 4}), deck({DRATINI: 4, DRAGONAIR: 4, DRAGONITE: 4})),
                 ((SMEARGLE, H.CHANSEY, W), (DRATINI, DRAGONAIR, DRAGONITE)), conventions="CS-KYUURA-PLAY-TR104@1")
        g.place(0, H.CHANSEY, (SMEARGLE,)).place(1, DRATINI).start().end().attach(1).end(2).evolve(1, DRAGONAIR).attach(1).end(2).evolve(1, DRAGONITE).attach(1).do(UseAttack(1, 0))
        p = g.state.players[0]
        while len(p.active.energy) < g.state.card_def(p.active.card).retreat_cost:
            g.attach(0).end().do(UseAttack(1, 0))
            p = g.state.players[0]
        g.do(Retreat(0, tuple(p.active.energy[:g.state.card_def(p.active.card).retreat_cost]), p.bench[0].card)).do(AttachEnergy(0, g.uid(0, W), g.active(0).card))
        g.state = H.with_coin_results(g.state, side)
        return g.do(UseAttack(0, 0)).end().state

    def test_log_audit_from_the_start(self):
        for side in (HD, TL):
            done = self.game(side)
            self.assertEqual(len(records(done, self.CONV)), 1)
            self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(104)), UseAttack(0, 0))
        self.assertEqual(s2a_problems(done), [])
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        at = lambda log: position(log, kind="coin_flip")
        for label, change in (("player", edit(player=1)), ("owner", edit(target_owner=0)), ("source", edit(source="PRN-029#1")), ("no_coin", lambda log: log.pop(position(log, kind="coin_flip"))),
                              ("color", lambda log: log.insert(at(log) + 1, {"kind": "attack_color_chosen", "turn": log[at(log)]["turn"], "player": 0, "effect": f"{SMEARGLE}#0"}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
