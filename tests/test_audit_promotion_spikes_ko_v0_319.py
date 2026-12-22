"""v0.319（docs/audit-promotion-spikes-ko-v0.319.md）: ログの監査（``tests/log_audit.log_problems``）で、きぜつのあとの交代でバトル場に出たポケモンが、フォレトス（neo2-044）の［まきびし］のダメージできぜつした場面
（ログの ``timing`` は ``power``。v0.87）を受け入れる。

0.308.0 の全デッキの対戦（2,144 局）の監査で、「きぜつ（… timing power）が、特殊能力の処理のすぐあとのきぜつと合わない」が 1 件出た。エンジンの動作は変えない（テストの側の直し）。
"""

from __future__ import annotations

import functools
import pathlib
import unittest

from kyuura_engine.commands import Retreat
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
PINECO, FORRETRESS = H.PINECO_NEO4, H.FORRETRESS_NEO2
NEEDLE = "が、特殊能力の処理のすぐあとのきぜつと合わない"

@functools.lru_cache(maxsize=None)
def spiked():
    """5 番に、にげるエネルギーが 0 のコラッタ（HP 30）を続けてにげて［まきびし］を受けさせ、2 匹を続けてきぜつさせたあと。"""
    g = Game((deck({H.RATTATA: 4, H.CHANSEY: 4}), deck({PINECO: 4, FORRETRESS: 4})), ((H.RATTATA,) * 3 + (H.CHANSEY,), (PINECO, FORRETRESS)))
    g.place(0, H.RATTATA, (H.RATTATA, H.RATTATA, H.CHANSEY)).place(1, PINECO).start().end(3).evolve(1, FORRETRESS).end()
    first, second, third = g.active(0).card, g.state.players[0].bench[0].card, g.state.players[0].bench[1]
    for card in (second, third.card, second, third.card, first, second):  # second・third は 20 ダメージになり、最後に second がきぜつする
        g.do(Retreat(0, (), card))
    g.answer().answer((third.pokemon_id,))  # サイド → 20 ダメージの third を出す（［まきびし］できぜつ）
    return g.answer_all().state


class PromotionSpikesKnockOutAuditTest(unittest.TestCase):
    def assertClean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def assertFound(self, state, change):
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if NEEDLE in p])

    def test_engine_knocks_out_the_promoted_pokemon(self):
        """前提（エンジンの動作。v0.87 から変えていない）。"""
        log = spiked().log
        i = position(log, kind="knock_out")
        self.assertEqual([e["kind"] for e in log[i - 2:i + 1]], ["promote_active", "spikes_damage", "knock_out"])
        self.assertEqual([e["timing"] for e in log if e["kind"] == "knock_out"], ["retreat", "power"])

    def test_audits_accept(self):
        self.assertClean(spiked())

    def test_audit_detects_tampering(self):
        def not_knocked_out(log):
            log[position(log, kind="knock_out") - 1]["knocked_out"] = False

        def without_promotion(log):
            """にげて出たポケモンのきぜつ（timing retreat）を power に書きかえる。"""
            log[position(log, kind="knock_out", timing="retreat")]["timing"] = "power"

        for change in (not_knocked_out, without_promotion):
            with self.subTest(change=change.__name__):
                self.assertFound(spiked(), change)


    def test_document(self):
        doc = (ROOT / "docs" / "audit-promotion-spikes-ko-v0.319.md").read_text(encoding="utf-8")
        for word in ("neo2-044", "まきびし", "1 件", "2,144 局", "timing"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-promotion-spikes-ko-v0.319.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
