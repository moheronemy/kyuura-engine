"""v0.576（docs/spikes-scram-after-trainer-v0.576.md）: トレーナーでバトル場に出たタケシのオコリザルが、［まきびし］の 10 ダメージで残りHP「10」になったら、［ずらかる］がはたらく。"""

import unittest

from kyuura_engine import PlayTrainer, PromoteActive, ResolveDecision, Retreat, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine.state import Phase
from tests import helpers as H
from tests.log_audit import observation_problems, s2a_problems, serialization_problems

PRIMEAPE = {"card": "PMCG5-051", "evolved_from": [H.BROCKS_MANKEY]}  # タケシのオコリザル（HP 70）
FORRETRESS = {"card": "neo2-044", "evolved_from": ["neo4-005"]}  # フォレトス
SWITCH, WARP, REVERSE, SCOOP_UP = "PMCG1-073", "PMCG6-080", "neo1-075", "PMCG1-092"
SETS = (None, "CS-KYUURA-PLAY-TR171")


def board(hand, *, damage=50, active=H.CHANSEY, mine=(), theirs=(H.CHANSEY,), primeape=PRIMEAPE, key=None):
    side = {"deck": [H.WATER] * 6, "prizes": [H.WATER] * 3}
    state = H.build_test_state([{**side, "active": active, "bench": [{**primeape, "damage": damage, "energy": [H.FIGHTING]}, *mine], "hand": hand},
                                {**side, "active": H.CHANSEY, "bench": [FORRETRESS, *theirs]}], turn_number=7, seed=1)
    if key is not None:
        state.conventions = C.registered_identity((key, 1))
    return state


def play(state):
    return H.apply_kernel(state, PlayTrainer(0, state.players[0].hand[0]))


def answer(state, *choices):
    return H.apply_kernel(state, ResolveDecision(state.decision.player, state.decision.id, choices))


class SpikesScramTest(unittest.TestCase):
    def scrammed(self, before, state, pokemon):
        """オコリザルとついていたカードは、すべて山札にもどった。きぜつではない。バトル場に出すポケモンを選んで、番が続く。"""
        kinds = [e["kind"] for e in state.log[len(before.log):]]
        self.assertEqual([kinds.count(k) for k in ("spikes_damage", "scram", "knock_out")], [1, 1, 0])
        self.assertIsNone(state.find_pokemon(pokemon.pokemon_id))
        self.assertTrue(set(pokemon.cards()) <= set(state.players[0].deck))
        self.assertEqual((state.decision.kind, state.decision.player, state.trainer_in_use), ("promote_active", 0, None))
        self.assertEqual((check_invariants(state), observation_problems(state), serialization_problems(state)), ([], [], []))
        done = H.apply_kernel(state, PromoteActive(0, state.players[0].bench[0].card))
        self.assertEqual((done.phase, done.current_player, check_invariants(done), s2a_problems(done)), (Phase.MAIN, 0, [], []))
        return done

    def test_switch(self):
        for key in SETS:
            with self.subTest(key=key):
                state = board([SWITCH], key=key)
                primeape = state.players[0].bench[0]
                state = play(state)
                self.scrammed(state, answer(state, primeape.pokemon_id), primeape)

    def test_warp_point_and_reverse(self):
        for card in (WARP, REVERSE):
            with self.subTest(card=card):
                before = state = play(board([card], mine=[H.RATTATA]))
                primeape = state.players[0].bench[0]
                while state.decision is not None and state.decision.kind == "select_pokemon":
                    options = state.decision.options
                    state = answer(state, primeape.pokemon_id if primeape.pokemon_id in options else next(o for o in options if o != state.players[1].bench[0].pokemon_id))
                self.scrammed(before, state, primeape)

    def test_retreat_was_already_right(self):
        state = board([], active={"card": H.CHANSEY, "energy": [H.WATER]})
        primeape = state.players[0].bench[0]
        self.scrammed(state, H.apply_kernel(state, Retreat(0, tuple(state.players[0].active.energy), primeape.card)), primeape)

    def test_other_remaining_hp(self):
        """残りHPが「10」にならなければ、はたらかない。"""
        for damage in (0, 40):
            with self.subTest(damage=damage):
                state = play(board([SWITCH], damage=damage))
                done = answer(state, state.players[0].bench[0].pokemon_id)
                self.assertEqual((done.players[0].active.damage, done.decision, [e for e in done.log if e["kind"] == "scram"]), (damage + 10, None, []))

    def test_knock_out_at_the_same_time_as_before(self):
        """比べるもの: ［ずらかる］のないポケモンなら、同じ時点（トレーナーを使い終えたあと）にきぜつする。"""
        for card in (SWITCH, REVERSE):
            with self.subTest(card=card):
                state = play(board([card], primeape={"card": H.RATTATA}, damage=20, mine=[H.CHANSEY]))
                target = state.players[0].bench[0].pokemon_id
                while state.decision is not None and state.decision.kind == "select_pokemon":
                    options = state.decision.options
                    state = answer(state, target if target in options else options[0])
                kinds = [e["kind"] for e in state.log]
                self.assertEqual((kinds.count("knock_out"), kinds.index("discard_trainer") < kinds.index("knock_out")), (1, True))

    def test_last_pokemon(self):
        """ほかに出せるポケモンがいなければ、場にポケモンがいないので負け。"""
        state = play(board([SCOOP_UP], active=H.RATTATA))
        primeape = state.players[0].bench[0]
        state = answer(state, state.players[0].active.pokemon_id)
        while state.decision is not None:
            state = answer(state, *state.decision.options[:1])
        self.assertIsNone(state.find_pokemon(primeape.pokemon_id))
        self.assertEqual((state.phase, state.log[-1]["kind"], state.log[-1]["winner"], check_invariants(state)), (Phase.GAME_OVER, "game_end", 1, []))


if __name__ == "__main__":
    unittest.main()
