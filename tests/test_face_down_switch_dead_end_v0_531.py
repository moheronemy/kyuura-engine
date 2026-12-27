"""v0.531（docs/face-down-switch-dead-end-v0.531.md）: 「ポケモンぎゃくしめい」で、相手が選べる自分の控えがうらのカード（マチスの秘策）だけなら、使う前に断る。断り方は、本当のカードに
よらない（v0.530 までは、使ったあとにどの答えも受け付けられなかった）。"""

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UnsupportedError
from kyuura_engine import conventions as C
from kyuura_engine.coins import CoinSide
from tests import helpers as H

REVERSE, PLAN, GRUNT = "neo1-075", "PMCG5-093", "PMCG6-089"
SLOWKING = {"card": "neo1-049", "evolved_from": ["neo1-045"]}


def board(placed, bench=()):
    side = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 3}
    state = H.build_test_state([{**side, "active": H.CHANSEY, "bench": list(bench), "hand": [PLAN, placed, REVERSE]},
                                {**side, "active": H.CHANSEY, "bench": [H.CHANSEY]}], turn_number=7, seed=1)
    state.conventions = C.registered_identity(("CS-KYUURA-PLAY-TR150", 1))
    state = H.apply_kernel(state, PlayTrainer(0, state.players[0].hand[0]))
    while state.decision is not None:
        d = state.decision
        choice = next((u for u in d.options if u in state.cards and state.cards[u].card_id == placed), d.options[0])
        state = H.apply_kernel(state, ResolveDecision(d.player, d.id, (choice,)))
    return state


def reverse(state):
    return H.apply_kernel(state, PlayTrainer(0, H.uids(state, 0, "hand", REVERSE)[0]))


class FaceDownSwitchTest(unittest.TestCase):
    def test_refused_for_any_card(self):
        errors = []
        for placed in (H.RATTATA, H.WATER):
            with self.assertRaises(UnsupportedError) as caught:
                reverse(board(placed))
            errors.append((caught.exception.code, str(caught.exception)))
        self.assertEqual(errors[0][0], "UNSUPPORTED_SECRET_PLAN_LOST_TARGET")
        self.assertEqual(errors[0], errors[1])

    def test_usable_with_a_face_up_pokemon(self):
        state = reverse(board(H.WATER, (H.CHANSEY,)))
        self.assertEqual(state.decision.player, 1)
        up = next(p.pokemon_id for p in state.players[0].bench if not state.is_face_down(p))
        done = H.apply_kernel(state, ResolveDecision(1, state.decision.id, (up,)))
        self.assertEqual(done.players[0].active.pokemon_id, up)


class CoinTrainerTest(unittest.TestCase):
    """ロケット団員（コインが 2 枚とも「おもて」なら、相手の控えを選ぶ）は、コインの結果によらず断る。"""

    def play(self, placed, bench, sides, active=H.CHANSEY):
        side = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 3}
        state = H.build_test_state([{**side, "active": active, "bench": list(bench), "hand": [PLAN, placed]},
                                    {**side, "active": H.CHANSEY, "bench": [H.CHANSEY], "hand": [GRUNT]}], turn_number=7, seed=1)
        state.conventions = C.registered_identity(("CS-KYUURA-PLAY-TR150", 1))
        state = H.apply_kernel(state, PlayTrainer(0, state.players[0].hand[0]))
        while state.decision is not None:
            d = state.decision
            state = H.apply_kernel(state, ResolveDecision(d.player, d.id, (d.options[0],)))
        assert state.face_down_cards
        state = H.with_coin_results(H.apply_kernel(state, EndTurn(0)), *sides)
        return H.apply_kernel(state, PlayTrainer(1, H.uids(state, 1, "hand", GRUNT)[0]))

    def test_same_refusal_for_every_result(self):
        results = [(a, b) for a in CoinSide for b in CoinSide]
        errors = set()
        for placed in (H.RATTATA, H.WATER):
            for sides in results:
                with self.subTest(placed=placed, sides=sides), self.assertRaises(UnsupportedError) as caught:
                    self.play(placed, (), sides)
                errors.add((caught.exception.code, str(caught.exception)))
        self.assertEqual({code for code, _ in errors}, {"UNSUPPORTED_SECRET_PLAN_LOST_TARGET"})
        self.assertEqual(len(errors), 1)
        for sides in results:  # 相手が［ちえくらべ］を使えるときも、使うかを聞く前に断る
            with self.subTest(sides=sides), self.assertRaises(UnsupportedError) as caught:
                self.play(H.WATER, (), sides, active=SLOWKING)
            self.assertEqual(caught.exception.code, "UNSUPPORTED_SECRET_PLAN_LOST_TARGET")
        for sides in results:  # おもての控えがいれば、どの結果でも使える
            self.assertEqual(self.play(H.WATER, (H.CHANSEY,), sides).decision is not None, sides == (CoinSide.HEADS, CoinSide.HEADS))


if __name__ == "__main__":
    unittest.main()
