"""v0.317（docs/audit-howl-deck-short-v0.317.md）: ログの監査（``tests/log_audit.log_problems``）で、エンテイ（neo3-010）の［おたけび］（自分の山札の上からカードを 5 枚トラッシュする）の宣言のすぐあとの、山札が足りない
続行規約 PC-DISCARD-DECK-SHORT@1（v0.256。TR9 からの集合）の記録を、処理の最初のログとして受け入れる。

0.308.0 の全デッキの対戦（2,144 局）の監査で、「特殊能力の宣言 … のすぐあとに、その処理 … がない」が 1 件出た。エンジンの動作は変えない（テストの側の直し）。
"""

from __future__ import annotations

import functools
import pathlib
import unittest

from kyuura_engine import PlayBasicToBench
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
ENTEI = "neo3-010"
CONV = "PC-DISCARD-DECK-SHORT"
NEEDLE = "番の特殊能力の宣言"

@functools.lru_cache(maxsize=None)
def howl():
    """山札が 3 枚の番に［おたけび］を使ったあと（番が終わる）。"""
    g = Game((deck({H.RATTATA: 4, ENTEI: 4}), deck({H.CHANSEY: 4})), ((H.RATTATA, ENTEI), (H.CHANSEY,)))
    g.place(0, H.RATTATA).place(1, H.CHANSEY).start().end(86)
    return g.do(PlayBasicToBench(0, g.uid(0, ENTEI))).answer_all().state


class HowlDeckShortAuditTest(unittest.TestCase):
    def assertClean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def assertFound(self, state, change):
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if NEEDLE in p])

    def test_engine_writes_the_record_first(self):
        """前提（エンジンの動作。v0.256 から変えていない）: 宣言 → 規約の記録 → あるだけ（3 枚）のトラッシュ。"""
        log = howl().log
        i = position(log, convention=CONV)
        self.assertEqual([e["kind"] for e in log[i - 1:i + 2]], ["pokemon_power", "convention_applied", "deck_top_to_discard"])
        self.assertEqual((log[i]["required"], log[i]["processed"], len(log[i + 1]["cards"])), (5, 3, 3))

    def test_audits_accept(self):
        self.assertClean(howl())

    def test_audit_detects_another_record(self):
        for fields in ({"source": f"{ENTEI}@power1"}, {"player": 1}, {"target_owner": 1}, {"required": 4}):
            with self.subTest(fields=fields):
                self.assertFound(howl(), lambda log: log[position(log, convention=CONV)].update(fields))


    def test_document(self):
        doc = (ROOT / "docs" / "audit-howl-deck-short-v0.317.md").read_text(encoding="utf-8")
        for word in (ENTEI, CONV, "1 件", "2,144 局", "play-convention-tr9-v0.256.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-howl-deck-short-v0.317.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
