"""v0.347（docs/audit-secrete-poison-counter-v0.347.md）: ログの監査で、「どくをだす」が返す控えへのダメージを、使ったワザの要素に数えない。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL = CoinSide.HEADS, CoinSide.TAILS
SET = "CS-KYUURA-PLAY-TR59@1"


CHINCHOU, WEEDLE, KAKUNA, G_ = "neo3-024", H.WEEDLE, "neo2-007", H.GRASS  # チョンチー（1: マイナスイオン）・ビードル・コクーン（0: どくをだす）


class SecretePoisonTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change, word):
        """``change`` でログを書きかえると、``word`` を含む指摘が出る。"""
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if word in p])

    def game(self):
        g = Game((deck({CHINCHOU: 4, H.RATTATA: 4}), deck({H.WEEDLE: 4, KAKUNA: 4, G_: 12})), ((CHINCHOU, H.RATTATA, H.WATER), (H.WEEDLE, KAKUNA, G_, G_)), conventions=SET)
        g.place(0, CHINCHOU, (H.RATTATA,)).place(1, H.WEEDLE).start().attach(0).end().attach(1, G_).end(2).evolve(1, KAKUNA).attach(1, G_).do(UseAttack(1, 0))
        return g.do(UseAttack(0, 1)).answer_all().end().state

    def test_the_returned_damage_is_not_part_of_the_attack(self):
        done = self.game()
        self.assertEqual([bool(e.get("secrete_poison")) for e in done.log if e["kind"] == "damage"], [False, True])
        self.clean(done)

    def test_unmarked_damage_is_reported(self):
        self.found(self.game(), lambda log: log[position(log, kind="damage", secrete_poison=True)].pop("secrete_poison"), "相手の対戦ポケモンへの 1 つではない")


if __name__ == "__main__":
    unittest.main()
