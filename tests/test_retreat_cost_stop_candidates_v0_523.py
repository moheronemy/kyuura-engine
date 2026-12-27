"""v0.523（docs/retreat-cost-stop-candidates-v0.523.md）: ベイビィポケモンの姿の［へんしん］のメタモンと「でこぼこジム」で、にげるエネルギーが決まらないとき、候補の取得が例外で失敗しない
（「にげる」だけを、止まる候補として示す）。"""

import unittest

from kyuura_engine import PlayTrainer, Retreat, UnsupportedError, apply_command
from kyuura_engine import conventions as C
from kyuura_engine.legal_actions import EXECUTABLE, ActionHost
from tests import helpers as H

DITTO, BABY, GYM = "PMCG3-042", "neo1-044", "neo4-110"


def board(opponent):
    side = {"deck": [H.WATER] * 6, "prizes": [H.WATER] * 3, "bench": [H.CHANSEY]}
    state = H.build_test_state([{**side, "active": {"card": DITTO, "energy": [H.WATER, H.WATER]}, "hand": [H.WATER, GYM]}, {**side, "active": opponent}], turn_number=7, seed=1)
    state.conventions = C.registered_identity(("CS-KYUURA-PLAY-TR150", 1))
    return apply_command(state, PlayTrainer(0, state.players[0].hand[1]))


class RetreatCostStopTest(unittest.TestCase):
    def test_only_the_retreat_stops(self):
        state = board(BABY)
        found = {c["kind"]: c for c in ActionHost.from_state(state).session(0).candidates()["candidates"]}
        self.assertIn("attach_energy", found)
        self.assertIn("end_turn", found)
        self.assertNotIn(found["retreat"]["processability"], EXECUTABLE)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, Retreat(0, tuple(state.players[0].active.energy[:1]), state.players[0].bench[0].card))
        self.assertEqual(caught.exception.code, "UNRESOLVED_TRANSFORM_BABY_AND_BASIC")

    def test_other_forms_can_retreat(self):
        found = {c["kind"]: c for c in ActionHost.from_state(board(H.CHANSEY)).session(0).candidates()["candidates"]}
        self.assertIn(found["retreat"]["processability"], EXECUTABLE)


if __name__ == "__main__":
    unittest.main()
