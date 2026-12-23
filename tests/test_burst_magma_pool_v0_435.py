"""v0.435（docs/burst-magma-pool-v0.435.md）: ライコウの［いなびかり］でベンチにもどったマグカルゴの［やけのこり］が処理されず、``pending_moves`` に残っていた不具合。"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, EndTurn, ResolveDecision, Retreat, apply_command
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.audit_games import Game, deck
from tests.log_audit import log_problems, observation_problems, s2a_problems

RAIKOU, MAGCARGO, L, F, W = "neo3-029", "neo3-009", H.LIGHTNING, H.FIRE, H.WATER


def slugma():
    from kyuura_engine.cards import load_card_pool

    pool = load_card_pool().definitions
    return next(i for i, d in sorted(pool.items()) if d.name_ja == pool[MAGCARGO].evolves_from and d.supported)


def board(energy):
    """プレイヤー 1 の番。ライコウの前に、``energy`` のついたプレイヤー 0 のマグカルゴ。"""
    return H.build_test_state([{"active": {"card": MAGCARGO, "evolved_from": slugma(), "energy": list(energy)}, "bench": [H.RATTATA, H.CHANSEY], "deck": [W] * 8},
                               {"active": {"card": RAIKOU, "energy": [L]}, "bench": [H.RATTATA], "hand": [L], "deck": [W] * 8}], turn_number=8, current_player=1)


def choose(state, option=None):
    d = state.decision
    return apply_command(state, ResolveDecision(d.player, d.id, (d.options[0] if option is None else option,)))


class BurstMagmaPoolTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((s2a_problems(state), observation_problems(state), state.pending_moves), ([], [], ()))
        self.assertEqual(S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state))).state.log, state.log)  # 直す前は、保存の境界の外として断られた

    def burst(self, energy):
        state = board(energy)
        asked = apply_command(state, AttachEnergy(1, H.uids(state, 1, "hand", L)[0], state.players[1].active.card))
        self.audited(asked)
        return state, choose(asked)

    def test_the_fire_energy_moves_to_the_new_active(self):
        state, done = self.burst((F,))
        old, (fire,) = state.players[0].active.pokemon_id, state.players[0].active.energy
        self.assertEqual([e["kind"] for e in done.log[len(state.log):]], ["attach_energy", "pokemon_power", "switch", "magma_pool"])
        self.assertEqual((done.players[0].active.energy, [p.energy for p in done.players[0].bench if p.pokemon_id == old]), ([fire], [[]]))
        self.assertIsNone(done.decision)
        self.audited(done)

    def test_two_colors_and_no_fire(self):
        for energy, moved in (((F, W), 1), ((W,), 0)):
            with self.subTest(energy=energy):
                _, done = self.burst(energy)
                self.assertEqual(sum(e["kind"] == "magma_pool" for e in done.log), moved)
                self.assertEqual(len(done.players[0].active.energy), moved)
                self.audited(done)

    def test_a_later_command_has_no_stale_reaction(self):
        """直す前は、処理していない反応が次の番の操作まで残り、対戦を保存できなかった。"""
        _, done = self.burst((F,))
        later = apply_command(done, EndTurn(1))
        self.audited(later)
        after = apply_command(later, Retreat(0, (), later.players[0].bench[0].card))
        self.assertEqual(sum(e["kind"] == "magma_pool" for e in after.log), 1)
        self.audited(after)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: 進化したマグカルゴの前で、ライコウに「雷」エネルギーをつける。"""
        base = slugma()
        g = Game((deck({base: 4, MAGCARGO: 4, H.RATTATA: 4, F: 8}), deck({RAIKOU: 4, L: 12})), ((base, MAGCARGO, H.RATTATA, F), (RAIKOU, L)))
        g.place(0, base, (H.RATTATA,)).place(1, RAIKOU).start().attach(0, F).end(2).evolve(0, MAGCARGO).end().attach(1, L).answer()
        self.assertEqual([e["kind"] for e in g.state.log[-2:]], ["switch", "magma_pool"])
        self.assertEqual(log_problems(g.state), [])
        self.audited(g.state)


if __name__ == "__main__":
    unittest.main()
