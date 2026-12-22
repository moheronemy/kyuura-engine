"""v0.343（docs/audit-copied-attack-powder-v0.343.md）: ログの監査で、相手のワザを写して使ったダメージにはたらく「ぼうぎょかふん」を受け入れる。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL = CoinSide.HEADS, CoinSide.TAILS
SET = "CS-KYUURA-PLAY-TR59@1"


CLEFAIRY, ODDISH, GLOOM, VILEPLUME, G_ = "PMCG1-067", "PMCG5-002", "PMCG5-009", "PMCG5-014", H.GRASS  # ピッピ（1: ゆびをふる）・エリカのラフレシアと進化元


class CopiedAttackPowderTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change, word):
        """``change`` でログを書きかえると、``word`` を含む指摘が出る。"""
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if word in p])

    def game(self, side):
        g = Game((deck({CLEFAIRY: 4}), deck({ODDISH: 4, GLOOM: 4, VILEPLUME: 4})), ((CLEFAIRY, H.WATER, H.WATER, H.WATER), (ODDISH, GLOOM, VILEPLUME)), conventions=SET)
        g.place(0, CLEFAIRY).place(1, ODDISH).start().attach(0).end(2).attach(0).end().evolve(1, GLOOM).end().attach(0).end().evolve(1, VILEPLUME).end()
        g.state = H.with_coin_results(g.state, side)
        return g.do(UseAttack(0, 1)).answer_all().end().state

    def test_powder_after_a_copied_attack(self):
        for side in (HD, TL):
            with self.subTest(side=side):
                done = self.game(side)
                (e,) = [e for e in done.log if e["kind"] == "power_confusion"]
                self.assertEqual((e["effect"], e["confused"]), (f"{VILEPLUME}#0", side is HD))
                self.clean(done)

    def test_another_attack_is_reported(self):
        for value in (f"{CLEFAIRY}#1", f"{VILEPLUME}#1"):
            self.found(self.game(HD), lambda log: log[position(log, kind="power_confusion")].update(effect=value), "「ぼうぎょかふん」のポケモンの処理ではない")


if __name__ == "__main__":
    unittest.main()
