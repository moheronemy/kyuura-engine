"""v0.321（docs/audit-giovanni-twice-v0.321.md）: ログの監査（``tests/log_audit.log_problems``）で、トレーナーのサカキ（PMCG6-095）を同じ番に 2 枚使い、同じポケモンを 2 回選んだ場面を受け入れる。

0.308.0 の全デッキの対戦（2,144 局）の監査で、「サカキの許可 … が、使っている最中のサカキの効果・自分の場のサカキのポケモンのものではない」が 1 件出た。エンジンの動作は変えない（テストの側の直し）。
"""

from __future__ import annotations

import functools
import pathlib
import unittest

from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
GIOVANNI, GIOVANNIS_MEOWTH = "PMCG6-095", "PMCG6-063"
NEEDLE = "番のサカキの許可"

@functools.lru_cache(maxsize=None)
def twice():
    """3 番に、サカキを 2 枚使って同じサカキのニャースを選んだあと。"""
    g = Game((deck({GIOVANNIS_MEOWTH: 4, GIOVANNI: 4}), deck({H.CHANSEY: 4})), ((GIOVANNIS_MEOWTH, GIOVANNI, GIOVANNI), (H.CHANSEY,)))
    g.place(0, GIOVANNIS_MEOWTH).place(1, H.CHANSEY).start().end(2)
    return g.trainer(0, GIOVANNI).answer().trainer(0, GIOVANNI).answer().state


class GiovanniTwiceAuditTest(unittest.TestCase):
    def assertClean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def assertFound(self, state, change):
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if NEEDLE in p])

    def test_engine_accepts_the_same_pokemon(self):
        """前提（エンジンの動作。v0.44 から変えていない）。"""
        marks = [e for e in twice().log if e["kind"] == "evolution_permission"]
        self.assertEqual((len(marks), len({e["pokemon_id"] for e in marks}), len({e["trainer"] for e in marks})), (2, 1, 2))

    def test_audits_accept(self):
        self.assertClean(twice())

    def test_audit_detects_tampering(self):
        def two_in_one_use(log):
            i = position(log, kind="evolution_permission")
            log.insert(i, dict(log[i]))

        def not_in_use(log):
            i = position(log, kind="evolution_permission")
            log[i], log[i + 1] = log[i + 1], log[i]

        for change in (two_in_one_use, not_in_use, lambda log: log[position(log, kind="evolution_permission")].update(player=1)):
            with self.subTest(change=change.__name__):
                self.assertFound(twice(), change)


    def test_document(self):
        doc = (ROOT / "docs" / "audit-giovanni-twice-v0.321.md").read_text(encoding="utf-8")
        for word in (GIOVANNI, "サカキ", "1 件", "2,144 局"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-giovanni-twice-v0.321.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
