"""v0.526（docs/chaos-gym-entry-power-v0.526.md）: 錯乱ジムで相手が借りた「マチス」で、場に出たときに使える特殊能力を持つポケモン（アンノーン[E]）を出すと、使うかを聞き、使える。"""

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.log_audit import observation_problems, s2a_problems, serialization_problems

UNOWN, SURGE, CHAOS = "PF2-002", "GD3-021", "PMCG5-087"


def asked():
    """プレイヤー 0 の「マチス」を、錯乱ジムの「うら」でプレイヤー 1 が借りて使い、アンノーン[E] をバトル場に出した。"""
    side = {"deck": [H.WATER] * 12, "prizes": [H.WATER] * 3}
    state = H.build_test_state([{**side, "active": H.CHANSEY, "bench": [H.CHANSEY], "hand": [CHAOS, SURGE, H.CHANSEY]},
                                {**side, "active": H.CHANSEY, "bench": [H.CHANSEY], "hand": [UNOWN, H.WATER]}], turn_number=7, seed=1)
    state.conventions = C.registered_identity(("CS-KYUURA-PLAY-TR150", 1))
    state = H.apply_kernel(state, PlayTrainer(0, state.players[0].hand[0]))
    state = H.apply_kernel(H.with_coin_results(state, H.CoinSide.TAILS), PlayTrainer(0, state.players[0].hand[0]))
    for _ in range(6):
        d = state.decision
        if d.kind == "entry_power":
            return state
        choice = next((o for o in d.options if o in state.cards and state.cards[o].card_id == UNOWN), d.options[0])
        state = H.apply_kernel(state, ResolveDecision(d.player, d.id, (choice,)))
    raise AssertionError("使う機会の決定が出ない")


class ChaosGymEntryPowerTest(unittest.TestCase):
    def finish(self, state, use, accept):
        """使う・使わないと答え、そのあとの決定に ``accept``（手札をもどす）で答える。"""
        first = True
        while state.decision is not None:
            d = state.decision
            self.assertEqual((check_invariants(state), observation_problems(state), serialization_problems(state)), ([], [], []))
            state = SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state
            take = use if first else accept
            state = H.apply_kernel(state, ResolveDecision(d.player, d.id, tuple(d.options[:1]) if take else ()))
            first = False
        return state

    def test_used_in_the_opponents_turn(self):
        for accept in (True, False):
            with self.subTest(accept=accept):
                state = asked()
                self.assertEqual((state.decision.player, state.current_player), (1, 0))
                done = self.finish(state, True, accept)
                self.assertEqual([e["power"] for e in done.log if e["kind"] == "pokemon_power"], ["ENGAGE[エンゲージ]"])
                self.assertEqual((done.current_player, done.phase.value, done.cards[done.players[1].active.card].card_id), (0, "main", UNOWN))
                self.assertEqual((s2a_problems(done), check_invariants(done)), ([], []))

    def test_declined(self):
        done = self.finish(asked(), False, False)
        self.assertEqual(len([e for e in done.log if e["kind"] == "entry_power_declined"]), 1)
        self.assertEqual(check_invariants(done), [])


if __name__ == "__main__":
    unittest.main()
