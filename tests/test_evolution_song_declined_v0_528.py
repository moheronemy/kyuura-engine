"""v0.528（docs/evolution-song-declined-v0.528.md）: 「しんかのうた」で、次に選ぶプレイヤーのポケモンがどれも選ぶと止まるときも、選ばない答えで続けられる。"""

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.log_audit import observation_problems, s2a_problems, serialization_problems

WIGGLYTUFF, JIGGLYPUFF, EEVEE = "neo4-090", "neo4-085", "PRN-024"  # イーブイ（［れんさしんか］。ワザの途中の機会は決まらない PW4）


def asked():
    side = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 3}
    state = H.build_test_state([{**side, "active": {"card": WIGGLYTUFF, "evolved_from": [JIGGLYPUFF], "energy": [H.WATER]}, "bench": [H.CHANSEY]},
                                {**side, "active": EEVEE, "bench": [EEVEE]}], turn_number=7, seed=1)
    state.conventions = C.registered_identity(("CS-KYUURA-PLAY-TR150", 1))
    return apply_command(state, UseAttack(0, 0))


class EvolutionSongDeclinedTest(unittest.TestCase):
    def test_next_player_can_decline(self):
        state = asked()
        self.assertEqual((state.decision.kind, state.decision.player), ("evolution_song_pokemon", 0))
        other = apply_command(state, ResolveDecision(0, state.decision.id, ()))
        d = other.decision
        self.assertEqual((d.player, set(d.context_value("unresolved_choices"))), (1, set(d.options)))
        self.assertEqual((check_invariants(other), observation_problems(other), serialization_problems(other)), ([], [], []))
        other = SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(other))).state
        done = apply_command(other, ResolveDecision(1, d.id, ()))
        self.assertEqual((done.decision, done.current_player, s2a_problems(done)), (None, 1, []))
        with self.assertRaises(UnsupportedError) as caught:  # 選ぶと、今までどおり止まる
            apply_command(other, ResolveDecision(1, d.id, d.options[:1]))
        self.assertEqual(caught.exception.code, "UNRESOLVED_ENTRY_POWER_DURING_ATTACK")


if __name__ == "__main__":
    unittest.main()
