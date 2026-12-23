"""v0.379（docs/play-convention-tr85-v0.379.md）: 先攻の最初の番の「スケッチ」は失敗する（SK1 の一部）プレイ用の続行規約 PC-SKETCH-FAILS-ON-FIRST-TURN@1
（開発用の集合 CS-KYUURA-PLAY-TR85@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K9 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

SK1, G, DCE = "UNRESOLVED_SKETCH_PRESENCE", H.GRASS, H.DOUBLE_COLORLESS_ENERGY
SMEARGLE = "neo2-052"


def first_turn(key, turn=1, entered=None):
    """ドーブルが「スケッチ」を使う番。``turn`` が 1 なら先攻の最初の番。"""
    active = {"card": SMEARGLE, "energy": [DCE], **({} if entered is None else {"played_turn": entered})}
    return under(H.build_test_state([{"active": active, "bench": [H.RATTATA]}, {"active": H.RATTATA, "bench": [H.RATTATA]}], current_player=0, turn_number=turn), key)


class SketchFirstTurnTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, PATHS = 85, "0.379.0", "PC-SKETCH-FAILS-ON-FIRST-TURN", (SK1,), ("first_turn",)
    DOC, SHEET, CARDS = "play-convention-tr85-v0.379", "play-stop-decision-sheet-v0.370.md", (SMEARGLE,)

    def stops(self):
        return [("first_turn", first_turn, UseAttack(0, 0), SK1)]

    def test_the_attack_fails_and_the_turn_ends(self):
        state = first_turn(tr(85))
        done = apply_command(state, UseAttack(0, 0))
        at = position(done.log, convention=self.CONV)
        pid = state.players[0].active.pokemon_id
        self.assertEqual([done.log[at][k] for k in ("player", "source", "pokemon_id", "element")], [0, f"{SMEARGLE}#0", pid, "first_turn"])
        self.assertEqual([done.log[at + 1][k] for k in ("kind", "reason", "pokemon_id")], ["attack_failed", "not_in_play", pid])
        self.assertEqual((done.turn_number, done.current_player), (2, 1))
        self.audited(done)

    def test_entered_during_the_opponents_turn_still_stops(self):
        for number in (84, 85):
            with self.assertRaises(UnsupportedError) as caught:
                apply_command(first_turn(tr(number), turn=7, entered=6), UseAttack(0, 0))
            self.assertEqual(caught.exception.code, SK1)

    def game(self, key):
        return Game((deck({SMEARGLE: 4, H.CHANSEY: 4, DCE: 4}), deck({H.RATTATA: 4, G: 12})), ((SMEARGLE, H.CHANSEY, DCE, DCE), (H.RATTATA, G)), conventions=key)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: 先攻の最初の番は失敗し、次の自分の番には、相手の使ったワザを使える。"""
        g = self.game("CS-KYUURA-PLAY-TR85@1").place(0, SMEARGLE, (H.CHANSEY,)).place(1, H.RATTATA).start().attach(0, DCE).do(UseAttack(0, 0))
        g.attach(1).do(UseAttack(1, 0)).do(UseAttack(0, 0))
        self.assertEqual((len(records(g.state, self.CONV)), sum(e["kind"] == "copy_attack" for e in g.state.log)), (1, 1))
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))
        self.assertTrue(log_problems(rewritten(g.state, lambda log: log.pop(position(log, convention=self.CONV)))))

    def test_audit_detects_tampering(self):
        done = apply_command(first_turn(tr(85)), UseAttack(0, 0))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("other_path", lambda log: log[at(log)].update(element="x")), ("no_failure", lambda log: log.pop(at(log) + 1)),
                              ("later_turn", lambda log: log[at(log)].update(turn=3))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
