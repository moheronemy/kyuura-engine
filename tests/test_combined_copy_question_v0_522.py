"""v0.522（docs/combined-copy-question-v0.522.md）: ミラクルエネルギーをつけたミュウの「サイコデュープ」の条件が決まらないとき、候補の取得が例外で失敗しない（その候補だけが止まる）。"""

import unittest

from kyuura_engine import UnsupportedError, UseAttack, apply_command
from kyuura_engine import conventions as C
from kyuura_engine.legal_actions import ActionHost
from tests import helpers as H

MEW, MIRACLE, CHARMANDER = "PR1-021", "neo4-113", "PMCG1-014"


def board(energy):
    side = {"deck": [H.WATER] * 6, "prizes": [H.WATER] * 3, "bench": [H.CHANSEY]}
    state = H.build_test_state([{**side, "active": {"card": MEW, "energy": list(energy)}, "hand": [H.WATER]},
                                {**side, "active": {"card": CHARMANDER, "energy": [H.FIRE]}}], turn_number=7, seed=1)
    state.conventions = C.registered_identity(("CS-KYUURA-PLAY-TR150", 1))
    return state


class CombinedCopyQuestionTest(unittest.TestCase):
    def candidates(self, state):
        return {c["kind"]: c for c in ActionHost.from_state(state).session(0).candidates()["candidates"]}

    def test_candidates_are_listed(self):
        """相手のヒトカゲの「ひのこ」は、自分の「炎」エネルギーカードをトラッシュする。ミラクルエネルギーが当たるかは決まらない（MEC1）。"""
        state = board([H.PSYCHIC, MIRACLE])
        found = self.candidates(state)
        self.assertIn("end_turn", found)
        self.assertIn("attach_energy", found)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, UseAttack(0, 1))
        self.assertEqual(caught.exception.code, "UNRESOLVED_MIRACLE_ENERGY_AS_TYPE")

    def test_other_boards_are_unchanged(self):
        self.assertIn("use_attack", self.candidates(board([H.PSYCHIC, H.FIRE, H.FIRE])))


if __name__ == "__main__":
    unittest.main()
