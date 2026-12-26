"""v0.513（docs/decision-after-discard-v0.513.md）: 自分のエネルギーカードをトラッシュしたあとのダメージで、お上品攻撃・［シェルアーマー］の決定を出せる（「かえんぐるま」「しゃくねつのほのお」）。"""

import unittest

from kyuura_engine import ResolveDecision, UseAttack, check_invariants
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.log_audit import observation_problems, serialization_problems

TYPHLOSION, SHINING_CHARIZARD, POLITE, CLOYSTER = "PF1-006", "neo4-025", "PMCG5-074", "GD2-007"
CHANSEY, FIRE, LIGHTNING, WATER = "PMCG1-068", "PMCG1-098", "PMCG1-100", "PMCG1-099"
HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS


def board(attacker, energy, receiver=CHANSEY, polite=True):
    side = {"deck": [WATER] * 9, "prizes": [WATER] * 3, "bench": [{"card": CHANSEY}, {"card": CHANSEY}]}
    active = {"card": attacker, "energy": energy, **({"trainers": [(POLITE, 8)]} if polite else {})}
    if attacker == TYPHLOSION:
        active["evolved_from"] = ["PRN-007", "neo1-020"]
    return H.build_test_state([{**side, "active": active}, {**side, "active": {"card": receiver, **({"evolved_from": ["GD2-006"]} if receiver == CLOYSTER else {})}}],
                              turn_number=7, seed=1)


def answer(state, choices):
    d = state.decision
    return H.apply_kernel(state, ResolveDecision(d.player, d.id, tuple(choices)))


def round_trip(state):
    """保存して読み直した状態（決定を待っているあいだ）。"""
    return SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state


class DecisionAfterDiscardTest(unittest.TestCase):
    def ok(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), serialization_problems(state)), ([], [], []))

    def until(self, state, kind):
        while state.decision.kind != kind:
            state = answer(state, state.decision.options[:state.decision.min_choices])
        self.ok(state)
        return round_trip(state)

    def test_flame_wheel_reduced(self):
        """100 を好きなだけ小さくしても、控えへの 20 ずつは変わらない。"""
        for amount in (0, 30, 80):
            with self.subTest(amount=amount):
                asked = self.until(H.apply_kernel(board(TYPHLOSION, [FIRE] * 4), UseAttack(0, 0)), "damage_reduction")
                self.assertEqual(asked.decision.player, 0)
                done = answer(asked, (amount,))
                self.assertEqual(done.players[1].active.damage, 80 - amount)
                self.assertEqual([p.damage for s in done.players for p in s.bench], [20] * 4)
                self.assertEqual(len(done.players[0].active.energy), 1)
                self.ok(done)

    def test_scorching_fire_keeps_the_coin_after_the_decision(self):
        for side, own in ((HD, 0), (TL, 30)):
            with self.subTest(side=side):
                state = H.with_coin_results(board(SHINING_CHARIZARD, [FIRE] * 3 + [LIGHTNING] * 2), side)
                asked = self.until(H.apply_kernel(state, UseAttack(0, 0)), "damage_reduction")
                self.assertFalse(any(e["kind"] == "coin_flip" for e in asked.log))
                done = answer(asked, (90,))
                self.assertEqual((done.players[1].active.damage, done.players[0].active.damage), (10, own))
                self.ok(done)

    def test_shell_armor_after_the_discard(self):
        for use, damage in (((), 80), (None, 70)):  # None は「使う」
            with self.subTest(use=use):
                asked = self.until(H.apply_kernel(board(TYPHLOSION, [FIRE] * 4, CLOYSTER, polite=False), UseAttack(0, 0)), "damage_option")
                self.assertEqual(asked.decision.player, 1)
                done = answer(asked, asked.decision.options if use is None else use)
                hit = next(e for e in reversed(done.log) if e["kind"] == "damage" and "target" not in e)
                self.assertEqual((hit["amount"], hit["damage_option"][0][3]), (damage, int(use is None)))
                self.assertEqual([e["amount"] for e in done.log if e["kind"] == "damage" and "target" in e], [20] * 4)
                self.ok(done)


if __name__ == "__main__":
    unittest.main()
