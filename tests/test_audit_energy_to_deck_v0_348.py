"""v0.348（docs/audit-energy-to-deck-v0.348.md）: ログの監査で、「サイコキッス」で山札にもどした特殊エネルギーカードを、ポケモンから取りのぞく。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL = CoinSide.HEADS, CoinSide.TAILS
SET = "CS-KYUURA-PLAY-TR59@1"


SMOOCHUM, RAINBOW = "neo3-031", H.RAINBOW_ENERGY  # ムチュール（0: サイコキッス）


class EnergyToDeckTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change, word):
        """``change`` でログを書きかえると、``word`` を含む指摘が出る。"""
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if word in p])

    def game(self):
        g = Game((deck({SMOOCHUM: 4}), deck({H.CHANSEY: 4, RAINBOW: 4})), ((SMOOCHUM, H.WATER), (H.CHANSEY, RAINBOW)), conventions=SET)
        g.place(0, SMOOCHUM).place(1, H.CHANSEY).start().attach(0).end().attach(1, RAINBOW).end()
        g.state = H.with_coin_results(g.state, HD)
        return g.do(UseAttack(0, 0)).answer_all().end().state

    def test_the_returned_card_is_no_longer_attached(self):
        done = self.game()
        self.assertEqual(done.players[1].active.energy, [])
        self.assertEqual(sum(e["kind"] == "attached_energy_to_deck" for e in done.log), 1)
        self.clean(done)

    def test_tampering_is_reported(self):
        done = self.game()
        for change in (dict(card=0), dict(chooser=1), dict(player=0)):
            with self.subTest(change=change):
                self.found(done, lambda log: log[position(log, kind="attached_energy_to_deck")].update(change), "山札にもどしたエネルギー")
        self.found(done, lambda log: log.pop(position(log, kind="attached_energy_to_deck")), "ログから組み立てた")


if __name__ == "__main__":
    unittest.main()
