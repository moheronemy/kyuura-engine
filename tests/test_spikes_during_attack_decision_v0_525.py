"""v0.525（docs/spikes-during-attack-decision-v0.525.md）: キョウのポッポの「でんれい」で控えから出したポケモンが、相手の［まきびし］で HP 以上になっても、山札を選ぶ決定を待てる
（きぜつの処理は、ワザの要素のあと）。"""

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.log_audit import observation_problems, s2a_problems, serialization_problems

PIDGEY, FORRETRESS, PINECO = "PMCG6-067", "neo2-044", "neo2-005"


def used(damage, bench=2):
    side = {"deck": [H.CHANSEY] + [H.WATER] * 6, "prizes": [H.WATER] * 3}
    state = H.build_test_state([
        {**side, "active": {"card": PIDGEY, "energy": [H.WATER]}, "bench": [{"card": H.RATTATA, "damage": damage}] + [H.CHANSEY] * (bench - 1)},
        {**side, "active": {"card": FORRETRESS, "evolved_from": [PINECO]}, "bench": [H.CHANSEY]}], turn_number=7, seed=1)
    state.conventions = C.registered_identity(("CS-KYUURA-PLAY-TR150", 1))
    state = apply_command(state, UseAttack(0, 0))
    return apply_command(state, ResolveDecision(0, state.decision.id, (state.players[0].bench[0].pokemon_id,)))


class SpikesDuringAttackTest(unittest.TestCase):
    def test_waits_and_falls_after_the_search(self):
        state = used(20)
        self.assertEqual((state.decision.kind, state.players[0].active.damage), ("search_deck", 30))  # コラッタの HP は 30
        self.assertEqual((check_invariants(state), observation_problems(state), serialization_problems(state)), ([], [], []))
        state = SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state
        done = apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))
        self.assertEqual([e["player"] for e in done.log if e["kind"] == "knock_out"], [0])
        self.assertEqual((done.decision.kind, done.decision.player), ("take_prize", 1))
        self.assertEqual((s2a_problems(done), check_invariants(done)), ([], []))

    def test_last_pokemon_loses(self):
        state = used(20, bench=1)
        done = apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))
        done = apply_command(done, ResolveDecision(1, done.decision.id, done.decision.options[:1]))
        self.assertEqual((done.phase.value, done.log[-1]["winner"]), ("game_over", 1))

    def test_smaller_damage_is_unchanged(self):
        state = used(0)
        self.assertEqual((state.decision.kind, state.players[0].active.damage), ("search_deck", 10))
        done = apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))
        self.assertEqual((done.current_player, done.decision), (1, None))


if __name__ == "__main__":
    unittest.main()
