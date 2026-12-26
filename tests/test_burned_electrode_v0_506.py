"""v0.506（docs/burned-electrode-v0.506.md）: ［エネエネ］でエネルギーになったマルマインを［エナジーバーン］で「炎」にして、「ほのおのうず」（リザードン PR1-030・PMCG1-004）でトラッシュする。
v0.505 までは、トラッシュしたマルマインを「炎」エネルギーになったカードとして持つ記録を、状態の確かめが不具合とみなして、内部エラーになった。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, UsePokemonPower, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, F, L = H.WATER, H.FIRE, H.LIGHTNING
ELECTRODE = {"card": "PMCG1-040", "evolved_from": "ES2-016"}


def board(key=C.DEFAULT_SET, damage=0):
    return under(H.build_test_state([{"active": {"card": "PR1-030", "evolved_from": ["PMCG1-014", "PMCG1-017"], "energy": [F, F, F]}, "bench": [dict(ELECTRODE), H.CHANSEY], "deck": [W] * 5},
                                     {"active": {"card": H.CHANSEY, "damage": damage}, "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7), key)


def settle(state, target=None):
    while state.decision is not None:
        d = state.decision
        pick = (target,) if target in d.options else d.options[:max(1, d.min_choices)]
        state = apply_command(state, ResolveDecision(d.player, d.id, pick))
    return state


class BurnedElectrodeTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_discarding_the_electrode(self):
        for key in (C.DEFAULT_SET, tr(149)):
            with self.subTest(key=key[0]):
                state = board(key)
                charizard, electrode = state.players[0].active, state.players[0].bench[0]
                state = settle(apply_command(state, UsePokemonPower(0, electrode.pokemon_id, 0)), charizard.pokemon_id)
                self.assertIn(electrode.card, state.players[0].active.energy)
                state = apply_command(state, UsePokemonPower(0, charizard.pokemon_id, 0))
                self.assertIn((charizard.pokemon_id, electrode.card), state.energy_burn)
                self.clean(state)
                asked = apply_command(state, UseAttack(0, 0))
                self.assertIn(electrode.card, asked.decision.options)
                other = next(o for o in asked.decision.options if o != electrode.card)
                done = settle(apply_command(asked, ResolveDecision(0, asked.decision.id, (electrode.card, other))))
                self.assertIn(electrode.card, done.players[0].discard)
                self.assertEqual((done.energy_burn, done.turn_number), ((), 8))
                self.clean(done)

    def test_knocking_out_the_opponent(self):
        """相手がきぜつして、番の終わりの前にサイドを取る決定を待つ場面。トラッシュしたマルマインの記録が、まだ残っている。"""
        for key in (C.DEFAULT_SET, tr(149)):
            with self.subTest(key=key[0]):
                state = board(key, damage=110)
                charizard, electrode = state.players[0].active, state.players[0].bench[0]
                state = settle(apply_command(state, UsePokemonPower(0, electrode.pokemon_id, 0)), charizard.pokemon_id)
                state = apply_command(state, UsePokemonPower(0, charizard.pokemon_id, 0))
                asked = apply_command(state, UseAttack(0, 0))
                other = next(o for o in asked.decision.options if o != electrode.card)
                prize = apply_command(asked, ResolveDecision(0, asked.decision.id, (electrode.card, other)))
                self.assertEqual((prize.decision.kind, prize.decision.player), ("take_prize", 0))
                self.assertIn(electrode.card, prize.players[0].discard)
                self.assertIn((charizard.pokemon_id, electrode.card), prize.energy_burn)
                self.clean(prize)
                done = settle(prize)
                self.assertEqual(done.energy_burn, ())
                self.clean(done)

    def test_the_state_check_still_finds_another_card(self):
        state = board()
        state = apply_command(state, UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
        bad = state.clone()
        bad.energy_burn = bad.energy_burn + ((state.players[0].active.pokemon_id, state.players[0].bench[1].card),)
        self.assertTrue([p for p in check_invariants(bad) if "エネルギーカードではない" in p])
        self.clean(apply_command(state, EndTurn(0)))


if __name__ == "__main__":
    unittest.main()
