"""v0.350（docs/combined-cost-before-conditions-v0.350.md）: ミュウの「サイコデュープ」が、必要なエネルギーのついていない相手のワザを、ほかの条件が決まらないワザ（HC9）として止める誤りの直し。"""

from __future__ import annotations

import unittest

from kyuura_engine import IllegalActionError, UnsupportedError, UseAttack, apply_command
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests.test_fossil_basic_virtual_attacks_v0_120 import F, MEW_PR, PS, W, snap, spec, table, use

ARCANINE, GROWLITHE, R = H.ARCANINE, H.GROWLITHE, H.FIRE  # ウィンディ（0: かえんほうしゃ 炎炎無・1: とっしん 炎炎無無）
HC9 = "UNRESOLVED_COPIED_ATTACK"


def mew(energy, opponent=ARCANINE, **extra):
    below = {"below": (GROWLITHE,)} if opponent == ARCANINE else {}
    return table(spec(MEW_PR, energy), opponent=spec(opponent, **below), **extra)


class CombinedCostFirstTest(unittest.TestCase):
    def refused(self, state, code, error):
        for mode in (None, *PREFLIGHT_MODES):
            with self.subTest(mode=mode):
                before = snap(state)
                with self.assertRaises(error) as caught:
                    apply_command(state, UseAttack(0, 1)) if mode is None else H.apply_kernel(state, UseAttack(0, 1), preflight=mode)
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(snap(state), before)

    def test_unpayable_attacks_are_an_illegal_declaration(self):
        """超 1 個だけのミュウ: 相手のワザはどれも払えないので、使えない（止める問いではない）。"""
        self.refused(mew((PS,)), "INSUFFICIENT_ENERGY", IllegalActionError)
        self.refused(mew((PS, W, W, W)), "INSUFFICIENT_ENERGY", IllegalActionError)

    def test_an_unpayable_attack_does_not_hide_a_payable_one(self):
        """払えるワザがほかにあれば、それだけを選べる。払えない「かえんほうしゃ」は、選択にも、止める選択にも出ない。"""
        state = mew((PS, F), opponent_bench=(H.HITMONCHAN,))
        asked = use(state, 1)
        self.assertEqual([asked.decision.context_value("copy_attacks")[i] for i in asked.decision.options], [(H.HITMONCHAN, 0)])
        self.assertFalse(asked.decision.context_value("unresolved_choices", ()))

    def test_payable_attack_is_copied_as_before(self):
        asked = use(mew((PS, R, R, W)), 1)
        self.assertIn((ARCANINE, 0), [asked.decision.context_value("copy_attacks")[i] for i in asked.decision.options])

    def test_payable_without_the_card_still_depends_on_the_text(self):
        """必要なエネルギーを払えるが、はがす「炎」エネルギーカードがない（レインボーエネルギーで払う）場面は、今までどおり止まる。"""
        with self.assertRaises(UnsupportedError):
            use(mew((PS, "PMCG4-065", "PMCG4-065", W)), 1)


if __name__ == "__main__":
    unittest.main()
