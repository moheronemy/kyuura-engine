"""v0.439（docs/play-convention-tr127-v0.439.md）: 山札が 3 枚より少ないときの「フラッシュサーチ」は、あるだけ見て、1 枚を手札に加える（LT1）プレイ用の続行規約
PC-FLASH-SEARCH-DECK-SHORT@1（開発用の集合 CS-KYUURA-PLAY-TR127@1。v0.361 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q8 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from kyuura_engine.observation import visible_log
from tests import helpers as H
from tests import test_play_convention_tr56_v0_335 as T56
from tests import test_play_convention_tr70_v0_361 as T70
from tests import test_private_looks_deck_movement_v0_95 as T95
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

LT1, MEW, L, W, X = T56.LT1, "PRN-044", H.LIGHTNING, H.WATER, H.RATTATA


def board(key, own=(X, W)):
    return under(T95.board({"card": MEW, "energy": [L]}, deck=list(own), opponent_deck=[W] * 5), key)


class FlashSearchShortTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 127, "0.439.0", "PC-FLASH-SEARCH-DECK-SHORT", (LT1,), T70.WebbedShortTest.CONV
    PATHS, DOC, SHEET = (*T70.WebbedShortTest.PATHS, "own_take_one_looked"), "play-convention-tr127-v0.439", "play-stop-decision-sheet-v0.437.md"
    CARDS = (MEW,)

    def stops(self):
        return [("two", board, UseAttack(0, 0), LT1), ("one", lambda key: board(key, (X,)), UseAttack(0, 0), LT1), ("empty", lambda key: board(key, ()), UseAttack(0, 0), LT1)]

    def test_looks_at_what_is_left_and_takes_one(self):
        for own in ((X, W), (X,)):
            with self.subTest(cards=len(own)):
                state = board(tr(127), own)
                cards = state.players[0].deck
                looked = apply_command(state, UseAttack(0, 0))
                self.assertEqual((looked.decision.player, looked.decision.options, looked.decision.min_choices, looked.decision.max_choices), (0, tuple(cards), 1, 1))
                self.audited(looked)
                done = apply_command(looked, ResolveDecision(0, looked.decision.id, (cards[-1],)))
                self.assertIn(cards[-1], done.players[0].hand)
                self.assertEqual(tuple(done.players[0].deck), tuple(cards[:-1]))
                (record,) = records(done, self.CONV)
                self.assertEqual([record[k] for k in ("player", "source", "target_owner", "required", "available", "processed")], [0, f"{MEW}#0", 0, 3, len(own), len(own)])
                self.assertEqual(sum(e["kind"] == "shuffle" and e["player"] == 0 for e in done.log), 1)
                other = [e for e in visible_log(done, 1) if e["kind"] == "look_at_deck_top"]
                self.assertEqual((len(other), any(isinstance(u, int) for e in other for u in (e.get("cards") or ()))), (1, False))
                self.audited(done)

    def test_an_empty_deck_does_nothing(self):
        state = board(tr(127), ())
        done = apply_command(state, UseAttack(0, 0))
        self.assertEqual((done.decision, done.current_player, len(done.players[0].hand)), (None, 1, len(state.players[0].hand)))
        kinds = [e["kind"] for e in done.log]
        self.assertEqual((kinds.count("look_at_deck_top_none"), kinds.count("look_at_deck_top"), kinds.count("shuffle")), (1, 0, 0))
        self.assertEqual([r["processed"] for r in records(done, self.CONV)], [0])
        self.audited(done)

    def test_enough_cards_are_unchanged(self):
        logs = []
        for n in (126, 127):
            looked = apply_command(board(tr(n), (W, X, L)), UseAttack(0, 0))
            logs.append([dict(e) for e in apply_command(looked, ResolveDecision(0, looked.decision.id, looked.decision.options[:1])).log])
        self.assertEqual(*logs)

    def test_earlier_paths_are_the_same(self):
        for make in (lambda n: T56.look(T56.board(tr(n)), 1)[1], lambda n: T70.webbed(T70.board(tr(n)))[1]):
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in make(n).log] for n in (126, 127)]
            self.assertEqual(*logs)
            self.assertTrue([e for e in logs[1] if e["kind"] == "convention_applied"])

    def game(self, left):
        """正式な対戦開始から番を進め、自分の山札が ``left`` 枚の番に使った局。"""
        g = Game((deck({MEW: 1, H.CHANSEY: 4, L: 10}), deck({H.CHANSEY: 4})), ((MEW, L), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR127@1")
        g.place(0, MEW).place(1, H.CHANSEY).start().attach(0, L).end(2)
        while len(g.state.players[0].deck) > left:
            g.end(2)
        return g.do(UseAttack(0, 0)).answer_all().state

    def test_log_audit_from_the_start(self):
        for left in (2, 1, 0):
            with self.subTest(left=left):
                done = self.game(left)
                self.assertTrue(records(done, self.CONV))
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        dropped = rewritten(self.game(2), lambda log: log.pop(position(log, convention=self.CONV)))
        self.assertTrue([p for p in log_problems(dropped) if "見るワザの処理ではない" in p])

    def test_audit_detects_tampering(self):
        looked = apply_command(board(tr(127)), UseAttack(0, 0))
        done = apply_command(looked, ResolveDecision(0, looked.decision.id, looked.decision.options[:1]))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_owner", lambda log: log[at(log)].update(target_owner=1)),
                              ("other_count", lambda log: log[at(log)].update(available=1, processed=1)), ("enough", lambda log: log[at(log)].update(required=1)),
                              ("not_looked", lambda log: log.pop(at(log) + 1))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
