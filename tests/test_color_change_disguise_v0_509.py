"""v0.509（docs/color-change-disguise-v0.509.md）: タケシのキュウコンが「ばける」でモルフォンをのせ、［へんしょく］で色を変えたあと、もとの姿にもどる。
v0.508 までは、色を変えた記録が残り、状態の確かめで内部エラーになった。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, RemoveDisguise, ResolveDecision, UsePokemonPower, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from kyuura_engine import effects as E
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, VENOMOTH = H.WATER, "PMCG2-015"
NINETALES = {"card": "PMCG5-019", "evolved_from": "PMCG5-017"}


def settle(state, target=None):
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, (target,) if target in d.options else d.options[:max(1, d.min_choices)]))
    return state


def shifted(key=C.DEFAULT_SET):
    state = under(H.build_test_state([{"active": dict(NINETALES), "bench": [H.CHANSEY], "hand": [VENOMOTH], "deck": [W] * 5},
                                      {"active": H.SQUIRTLE, "bench": [H.SQUIRTLE], "deck": [W] * 5}], turn_number=7), key)
    pid, card = state.players[0].active.pokemon_id, state.players[0].hand[0]
    state = settle(apply_command(state, UsePokemonPower(0, pid, 0)), card)
    assert state.players[0].active.disguise == card
    water = next(i for i, color in enumerate(E.EnergyType) if color is E.EnergyType.WATER)
    state = apply_command(state, UsePokemonPower(0, pid, 0, card=card))
    asked = state.decision
    for option in asked.options:
        done = apply_command(state, ResolveDecision(0, asked.id, (option,)))
        if done.players[0].active.type_shift is not None and done.players[0].active.type_shift.color is E.EnergyType.WATER:
            return done
    raise AssertionError((water, asked))


class ColorChangeDisguiseTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_back_to_ninetales(self):
        for key in (C.DEFAULT_SET, tr(149)):
            with self.subTest(key=key[0]):
                state = shifted(key)
                self.clean(state)
                self.assertEqual(E.type_readings(state, state.players[0].active), (E.EnergyType.WATER,))
                done = apply_command(state, RemoveDisguise(0, state.players[0].active.pokemon_id))
                active = done.players[0].active
                self.assertEqual((active.type_shift, active.disguise, E.type_readings(done, active)), (None, None, (E.EnergyType.FIRE,)))
                self.clean(done)
                self.clean(apply_command(done, EndTurn(0)))

    def test_the_color_stays_while_disguised(self):
        """のせたままなら、今までどおり記録が残る。"""
        state = shifted()
        after = apply_command(state, EndTurn(0))
        self.assertIsNotNone(after.players[0].active.type_shift)
        self.clean(after)


if __name__ == "__main__":
    unittest.main()
