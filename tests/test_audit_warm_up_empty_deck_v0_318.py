"""v0.318（docs/audit-warm-up-empty-deck-v0.318.md）: ログの監査（``tests/log_audit.log_problems``）で、やさしいブースター（neo4-019）の「あたためる」（…山札を見た場合は、その山札をよく切る）は、山札が 0 枚なら切らなくてよい。
ログは山札の枚数を持たないので、切らなかったプレイヤーが、山札にカードがもどらないのにあとで引いたら指摘する。

0.308.0 の全デッキの対戦（2,144 局）の監査で、「attach_energy_from_deck_none のすぐあとに … 山札を切る処理（shuffle）がない」が 1 件出た。エンジンの動作は変えない（テストの側の直し）。
"""

from __future__ import annotations

import functools
import pathlib
import unittest

from kyuura_engine import UseAttack
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
EEVEE, FLAREON = "PMCG2-037", "neo4-019"
NEEDLE = "番のあたためるで山札を切らなかった"

@functools.lru_cache(maxsize=None)
def warm_up(left: int):
    """山札が ``left`` 枚（「炎」エネルギーカードはない）の番に「あたためる」を使い、相手の番の終わりまで進めたあと。"""
    g = Game((deck({EEVEE: 4, FLAREON: 4, H.RATTATA: 4, H.FIRE: 1}), deck({H.CHANSEY: 4})), ((EEVEE, FLAREON, H.RATTATA, H.FIRE), (H.CHANSEY,)))
    g.place(0, EEVEE, (H.RATTATA,)).place(1, H.CHANSEY).start().attach(0, H.FIRE).end(2).evolve(0, FLAREON).end(2 * (45 - left))
    assert len(g.state.players[0].deck) == left
    g.do(UseAttack(0, 0)).answer()
    if left:
        g.answer(())
    return g.end().state


class WarmUpEmptyDeckAuditTest(unittest.TestCase):
    def assertClean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def assertFound(self, state, change):
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if NEEDLE in p])

    def test_engine_shuffles_only_a_deck_it_saw(self):
        """前提（エンジンの動作。v0.82 から変えていない）。"""
        for left, following in ((0, "turn_end"), (3, "shuffle")):
            with self.subTest(left=left):
                log = warm_up(left).log
                i = position(log, kind="attach_energy_from_deck_none")
                self.assertEqual((log[i]["reason"], log[i + 1]["kind"]), ("no_candidates", following))

    def test_audits_accept(self):
        for left in (0, 3):
            with self.subTest(left=left):
                self.assertClean(warm_up(left))

    def test_audit_detects_a_missing_shuffle(self):
        """山札が 3 枚なのに切るログを消すと、次の自分の番に引いたことで見つける。"""
        self.assertFound(warm_up(3), lambda log: log.pop(position(log, kind="shuffle", effect=f"{FLAREON}#0")))


    def test_document(self):
        doc = (ROOT / "docs" / "audit-warm-up-empty-deck-v0.318.md").read_text(encoding="utf-8")
        for word in (FLAREON, "あたためる", "1 件", "2,144 局", "no_candidates"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-warm-up-empty-deck-v0.318.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
