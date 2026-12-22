"""v0.345（docs/audit-goop-gas-retreat-v0.345.md）: ログの監査で、まきちらせ!ベトベトガスのあいだは、「にげる」エネルギーを変える特殊能力を数えない。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL = CoinSide.HEADS, CoinSide.TAILS
SET = "CS-KYUURA-PLAY-TR59@1"
from kyuura_engine import Retreat


MIME, GRIMER, MUK, GAS = "PMCG6-046", "PMCG4-004", "PMCG4-007", "PMCG4-056"  # 印刷のにげるエネルギー 1・わるいベトベトン（［ねんちゃくえき］: 2 多く）・ベトベトガス


class GoopGasRetreatTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change, word):
        """``change`` でログを書きかえると、``word`` を含む指摘が出る。"""
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if word in p])

    def game(self, gas):
        g = Game((deck({MIME: 4, GAS: 4}), deck({GRIMER: 4, MUK: 4})), ((MIME, MIME, GAS, H.WATER, H.WATER, H.WATER), (GRIMER, MUK)), conventions=SET)
        g.place(0, MIME, (MIME,)).place(1, GRIMER).start().attach(0).end(2).attach(0).end().evolve(1, MUK).end().attach(0)
        if gas:
            g.trainer(0, GAS)
        active, bench = g.active(0), g.state.players[0].bench[0]
        return g.do(Retreat(0, tuple(active.energy[:1 if gas else 3]), bench.card)).end().state

    def test_printed_cost_under_the_gas(self):
        done = self.game(True)
        (e,) = [e for e in done.log if e["kind"] == "retreat"]
        self.assertEqual(len(e["discarded"]), 1)
        self.assertNotIn("retreat_cost_increases", e)
        self.clean(done)

    def test_without_the_gas_the_power_counts(self):
        done = self.game(False)
        (e,) = [e for e in done.log if e["kind"] == "retreat"]
        self.assertEqual(len(e["discarded"]), 3)
        self.clean(done)
        self.found(done, lambda log: log[position(log, kind="retreat")].update(retreat_cost_increases=()), "にげるエネルギーの記録が")

    def test_wrong_number_under_the_gas_is_reported(self):
        self.found(self.game(True), lambda log: log[position(log, kind="retreat")].update(discarded=()), "にげるエネルギーの範囲")


if __name__ == "__main__":
    unittest.main()
