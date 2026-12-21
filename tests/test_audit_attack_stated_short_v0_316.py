"""v0.316（docs/audit-attack-stated-short-v0.316.md）: ログの監査（``tests/log_audit.log_problems``）の、デンリュウ（neo3-028）の「ゆうでん」とキングドラ（neo3-020）の「たつまき」（「おもて」の数ぶんのエネルギーカードを、
山札からつける・相手からトラッシュする）で、続行規約 PC-STATED-CARDS-SHORT@1（v0.257。TR10 からの集合）の記録を読む。

0.308.0 の全デッキの対戦（2,144 局）の監査で 1 件ずつ出た。どちらも、カードが「おもて」の数より少なく、規約であるだけを処理した場面。エンジンの動作は変えない（テストの側の直し）。
"""

from __future__ import annotations

import functools
import pathlib
import unittest

from kyuura_engine import UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAREEP, FLAAFFY, AMPHAROS = "neo1-038", "neo1-041", "neo3-028"
HORSEA, SEADRA, KINGDRA = "PMCG3-014", "PMCG3-020", "neo3-020"
CONV = "PC-STATED-CARDS-SHORT"
NEEDLES = {"attract": "でつけたカード", "twister": "番のたつまき"}

@functools.lru_cache(maxsize=None)
def attract():
    """5 番の「ゆうでん」で 3 枚とも「おもて」。山札の「雷」エネルギーカードは 1 枚。"""
    g = Game((deck({MAREEP: 4, FLAAFFY: 4, AMPHAROS: 4, H.LIGHTNING: 2}), deck({H.CHANSEY: 4})), ((MAREEP, FLAAFFY, AMPHAROS, H.LIGHTNING), (H.CHANSEY,)))
    g.place(0, MAREEP).place(1, H.CHANSEY).start().attach(0, H.LIGHTNING).end(2).evolve(0, FLAAFFY).end(2).evolve(0, AMPHAROS)
    g.state = H.with_coin_results(g.state, *[CoinSide.HEADS] * 3)
    return g.do(UseAttack(0, 0)).answer_all().state


@functools.lru_cache(maxsize=None)
def twister():
    """7 番の「たつまき」で 2 枚とも「おもて」。相手についているエネルギーカードは 1 枚。"""
    g = Game((deck({HORSEA: 4, SEADRA: 4, KINGDRA: 4}), deck({H.CHANSEY: 4})), ((HORSEA, SEADRA, KINGDRA, H.WATER, H.WATER), (H.CHANSEY, H.WATER)))
    g.place(0, HORSEA).place(1, H.CHANSEY).start().attach(0).end().attach(1).end().evolve(0, SEADRA).attach(0).end(2).evolve(0, KINGDRA).attach(0).end(2).attach(0)
    g.state = H.with_coin_results(g.state, *[CoinSide.HEADS] * 2)
    return g.do(UseAttack(0, 1)).answer_all().state


class AttackStatedShortAuditTest(unittest.TestCase):
    GAMES = {"attract": attract, "twister": twister}

    def test_engine_processes_what_there_is(self):
        """前提（エンジンの動作。v0.257 から変えていない）: 規約の記録のあと、あるだけ（1 枚）を処理する。"""
        for (label, game), required, kind in zip(self.GAMES.items(), (3, 2), ("attach_energy_from_deck", "discard_attached_energy")):
            with self.subTest(label=label):
                log = game().log
                i = position(log, convention=CONV)
                self.assertEqual((log[i]["required"], log[i]["available"], log[i]["processed"]), (required, 1, 1))
                self.assertEqual((log[i + 1]["kind"], sum(e["kind"] == kind for e in log)), (kind, 1))

    def test_audits_accept(self):
        for label, game in self.GAMES.items():
            with self.subTest(label=label):
                done = game()
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        for label, game in self.GAMES.items():
            for name, change in (("dropped", lambda log: log.pop(position(log, convention=CONV))),
                                 ("other_required", lambda log: log[position(log, convention=CONV)].update(required=9)),
                                 ("other_processed", lambda log: log[position(log, convention=CONV)].update(processed=0)),
                                 ("other_player", lambda log: log[position(log, convention=CONV)].update(player=1))):
                with self.subTest(label=label, name=name):
                    self.assertTrue([p for p in log_problems(rewritten(game(), change)) if NEEDLES[label] in p])


    def test_document(self):
        doc = (ROOT / "docs" / "audit-attack-stated-short-v0.316.md").read_text(encoding="utf-8")
        for word in (AMPHAROS, KINGDRA, CONV, "2 件", "2,144 局", "play-convention-tr10-v0.257.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-attack-stated-short-v0.316.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
