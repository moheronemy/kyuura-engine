"""v0.530（docs/face-down-dead-end-v0.530.md）: ［エネエネ］でつけられるのが、「たねポケモン」でない自分のうらのカード（マチスの秘策）だけなら、使う前に断る（v0.529 までは、使ったあとに
どの答えも受け付けられなかった）。コインのあとに選ぶ［かおりのわな］は、コインの結果によらず断る。"""

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UnsupportedError, UsePokemonPower, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine.coins import CoinSide
from tests import helpers as H

ELECTRODE, VOLTORB, PLAN = "PMCG1-040", "PMCG1-037", "PMCG5-093"


def board(placed, bench=()):
    """マルマインと、うらにしてベンチに出した ``placed``。"""
    side = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 3}
    state = H.build_test_state([{**side, "active": {"card": ELECTRODE, "evolved_from": [VOLTORB]}, "bench": list(bench), "hand": [PLAN, placed]},
                                {**side, "active": H.CHANSEY, "bench": [H.CHANSEY]}], turn_number=7, seed=1)
    state.conventions = C.registered_identity(("CS-KYUURA-PLAY-TR150", 1))
    state = H.apply_kernel(state, PlayTrainer(0, state.players[0].hand[0]))
    while state.decision is not None:
        d = state.decision
        state = H.apply_kernel(state, ResolveDecision(d.player, d.id, tuple(d.options[:1])))
    assert state.face_down_cards
    return state


def buzzap(state):
    return H.apply_kernel(state, UsePokemonPower(0, state.players[0].active.pokemon_id, 0))


def trap(placed, bench, side):
    """相手の控えが、うらにした ``placed`` と ``bench`` のときに、［かおりのわな］を使う（コインは ``side``）。"""
    base = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 3}
    state = H.build_test_state([{**base, "active": H.CHANSEY, "bench": list(bench), "hand": [PLAN, placed]},
                                {**base, "active": {"card": "PMCG5-015", "evolved_from": ["PMCG5-005", "PMCG5-011"]}, "bench": [H.CHANSEY]}], turn_number=7, seed=1)
    state.conventions = C.registered_identity(("CS-KYUURA-PLAY-TR150", 1))
    state = H.apply_kernel(state, PlayTrainer(0, state.players[0].hand[0]))
    while state.decision is not None:
        d = state.decision
        state = H.apply_kernel(state, ResolveDecision(d.player, d.id, tuple(d.options[:1])))
    assert state.face_down_cards
    state = H.with_coin_results(H.apply_kernel(state, EndTurn(0)), side)
    return H.apply_kernel(state, UsePokemonPower(1, state.players[1].active.pokemon_id, 0))


class FaceDownDeadEndTest(unittest.TestCase):
    def test_coin_does_not_change_the_refusal(self):
        errors = set()
        for placed in (H.RATTATA, H.WATER):
            for side in CoinSide:
                with self.subTest(placed=placed, side=side), self.assertRaises(UnsupportedError) as caught:
                    trap(placed, (), side)
                errors.add((caught.exception.code, str(caught.exception)))
        self.assertEqual({code for code, _ in errors}, {"UNSUPPORTED_SECRET_PLAN_LOST_TARGET"})
        self.assertEqual(len(errors), 1)
        for side in CoinSide:  # おもての控えがいれば、どちらの結果でも使える
            self.assertEqual(trap(H.WATER, (H.CHANSEY,), side).decision is not None, side is CoinSide.HEADS)

    def test_refused_before_use(self):
        state = board(H.WATER)
        with self.assertRaises(UnsupportedError) as caught:
            buzzap(state)
        self.assertEqual(caught.exception.code, "UNSUPPORTED_SECRET_PLAN_LOST_TARGET")
        self.assertNotIn("water", str(caught.exception))

    def test_usable_with_another_target(self):
        for placed, bench in ((H.RATTATA, ()), (H.WATER, (H.CHANSEY,))):
            with self.subTest(placed=placed):
                state = buzzap(board(placed, bench))
                pid = next(p.pokemon_id for p in state.players[0].bench if not state.is_face_down(p) or placed == H.RATTATA)
                done = state
                done = H.apply_kernel(done, ResolveDecision(0, done.decision.id, (pid,)))
                self.assertEqual(check_invariants(done), [])


if __name__ == "__main__":
    unittest.main()
