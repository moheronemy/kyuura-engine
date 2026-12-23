"""v0.398（docs/copied-mimic-v0.398.md）: 変身したメタモンが、ウソッキー（PF3-001）の［ものまね］を写して持てる（エンジンの未対応の解消。新しい裁定・続行規約はない）。"""

from __future__ import annotations

import unittest

from kyuura_engine import EngineError, ResolveDecision, UseAttack, UsePokemonPower, apply_command, check_invariants
from kyuura_engine import effects as E
from tests import helpers as H
from tests.audit_games import Game, deck, position
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

DITTO, SUPER, MIMIC, HD, W, F= "PMCG3-042", "ES2-032", "PF3-001", H.CoinSide.HEADS, H.WATER, H.FIGHTING
UNSUPPORTED = "UNSUPPORTED_TRANSFORM_COPIED_POWER"


def options(state, player):
    return [(o.card_id, o.attack_index, o.route, o.problem) for o in E.available_attacks(state, state.players[player].active)]


def super_board(opponent, energy=(W, W, W), **active):
    """［すごいへんしん］のメタモンが、自分のベンチのウソッキーに変身した状態。"""
    state = H.build_test_state([{"active": {"card": SUPER, "energy": list(energy), **active}, "bench": [MIMIC, H.RATTATA]},
                                {"active": {"card": opponent, "energy": [F, F]}, "bench": [H.RATTATA]}], turn_number=7)
    state = apply_command(H.with_coin_results(under(state, tr(100)), HD), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
    return apply_command(state, ResolveDecision(0, state.decision.id, (state.players[0].bench[0].pokemon_id,)))


class CopiedMimicTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((s2a_problems(state), observation_problems(state), check_invariants(state)), ([], [], []))

    def test_game_starts_and_is_played(self):
        """手札のたねポケモンが［へんしん］のメタモンだけで、相手のバトル場がウソッキーでも、対戦を始められる（0.397.0 では、メタモンを出せなかった）。"""
        g = Game((deck({MIMIC: 4, F: 30}), deck({DITTO: 4})), ((MIMIC, F), (DITTO, W)), conventions="CS-KYUURA-PLAY-TR100@1")
        g.place(0, MIMIC).place(1, DITTO).start().attach(0, F).end().attach(1).end(2).attach(1)
        self.assertEqual((options(g.state, 0), options(g.state, 1)), ([(MIMIC, 0, "form", None)],) * 2)
        g.state = H.with_coin_results(g.state, HD, HD)
        g.do(UseAttack(1, 0))  # たたきつける（エネルギーは「水」2 個。どの色としても使える）
        self.assertEqual(g.active(0).damage, 40)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state), check_invariants(g.state)), ([], [], [], []))

    def test_super_transform_uses_the_defenders_attacks(self):
        state = super_board(H.HITMONCHAN)
        self.assertEqual(options(state, 0), [(MIMIC, 0, "form", None), (H.HITMONCHAN, 0, "mimic", None), (H.HITMONCHAN, 1, "mimic", None)])
        self.audited(state)
        used = apply_command(state, UseAttack(0, 1, card=state.players[1].active.card))
        entry = used.log[position(used.log, kind="attack")]
        self.assertEqual((entry["route"], entry["provider"], entry["grantors"]), ("mimic", state.players[1].active.pokemon_id, (state.players[0].active.pokemon_id,)))
        self.assertEqual(used.players[1].active.damage, 40)
        self.audited(used)

    def test_the_cost_is_paid_by_the_ditto(self):
        state = super_board(H.HITMONCHAN, energy=(W,))
        defender = state.players[1].active.card
        with self.assertRaises(EngineError) as caught:
            apply_command(state, UseAttack(0, 1, card=defender))  # スペシャルパンチは 3 個
        self.assertEqual(caught.exception.code, "INSUFFICIENT_ENERGY")
        self.assertEqual(apply_command(state, UseAttack(0, 0, card=defender)).players[1].active.damage, 20)  # ジャブ

    def test_two_mimics_do_not_loop(self):
        state = super_board(MIMIC)
        expected = [(MIMIC, 0, "form", None), (MIMIC, 0, "mimic", None)]
        self.assertEqual((options(state, 0), options(state, 1)), (expected, expected))

    def test_status_removes_the_form_and_the_power(self):
        """「ねむり・マヒ・こんらん」のメタモンは変身していないので、［ものまね］も持たない。"""
        for status in ("sleep", "paralysis", "confusion"):
            with self.subTest(status=status):
                state = H.build_test_state([{"active": {"card": DITTO, "energy": [W, W], status: True}, "bench": [H.RATTATA]}, {"active": MIMIC, "bench": [H.RATTATA]}], turn_number=7)
                self.assertEqual((options(state, 0), E.form_problems(state)), ([], []))

    def test_other_supplying_powers_still_stop(self):
        """［サイコリンク］・［にんぎょうつかい］は、確かめていないので今までどおり止める（［げんしのきおく］は v0.409 で確かめた）。"""
        for card in ("PMCG6-053", "GD6-004", "ES3-025"):
            with self.subTest(card=card):
                state = H.build_test_state([{"active": DITTO, "bench": [H.RATTATA]}, {"active": card, "bench": [H.RATTATA]}], turn_number=7)
                self.assertEqual([code for code, _ in E.form_problems(state)], [UNSUPPORTED])


if __name__ == "__main__":
    unittest.main()
