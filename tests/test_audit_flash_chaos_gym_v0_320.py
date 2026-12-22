"""v0.320（docs/audit-flash-chaos-gym-v0.320.md）: ログの監査（``tests/log_audit.log_problems``）で、錯乱ジム（PMCG5-087）で相手がかわりに使ったフラッシュ（ES2-035）の、並べかえの順（相手 → 使ったプレイヤー）の「使ったプレイヤー」を、
借りて使ったプレイヤーと読む。

0.308.0 の全デッキの対戦（2,144 局）の監査で、「フラッシュ … を、相手 → 使ったプレイヤーの順の 2 回の並べかえを終えずに使い終えた」が 1 件出た。エンジンの動作は変えない（テストの側の直し）。
"""

from __future__ import annotations

import functools
import pathlib
import unittest

from kyuura_engine import ResolveDecision, apply_command
from tests import helpers as H
from tests import test_chaos_gym_borrow_t_f1 as TF1
from tests.audit_games import position, rewritten
from tests.log_audit import log_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLASH = "ES2-035"
NEEDLE = "番のフラッシュ（カード"

@functools.lru_cache(maxsize=None)
def borrowed():
    """錯乱ジムのコインが「うら」で、プレイヤー 0 のフラッシュを、プレイヤー 1 がかわりに使ったあと（組み立てた盤面）。"""
    state = TF1.tails(TF1.board([FLASH], []), FLASH)
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options))
    return state


def found(state):
    """フラッシュの確かめの指摘（組み立てた盤面なので、はじめの場・手札の指摘は見ない）。"""
    return [p for p in log_problems(state) if NEEDLE in p]


class FlashChaosGymAuditTest(unittest.TestCase):
    def test_engine_arranges_the_other_player_first(self):
        """前提（エンジンの動作。v0.126 から変えていない）: 使ったのはプレイヤー 1 なので、プレイヤー 0 → プレイヤー 1 の順。"""
        log = borrowed().log
        self.assertTrue(log[position(log, kind="chaos_answered")]["accepted"])
        self.assertEqual([e["owner"] for e in log if e["kind"] == "flash_face_up"], [0, 1])
        self.assertEqual(log[position(log, kind="discard_trainer")]["player"], 0)

    def test_audit_accepts(self):
        self.assertEqual(found(borrowed()), [])

    def test_audit_detects_a_missing_arrangement(self):
        self.assertTrue(found(rewritten(borrowed(), lambda log: log.pop(position(log, kind="flash_face_up")))))


    def test_document(self):
        doc = (ROOT / "docs" / "audit-flash-chaos-gym-v0.320.md").read_text(encoding="utf-8")
        for word in (FLASH, "PMCG5-087", "1 件", "2,144 局"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-flash-chaos-gym-v0.320.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
