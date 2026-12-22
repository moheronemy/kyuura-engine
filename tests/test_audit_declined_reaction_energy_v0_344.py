"""v0.344（docs/audit-declined-reaction-energy-v0.344.md）: ログの監査で、［エナジーしんか］を使わないと答えたあとの、レインボーエネルギーの 10 ダメージを受け入れる。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL = CoinSide.HEADS, CoinSide.TAILS
SET = "CS-KYUURA-PLAY-TR59@1"
from kyuura_engine import AttachEnergy


EEVEE, RAINBOW = "PF2-005", H.RAINBOW_ENERGY  # イーブイ（［エナジーしんか］: 手札からエネルギーカードをつけたとき）


class DeclinedReactionTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change, word):
        """``change`` でログを書きかえると、``word`` を含む指摘が出る。"""
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if word in p])

    def game(self):
        g = Game((deck({EEVEE: 4, RAINBOW: 4, "PMCG2-004": 4}), deck({H.CHANSEY: 4})), ((EEVEE, RAINBOW), (H.CHANSEY,)), conventions=SET)
        g.place(0, EEVEE).place(1, H.CHANSEY).start().end(2)
        g.do(AttachEnergy(0, g.uid(0, RAINBOW), g.active(0).card))
        g.answer((1,)).answer(())  # 先に［エナジーしんか］を処理し、使わない → レインボーエネルギーの 10 ダメージ
        return g.end().state

    def test_declined_before_the_damage(self):
        done = self.game()
        kinds = [e["kind"] for e in done.log]
        at = kinds.index("energy_damage")
        self.assertEqual(kinds[at - 2:at], ["attach_energy", "reaction_power_declined"])
        self.clean(done)

    def test_other_cards_are_reported(self):
        word = "手札からつけたすぐあとの登録の特殊エネルギーの効果"
        self.found(self.game(), lambda log: log[position(log, kind="reaction_power_declined")].update(trigger=0), word)
        self.found(self.game(), lambda log: log.pop(position(log, kind="attach_energy")), word)


if __name__ == "__main__":
    unittest.main()
