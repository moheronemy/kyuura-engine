"""v0.531（docs/face-down-switch-dead-end-v0.531.md）: 「ポケモンぎゃくしめい」で、相手が選べる自分の控えがうらのカード（マチスの秘策）だけのとき、行き止まりにならない（v0.531〜v0.573 は
使う前に断った。v0.574 からは使える。docs/face-down-lost-target-v0.574.md）。"""

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision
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
    def test_usable_for_any_card(self):
        """v0.574: 選んだうらのカードがトラッシュしたら、その側は入れ替えずに、相手の側へ進む（v0.573 までは使う前に断った）。"""
        for placed in (H.RATTATA, H.WATER):
            with self.subTest(placed=placed):
                state = reverse(board(placed))
                self.assertEqual((state.decision.player, len(state.decision.options)), (1, 1))
                before = state.players[0].active.pokemon_id
                done = H.apply_kernel(state, ResolveDecision(1, state.decision.id, state.decision.options))
                self.assertEqual(done.players[0].active.pokemon_id == before, placed == H.WATER)

    def test_usable_with_a_face_up_pokemon(self):
        state = reverse(board(H.WATER, (H.CHANSEY,)))
        self.assertEqual(state.decision.player, 1)
        up = next(p.pokemon_id for p in state.players[0].bench if not state.is_face_down(p))
        done = H.apply_kernel(state, ResolveDecision(1, state.decision.id, (up,)))
        self.assertEqual(done.players[0].active.pokemon_id, up)


class CoinTrainerTest(unittest.TestCase):
    """ロケット団員（コインが 2 枚とも「おもて」なら、相手の控えを選ぶ）は、コインの結果によらず使える。"""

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

    def test_usable_for_every_result(self):
        """v0.574: 選んだうらのカードがトラッシュしたら、手札にもどさずに終わる。使えるかは、コインの結果にもうらのカードの中身にもよらない（v0.573 までは使う前に断った）。"""
        results = [(a, b) for a in CoinSide for b in CoinSide]
        for placed in (H.RATTATA, H.WATER):
            for sides in results:
                with self.subTest(placed=placed, sides=sides):
                    self.assertEqual(self.play(placed, (), sides).decision is not None, sides == (CoinSide.HEADS, CoinSide.HEADS))
        for sides in results:  # 相手が［ちえくらべ］を使えるときは、使うかを聞く
            with self.subTest(sides=sides):
                self.assertEqual(self.play(H.WATER, (), sides, active=SLOWKING).decision.player, 0)
        for sides in results:  # おもての控えがいれば、どの結果でも使える
            self.assertEqual(self.play(H.WATER, (H.CHANSEY,), sides).decision is not None, sides == (CoinSide.HEADS, CoinSide.HEADS))


if __name__ == "__main__":
    unittest.main()
