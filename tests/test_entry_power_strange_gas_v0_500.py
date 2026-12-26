"""v0.500（docs/entry-power-strange-gas-v0.500.md）: ドガースの「ふしぎなガス」がはたらく場で、場に出たときの特殊能力を持つカード（やさしいトゲチックなど）を手札に持つ。
v0.499 までは、まだ場にないカードの持ち主を渡さずに特殊能力が消えているかを確かめて、操作の候補の作成と進化が例外になった。"""

from __future__ import annotations

import unittest

from kyuura_engine import EvolvePokemon, ResolveDecision, UnsupportedError, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from kyuura_engine import effects as E
from kyuura_engine.legal_actions import ActionHost
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, G, KOFFING, TOGEPI, TOGETIC = H.WATER, "PMCG1-097", "ES2-003", "PR1-065", "neo4-095"


def gassed(key=C.DEFAULT_SET, tower=False):
    """プレイヤー 0 のドガースが「ふしぎなガス」を使い、プレイヤー 1 の番になった盤面。"""
    state = under(H.build_test_state([{"active": {"card": KOFFING, "energy": [G] * 2}, "bench": [H.CHANSEY], "hand": [TOGETIC], "deck": [W] * 5},
                                      {"active": TOGEPI, "bench": [H.CHANSEY], "hand": [TOGETIC, W], "deck": [W] * 5}], turn_number=7), key)
    state = apply_command(state, UseAttack(0, 0))
    while state.decision is not None:
        state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:1]))
    assert E.strange_gas_effects(state, 1)
    return state


class EntryPowerStrangeGasTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_candidates(self):
        for key in (C.DEFAULT_SET, tr(149)):
            with self.subTest(key=key[0]):
                state = gassed(key)
                self.assertEqual(state.current_player, 1)
                for actor in (0, 1):
                    ActionHost.from_state(state).session(actor).candidates()
                self.clean(state)

    def test_evolving(self):
        """進化は、今までどおり未裁定（ふしぎなガスのあとに進化したポケモンの特殊能力）として止まる。例外にならない。"""
        for key in (C.DEFAULT_SET, tr(149)):
            with self.subTest(key=key[0]):
                state = gassed(key)
                with self.assertRaises(UnsupportedError) as caught:
                    apply_command(state, EvolvePokemon(1, H.uids(state, 1, "hand", TOGETIC)[0], state.players[1].active.pokemon_id))
                self.assertEqual(caught.exception.code, "UNRESOLVED_STRANGE_GAS_NEW_POKEMON")

    def test_the_side_is_the_owner_of_the_card(self):
        """止まるのは、効果を受けたプレイヤーのカードだけ。使った側のカードの特殊能力は消えない。"""
        state = gassed()
        mine, theirs = (H.uids(state, p, "hand", TOGETIC)[0] for p in (0, 1))
        self.assertIsNotNone(E.applicable_entry_power(state, mine, from_hand=True))
        self.assertIsNone(E.applicable_entry_power(state, theirs, from_hand=True))


if __name__ == "__main__":
    unittest.main()
