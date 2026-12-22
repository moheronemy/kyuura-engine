"""v0.342（docs/audit-baby-rule-failed-attack-v0.342.md）: ログの監査で、ベイビィポケモンのルールのコインの「うら」で失敗した「まるもうけ」などを受け入れる。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL = CoinSide.HEADS, CoinSide.TAILS
SET = "CS-KYUURA-PLAY-TR59@1"


MEOWTH, SMOOCHUM = "PR1-025", "neo3-031"  # ニャース（1: まるもうけ）・ムチュール（ベイビィポケモン）


class BabyRuleFailedTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change, word):
        """``change`` でログを書きかえると、``word`` を含む指摘が出る。"""
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if word in p])

    def game(self, *sides):
        g = Game((deck({MEOWTH: 4}), deck({SMOOCHUM: 4})), ((MEOWTH, H.WATER), (SMOOCHUM,)), conventions=SET)
        g.place(0, MEOWTH).place(1, SMOOCHUM).start().attach(0)
        g.state = H.with_coin_results(g.state, *sides)
        return g.do(UseAttack(0, 1)).end().state

    def test_failed_by_the_baby_rule(self):
        done = self.game(TL)
        self.assertEqual([e["reason"] for e in done.log if e["kind"] == "attack_failed"], ["baby_rule"])
        self.assertEqual(sum(e["kind"] == "coin_flip" and e["source"] == "attack" for e in done.log), 0)
        self.clean(done)

    def test_heads_is_checked_as_before(self):
        done = self.game(HD, HD, HD, TL)
        self.clean(done)
        self.assertEqual(sum(e["kind"] == "coin_flip" and e["source"] == "attack" for e in done.log), 3)
        self.found(done, lambda log: log.pop(position(log, kind="coin_flip", source="attack")), "「うら」が出るまでのコイン")

    def test_coin_of_a_failed_attack_is_reported(self):
        def add(log):
            at = position(log, kind="attack_failed")
            log.insert(at + 1, dict(kind="coin_flip", turn=log[at]["turn"], player=0, source="attack", effect=f"{MEOWTH}#1", card=log[at]["pokemon"],
                                    pokemon_id=log[at]["pokemon_id"], number=1, count=1, result="tails", until="tails"))
        self.found(self.game(TL), add, "処理の前に失敗したのに")


if __name__ == "__main__":
    unittest.main()
