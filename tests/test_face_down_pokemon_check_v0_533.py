"""v0.533（docs/face-down-pokemon-check-v0.533.md）: 悪エネルギー・くろこげマーカーのあるポケモンチェックの前の確かめで、うらのカード（マチスの秘策）の HP を読まない（v0.532 までは、番を終える操作を断るか、
対戦を止めていた）。"""

import unittest

from kyuura_engine import EndTurn, Phase, PlayTrainer, ResolveDecision, apply_command, check_invariants
from kyuura_engine import conventions as C
from tests import helpers as H
from tests.log_audit import observation_problems, s2a_problems

PLAN, DK = "PMCG5-093", H.DARKNESS_ENERGY_NEO1


def board(placed, active, *, key=("CS-KYUURA-PLAY-TR150", 1)):
    """プレイヤー 0 の控えに、うらにした ``placed`` がいる盤面。"""
    side = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 3}
    state = H.build_test_state([{**side, "active": active, "bench": [H.RATTATA], "hand": [PLAN, placed]}, {**side, "active": H.CHANSEY, "bench": [H.CHANSEY]}], turn_number=7, seed=1)
    state.conventions = C.registered_identity(key)
    state = apply_command(state, PlayTrainer(0, state.players[0].hand[0]))
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, tuple(d.options[:1])))
    assert state.face_down_cards
    return state


class FaceDownPokemonCheckTest(unittest.TestCase):
    def test_turn_ends(self):
        for key in (("CS-KYUURA-PLAY-TR150", 1), C.DEFAULT_SET):
            for placed in (H.RATTATA, H.WATER):
                for damage, phase in ((0, Phase.MAIN), (110, Phase.PROMOTE_ACTIVE)):  # 110 + 10 で HP 120 に届き、きぜつする
                    with self.subTest(key=key[0], placed=placed, damage=damage):
                        state = board(placed, {"card": H.CHANSEY, "energy": [DK], "damage": damage}, key=key)
                        done = apply_command(state, EndTurn(0))
                        if damage:
                            self.assertEqual(sum(e["kind"] == "knock_out" for e in done.log), 1)
                        else:
                            self.assertEqual((done.phase, done.current_player, done.players[0].active.damage), (phase, 1, 10))
                        self.assertNotEqual(done.phase, Phase.HALTED)
                        self.assertEqual(done.face_down_cards, state.face_down_cards)  # うらのまま
                        self.assertEqual((check_invariants(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_same_for_any_hidden_card(self):
        """うらのカードの中身で、ログと段階が変わらない。"""
        results = []
        for placed in (H.RATTATA, H.WATER):
            state = board(placed, {"card": H.CHANSEY, "energy": [DK], "damage": 110})
            done = apply_command(state, EndTurn(0))
            results.append((done.phase, [(e["kind"], e.get("pokemon_id"), e.get("amount")) for e in done.log[len(state.log):]]))
        self.assertEqual(results[0], results[1])


if __name__ == "__main__":
    unittest.main()
