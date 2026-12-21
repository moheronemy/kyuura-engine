"""v0.299（docs/audit-deck-none-reason-v0.299.md）: 観測の監査（``tests/log_audit.observation_problems``）で、山札からつけなかった理由（``attach_energy_from_deck_none`` の
``reason``）の見え方を、エンジンの v0.150 の区別と同じに読む。公開の情報で決まる理由（``attach_prevented``・``no_bench``・``no_heads``・``no_target``・``no_count``）は全員に見え、
山札の中身の情報（``declined``・``no_candidates``）は本人だけ。

0.296.0 の 297 局の全体のやり直しで、デンリュウ（neo3-028）の「ゆうでん」が全部「うら」の場面（``no_heads``）に、監査が「見えない項目 ['reason'] がある」を 4 件・1 局出した
（docs/play-stop-rerun-v0.296.md 3 章）。エンジンの動作は変えない（テストの側の直し）。盤面は v0.113 のテストのもの（``no_heads``・``no_target``・``no_candidates``）。
"""

from __future__ import annotations

import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import observation as O
from tests import log_audit as LA
from tests import test_variable_coins_search_attachments_v0_113 as S113
from tests.log_audit import observation_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
HD, TL, L, W = S113.HD, S113.TL, S113.L, S113.W
KIND = "attach_energy_from_deck_none"


def scenes():
    """理由 → つけなかったあとの状態（v0.113 の盤面）。"""
    test = S113.AttractCurrentTest()
    heads0 = S113.attack(test.state(), 0, TL, TL, TL)
    nobody = S113.answer(S113.attack(S113.board(S113.mon(S113.H.CLEFABLE, (W,)), opponent=S113.mon(S113.AMPHAROS, (L,))), 0), (0,))
    empty = S113.answer(S113.attack(test.state([W, W, W]), 0, HD, TL, TL), ())
    return {"no_heads": heads0, "no_target": nobody, "no_candidates": empty}


def event_of(state):
    return next(e for e in state.log if e["kind"] == KIND)


def shown_for(state, viewer):
    index = next(i for i, e in enumerate(state.log) if e["kind"] == KIND)
    return O.visible_log(state, viewer)[index]


class DeckNoneReasonAuditTest(unittest.TestCase):
    def test_engine_shows_public_reasons_to_everyone(self):
        """前提（エンジンの動作。v0.150 から変えていない）。"""
        for reason, state in scenes().items():
            with self.subTest(reason=reason):
                self.assertEqual(event_of(state)["reason"], reason)
                self.assertEqual("reason" in shown_for(state, 0), True)
                public = reason != "no_candidates"
                for viewer in (1, None):
                    self.assertEqual("reason" in shown_for(state, viewer), public)

    def test_audit_accepts_all_reasons(self):
        for reason, state in scenes().items():
            with self.subTest(reason=reason):
                self.assertEqual(observation_problems(state), [])

    def test_audit_table_matches_v0_150(self):
        """監査の表は独立に持つ（エンジンの登録を読まない）が、中身は v0.150 の区別と同じ。"""
        for reason in ("attach_prevented", "no_bench", "no_heads", "no_target", "no_count", "declined", "no_candidates", "unknown"):
            event = {"kind": KIND, "player": 0, "reason": reason}
            for viewer in (0, 1, None):
                with self.subTest(reason=reason, viewer=viewer):
                    self.assertEqual(LA._sees_private(event, viewer), O._deck_search_reason(event, viewer) if reason != "unknown" else viewer == 0)
        self.assertNotIn("DECK_SEARCH_REASONS", (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8"))

    def test_audit_detects_a_leaked_or_hidden_reason(self):
        """本人だけの理由を全員に見せる・公開の理由を隠す観測を、監査が見つける（観測の側をすりかえる）。"""
        states = scenes()
        real = O.visible_log

        def leak(state, viewer):
            return [dict(e) if e["kind"] == KIND else shown for e, shown in zip(state.log, real(state, viewer))]

        def hide(state, viewer):
            out = []
            for e, shown in zip(state.log, real(state, viewer)):
                if e["kind"] == KIND and viewer != e["player"]:
                    shown = {k: v for k, v in shown.items() if k != "reason"}
                    shown["hidden"] = {"reason": True}
                out.append(shown)
            return out

        for label, fake, reason in (("leaked_no_candidates", leak, "no_candidates"), ("hidden_no_heads", hide, "no_heads")):
            with self.subTest(label=label):
                O.visible_log = fake
                try:
                    self.assertTrue([p for p in observation_problems(states[reason]) if KIND in p], label)
                finally:
                    O.visible_log = real

    def test_document(self):
        doc = (ROOT / "docs" / "audit-deck-none-reason-v0.299.md").read_text(encoding="utf-8")
        for word in ("no_heads", "no_candidates", "v0.150", "4 件", "play-stop-rerun-v0.296.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-deck-none-reason-v0.299.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
