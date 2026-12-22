"""v0.335（docs/play-convention-tr56-v0.335.md）: ネイティオの「みらいよち」（ちょうど 3 枚）で、山札が 3 枚より少なければ、あるだけ見て並べかえる（LT1）プレイ用の続行規約
PC-ARRANGE-DECK-TOP-SHORT@1（開発用の集合 CS-KYUURA-PLAY-TR56@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H11 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine import conventions as C
from tests import test_private_looks_deck_movement_v0_95 as T95
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

LT1, XATU, W, R, F = T95.LT1, T95.XATU, T95.W, T95.R, T95.F


def board(key, own=(), opponent=(W, R)):
    return under(T95.board(T95.m(XATU, (T95.PS,)), deck=list(own), opponent_deck=list(opponent)), key)


def look(state, owner):
    asked = apply_command(state, UseAttack(0, 0))
    return asked, apply_command(asked, ResolveDecision(0, asked.decision.id, (owner,)))


class ArrangeShortTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 56, "0.335.0", "PC-ARRANGE-DECK-TOP-SHORT", (LT1,)
    PATHS, DOC = ("arrange_deck_top",), "play-convention-tr56-v0.335"
    CARDS = (XATU,)

    def stops(self):
        return [("both_short", board, UseAttack(0, 0), LT1), ("both_empty", lambda key: board(key, (W,), ()), UseAttack(0, 0), LT1)]

    def test_two_cards_are_arranged(self):
        state = board(tr(56))
        asked, looked = look(state, 1)
        self.assertEqual((asked.decision.options, asked.decision.context_value("unresolved_choices", ())), ((0, 1), ()))
        deck_before = tuple(state.players[1].deck)
        self.assertEqual((looked.decision.kind, looked.decision.options, looked.decision.min_choices), ("arrange_deck_top", deck_before, 2))
        self.audited(looked)
        done = apply_command(looked, ResolveDecision(0, looked.decision.id, deck_before[::-1]))
        self.assertEqual([e["cards"] for e in done.log if e["kind"] == "arrange_deck_top"], [deck_before[::-1]])
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "target_owner", "required", "available", "processed")], [0, 1, 3, 2, 2])
        self.audited(done)

    def test_one_card_and_no_card(self):
        _, one = look(board(tr(56), (W, R), (F,)), 1)
        self.assertEqual([e["count"] for e in one.log if e["kind"] == "arrange_deck_top"], [1])
        self.audited(one)
        _, none = look(board(tr(56)), 0)
        kinds = [e["kind"] for e in none.log]
        self.assertIn("look_at_deck_top_none", kinds)
        self.assertNotIn("look_at_deck_top", kinds)
        self.audited(none)

    def test_only_one_side_short(self):
        """片方だけ足りないとき、1 つ前の集合では選ぶと止まる。この集合では選べる。足りる山札を選べば、同じログ。"""
        build = lambda n: board(tr(n), (W, R, F, W), (W, R))
        asked = apply_command(build(55), UseAttack(0, 0))
        self.assertEqual(asked.decision.context_value("unresolved_choices"), (1,))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(asked, ResolveDecision(0, asked.decision.id, (1,)))
        self.assertEqual(caught.exception.code, LT1)
        self.audited(look(build(56), 1)[1])
        logs = [[dict(e) for e in look(build(n), 0)[1].log] for n in (55, 56)]
        self.assertEqual(*logs)

    def test_other_attacks_have_no_path(self):
        self.assertIsNone(C.continuation_for_path(board(tr(56)), LT1, "look_deck_top"))
        self.assertIsNone(C.continuation_for_path(board(tr(55)), LT1, "arrange_deck_top"))

    def game(self, left):
        """正式な対戦開始から番を進め、自分の山札が ``left`` 枚の番に使った局。"""
        natu = T95.BELOW[XATU]
        g = Game((deck({natu: 4, XATU: 4, T95.PS: 8}), deck({T95.H.CHANSEY: 4})), ((natu, XATU, T95.PS), (T95.H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR56@1")
        g.place(0, natu).place(1, T95.H.CHANSEY).start().attach(0, T95.PS).end(2).evolve(0, XATU)
        while len(g.state.players[0].deck) > left:
            g.end(2)
        return g.do(UseAttack(0, 0)).answer((0,))

    def test_log_audit_from_the_start(self):
        for left in (2, 1, 0):
            with self.subTest(left=left):
                g = self.game(left)
                if left == 2:
                    g.answer(g.state.decision.options[::-1])
                done = (g.end() if left else g).state
                self.assertEqual([r["available"] for r in records(done, self.CONV)], [left])
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        dropped = rewritten(self.game(1).state, lambda log: log.pop(position(log, convention=self.CONV)))
        self.assertTrue([p for p in log_problems(dropped) if "みらいよちの処理ではない" in p])

    def test_audit_detects_tampering(self):
        _, done = look(board(tr(56), (W, R), (F,)), 1)
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_owner", lambda log: log[at(log)].update(target_owner=0)),
                              ("other_count", lambda log: log[at(log)].update(available=2, processed=2)), ("enough", lambda log: log[at(log)].update(required=1)),
                              ("not_looked", lambda log: log.pop(at(log) + 1))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
