"""v0.518（docs/copied-reaction-power-log-v0.518.md）: 変身で写したカードの反応の特殊能力（［エナジーしんか］など）のログ ``pokemon_power`` に、そのカード（``card``）を書く。［すごいへんしん］をした番に
写した［エナジーしんか］を使っても、［すごいへんしん］の 2 回目と数えない。"""

import unittest

from kyuura_engine import AttachEnergy, ResolveDecision, UsePokemonPower, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems, serialization_problems

SUPER, CLASSIC, EEVEE, W = "ES2-032", "PMCG3-042", "neo2-049", H.WATER
HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS
TR = "CS-KYUURA-PLAY-TR149"


def attached(ditto, *coins):
    """相手のイーブイの姿のメタモンに手札からエネルギーをつけ、［エナジーしんか］を使うかを聞かれた状態。［すごいへんしん］なら、同じ番に変身している。"""
    side = {"deck": [W] * 6, "prizes": [W] * 3}
    state = H.build_test_state([{**side, "active": {"card": ditto}, "bench": [H.CHANSEY], "hand": [W]}, {**side, "active": EEVEE, "bench": [H.CHANSEY]}], turn_number=7, seed=1)
    state.conventions = C.registered_identity((TR, 1))
    if ditto == SUPER:
        state = H.apply_kernel(H.with_coin_results(state, HD, *coins), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
        state = H.apply_kernel(state, ResolveDecision(0, state.decision.id, (state.players[1].active.pokemon_id,)))
    else:
        state = H.with_coin_results(state, *coins)
    return H.apply_kernel(state, AttachEnergy(0, state.players[0].hand[0], state.players[0].active.card))


class CopiedReactionPowerTest(unittest.TestCase):
    def test_used_in_the_turn_of_the_change(self):
        for ditto in (SUPER, CLASSIC):
            for side in (HD, TL):
                with self.subTest(ditto=ditto, side=side):
                    state = attached(ditto, side)
                    self.assertEqual(state.decision.kind, "reaction_power")
                    used = H.apply_kernel(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))
                    declared = used.log[position(used.log, kind="pokemon_power", power="エナジーしんか")]
                    self.assertEqual((declared["pokemon"], declared["card"]), (used.players[0].active.card, used.players[1].active.card))
                    self.assertEqual(used.power_uses_this_turn, ((used.players[0].active.pokemon_id, 0),) if ditto == SUPER else ())
                    self.assertEqual((check_invariants(used), s2a_problems(used), observation_problems(used), serialization_problems(used)), ([], [], [], []))
                    again = SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(used))).state
                    while again.decision is not None:
                        d = again.decision
                        again = H.apply_kernel(again, ResolveDecision(d.player, d.id, tuple(d.options[:d.min_choices])))
                    self.assertEqual((again.phase.value, check_invariants(again)), ("main", []))

    def test_own_power_is_unchanged(self):
        """いちばん上のカードの力なら、今までどおり ``card`` を書かない。"""
        side = {"deck": [W] * 6, "prizes": [W] * 3}
        state = H.build_test_state([{**side, "active": EEVEE, "bench": [H.CHANSEY], "hand": [W]}, {**side, "active": H.CHANSEY}], turn_number=7, seed=1)
        state = H.apply_kernel(H.with_coin_results(state, TL), AttachEnergy(0, state.players[0].hand[0], state.players[0].active.card))
        used = H.apply_kernel(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))
        self.assertNotIn("card", used.log[position(used.log, kind="pokemon_power")])

    def test_log_audit_from_the_start(self):
        g = Game((deck({CLASSIC: 4, W: 30}), deck({EEVEE: 4, W: 30})), ((CLASSIC, W), (EEVEE,)), conventions=f"{TR}@1")
        g.place(0, CLASSIC).place(1, EEVEE).start()
        g.state = H.with_coin_results(g.state, TL)
        g.attach(0, W).answer().end()
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))
        at = position(g.state.log, kind="pokemon_power")
        self.assertNotEqual(log_problems(rewritten(g.state, lambda log: log[at].pop("card"))), [])


if __name__ == "__main__":
    unittest.main()
