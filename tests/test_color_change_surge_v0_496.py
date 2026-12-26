"""v0.496（docs/color-change-surge-v0.496.md）: ［へんしょく］で色を変えたモルフォン（PMCG2-015）を、「マチス」で控えにもどす。
v0.495 までは、状態の確かめが「マチス」の入れ替えをベンチにもどった記録に数えず、内部エラーになった。"""

from __future__ import annotations

import unittest

import dataclasses

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UsePokemonPower, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, VENOMOTH, CHARMANDER = H.WATER, "PMCG2-015", "PMCG1-014"
SURGES = ("PMCG5-092", "GD3-021")


def settle(state):
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
    return state


def shifted(surge, key=C.DEFAULT_SET):
    state = under(H.build_test_state([{"active": {"card": VENOMOTH, "evolved_from": "PMCG2-004"}, "bench": [H.PONYTA], "hand": [surge, H.CHANSEY], "deck": [W] * 5},
                                      {"active": CHARMANDER, "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7), key)
    return settle(apply_command(state, UsePokemonPower(0, state.players[0].active.pokemon_id, 0)))


class ColorChangeSurgeTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_surge(self):
        for surge in SURGES:
            for key in (C.DEFAULT_SET, tr(149)):
                with self.subTest(surge=surge, key=key[0]):
                    state = shifted(surge, key)
                    pid = state.players[0].active.pokemon_id
                    self.assertFalse(state.players[0].active.type_shift.returned_to_bench)
                    done = settle(apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", surge)[0])))
                    self.assertEqual(done.card_def(done.players[0].active.card).id, H.CHANSEY)
                    moved = done.find_pokemon(pid)[1]
                    self.assertTrue(moved in done.players[0].bench and moved.type_shift.returned_to_bench)
                    self.clean(done)
                    self.clean(apply_command(done, EndTurn(0)))

    def test_the_state_check_still_finds_a_wrong_record(self):
        state = shifted(SURGES[0])
        done = settle(apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", SURGES[0])[0])))
        for source, flag in ((done, False), (state, True)):
            bad = source.clone()
            pokemon = next(p for p in bad.players[0].in_play() if p.type_shift is not None)
            pokemon.type_shift = dataclasses.replace(pokemon.type_shift, returned_to_bench=flag)
            self.assertTrue([p for p in check_invariants(bad) if "ベンチにもどったか" in p])


if __name__ == "__main__":
    unittest.main()
