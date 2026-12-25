"""v0.463（docs/pollen-shield-crash-v0.463.md）: ベイリーフ（PF1-002）の「しんぴのこな」がはたらく番に、特殊状態にする効果を受けても内部エラーにならず、特殊状態にならない。

v0.462 までは、防いだ記録を書くときに AttributeError になった。新しい裁定はない。"""
from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.helpers import apply_kernel
from tests.test_entry_powers_energy_lifecycle_v0_85 import stage1
from tests.test_neo_trainer_components_v0_80 import audited, mon, new_events
from tests.test_shining_gentle_v0_83 import attack, board

HD = CoinSide.HEADS
G, W, P = H.GRASS, H.WATER, H.PSYCHIC
LICKITUNG, HAUNTER, TENTACRUEL = "PMCG2-041", "PMCG3-030", "PMCG3-017"
# 条件・相手のポケモン・ワザの位置・コイン・ダメージ
CASES = (
    ("paralysis", mon(LICKITUNG, (W,) * 3, damage=0), 0, (HD,), 10),  # まきつくベロ
    ("confusion", mon(LICKITUNG, (W,) * 3, damage=0), 1, (HD,), 0),  # ちょうおんぱ
    ("sleep", mon(HAUNTER, (P, P), evolved_from="PMCG3-029"), 0, (), 10),  # あくむ
    ("poison", mon(TENTACRUEL, (W, W), evolved_from="PMCG3-011"), 1, (), 10),  # クラゲばり
)


def shielded(opponent, **extra):
    """プレイヤー 0 のベイリーフが「しんぴのこな」を使い、相手の番になった盤面（相手のポケモンは残る）。"""
    state = board(stage1(H.BAYLEEF_PF1, (G, G, W), base=H.CHIKORITA_NEO1, **extra), opponent=opponent)
    done = attack(state, 1, (HD,)) if opponent["card"] == HAUNTER else attack(state, 1)
    if done.decision is not None or done.current_player != 1:
        raise AssertionError("相手の番にならない")
    return done


class PollenShieldTest(unittest.TestCase):
    def test_every_condition_is_prevented_and_logged(self):
        for condition, opponent, index, coins, damage in CASES:
            with self.subTest(condition=condition):
                state = shielded(opponent)
                bayleef = state.players[0].active
                hit = attack(state, index, coins)
                active = hit.players[0].active
                self.assertEqual(active.damage, damage)  # 特殊状態のほかは受ける
                self.assertIsNone(getattr(active.conditions, condition if condition == "poison" else "exclusive", None))
                self.assertEqual(new_events(state, hit, "special_condition"), [])
                self.assertEqual([(e["player"], e["pokemon_id"], e["condition"], e.get("persistent_effect"), e.get("source_card"), "power" in e)
                                  for e in new_events(state, hit, "special_condition_prevented")],
                                 [(0, bayleef.pokemon_id, condition, "status_immunity_next_turn", bayleef.card, False)])
                audited(self, hit)

    def test_a_condition_can_be_given_after_the_turn(self):
        """「次の相手の番」が終われば、効果は消え、次の相手の番には特殊状態になる。"""
        _, opponent, index, coins, _ = CASES[1]
        state = apply_kernel(apply_kernel(shielded(opponent), EndTurn(1)), EndTurn(0))
        self.assertEqual(state.players[0].active.persistent_effects, ())
        hit = attack(state, index, coins)
        self.assertEqual([e["condition"] for e in new_events(state, hit, "special_condition")], ["confusion"])

    def test_a_condition_already_present_stays(self):
        """すでにある「どく」は回復しない（説明は「ならない」）。新しい「こんらん」だけを防ぐ。"""
        _, opponent, index, coins, _ = CASES[1]
        state = shielded(opponent, poison=10)
        self.assertIsNotNone(state.players[0].active.conditions.poison)
        hit = attack(state, index, coins)
        self.assertIsNotNone(hit.players[0].active.conditions.poison)
        self.assertEqual([e["condition"] for e in new_events(state, hit, "special_condition_prevented")], ["confusion"])


if __name__ == "__main__":
    unittest.main()
