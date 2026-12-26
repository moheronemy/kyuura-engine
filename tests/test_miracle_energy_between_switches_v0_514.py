"""v0.514（docs/miracle-energy-between-switches-v0.514.md）: 「ポケモンぎゃくしめい」「ワープポイント」の 1 つめの入れ替えで［きせきのかぜ］が止んだら、2 つめを選ぶ前にミラクルエネルギーを
トラッシュする（風が止んだ操作の終わり。v0.355 の読み方）。"""

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.log_audit import observation_problems, serialization_problems

DRAGONITE, FERALIGATR, MIRACLE, REVERSE, WARP = "neo4-094", "PF1-009", "neo4-113", "neo1-075", "GD6-024"
CHANSEY, FIRE, WATER = "PMCG1-068", "PMCG1-098", "PMCG1-099"


def board(card, wind_owner):
    windy = {"active": {"card": DRAGONITE, "evolved_from": ["PMCG1-065", "neo4-093"], "energy": [FIRE]},
             "bench": [{"card": FERALIGATR, "evolved_from": ["PF1-007", "PF1-008"], "energy": [MIRACLE]}, {"card": CHANSEY}]}
    other = {"active": {"card": CHANSEY}, "bench": [{"card": CHANSEY}, {"card": CHANSEY}]}
    players = [{**(windy if p == wind_owner else other), "deck": [WATER] * 9, "prizes": [WATER] * 3} for p in (0, 1)]
    players[0]["hand"] = [card]
    state = H.build_test_state(players, turn_number=7, seed=1)
    state.conventions = C.registered_identity(("CS-KYUURA-PLAY-TR149", 1))
    return state


def answer(state, choices):
    return H.apply_kernel(state, ResolveDecision(state.decision.player, state.decision.id, tuple(choices)))


class MiracleBetweenSwitchesTest(unittest.TestCase):
    def test_discarded_before_the_second_choice(self):
        """1 つめの入れ替えは、ぎゃくしめいなら使ったプレイヤーの側、ワープポイントなら相手の側。"""
        for card, wind_owner in ((REVERSE, 0), (WARP, 1)):
            for chosen in (0, 1):
                with self.subTest(card=card, chosen=chosen):
                    state = board(card, wind_owner)
                    asked = H.apply_kernel(state, PlayTrainer(0, state.players[0].hand[0]))
                    miracle = next(u for p in asked.players[wind_owner].in_play() for u in p.energy if asked.cards[u].card_id == MIRACLE)
                    second = answer(asked, asked.decision.options[chosen:chosen + 1])
                    self.assertEqual(second.decision.kind, "select_pokemon")
                    self.assertIn(miracle, second.players[wind_owner].discard)
                    self.assertEqual([e["reason"] for e in second.log if e["kind"] == "miracle_energy_discarded"], ["not_shining_or_light"])
                    self.assertEqual((check_invariants(second), observation_problems(second), serialization_problems(second)), ([], [], []))
                    done = answer(SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(second))).state, second.decision.options[:1])
                    self.assertIsNone(done.decision)
                    self.assertEqual(check_invariants(done), [])

    def test_stays_while_the_wind_blows(self):
        """風の持ち主でない側だけが入れ替わる 1 つめでは、まだトラッシュしない。"""
        state = board(REVERSE, 1)
        asked = H.apply_kernel(state, PlayTrainer(0, state.players[0].hand[0]))
        second = answer(asked, asked.decision.options[:1])
        self.assertFalse(any(e["kind"] == "miracle_energy_discarded" for e in second.log))
        done = answer(second, second.decision.options[:1])
        self.assertTrue(any(e["kind"] == "miracle_energy_discarded" for e in done.log))


if __name__ == "__main__":
    unittest.main()
