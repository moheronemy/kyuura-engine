"""v0.411（docs/time-travel-decision-v0.411.md）: セレビィ（neo3-036）の［ときわたり］がワザの途中で「おもて」になり、山札にもどったあとの、ワザの残りの要素（TW1 の続行規約のある集合だけ）。"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine.cards import load_card_pool
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

CELEBI, W, G, HD, TL = "neo3-036", H.WATER, H.GRASS, H.CoinSide.HEADS, H.CoinSide.TAILS
# 残りの要素が決定を待つワザ（直す前は STATE_INTEGRITY）と、相手の対戦ポケモンを直接さがすワザ（直す前は内部エラー）
WAITS = {"ES2-001": 0, H.FORRETRESS_NEO2: 0}  # モルフォンの「たつまきおこし」・フォレトスの「こうそくスピン」（ワザの位置）
CRASHED = {"PMCG6-018": 0, "PMCG6-002": 0, "PMCG2-015": 0}  # しんけいどく・とつぜんどく・りんぷん


def board(card, index, side=HD, key=tr(107)):
    """残りHP 10 のセレビィに、``card`` のワザ（プレイヤー 0）を使う番。"""
    cards = load_card_pool().definitions
    definition = cards[card]
    spec = {"card": card, "energy": [{"grass": G, "psychic": H.PSYCHIC, "metal": H.METAL_ENERGY_NEO1}.get(t.value, W) for t in definition.attacks[index].cost]}
    below, name = [], definition.evolves_from
    while name:
        lower = next(c for c, d in cards.items() if d.name_ja == name)
        below.insert(0, lower)
        name = cards[lower].evolves_from
    if below:
        spec["evolved_from"] = below if len(below) > 1 else below[0]
    state = H.build_test_state([{"active": spec, "bench": [H.RATTATA, H.CHANSEY]}, {"active": {"card": CELEBI, "energy": [W], "damage": 40}, "bench": [H.RATTATA, H.CHANSEY]}], turn_number=7)
    return under(H.with_coin_results(state, side, HD, HD, HD), key)


class TimeTravelDecisionTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((s2a_problems(state), observation_problems(state), check_invariants(state)), ([], [], []))

    def finish(self, state):
        while state.decision is not None and state.turn_number == 7:
            self.audited(state)
            d = state.decision
            state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
        return state

    def test_the_rest_of_the_attack_waits_for_a_decision(self):
        """相手が山札にもどったので相手の入れ替えはせず、自分の入れ替えの決定を待つ。そのあと、相手がかわりを出す。"""
        for card, index in WAITS.items():
            with self.subTest(card=card):
                state = apply_command(board(card, index), UseAttack(0, index))
                self.assertEqual([e["result"] for e in state.log if e["kind"] == "time_travel"], ["heads"])
                self.assertEqual((state.players[1].active, state.decision.kind, state.decision.player, state.decision.resume), (None, "select_pokemon", 0, "attack"))
                done = self.finish(state)
                self.assertIsNotNone(done.players[1].active)
                self.assertNotEqual(done.cards[done.players[0].active.card].card_id, card)
                self.assertEqual(len(done.players[0].prizes), len(state.players[0].prizes))
                self.audited(done)

    def test_effects_without_a_target_do_not_crash(self):
        for card, index in CRASHED.items():
            with self.subTest(card=card):
                done = self.finish(apply_command(board(card, index), UseAttack(0, index)))
                self.assertEqual([e["result"] for e in done.log if e["kind"] == "time_travel"], ["heads"])
                self.assertFalse([e for e in done.log if e["kind"] == "special_condition"])
                self.audited(done)

    def test_an_empty_active_spot_is_still_detected(self):
        state = apply_command(board("ES2-001", 0), UseAttack(0, 0))
        bad = state.clone()
        context = tuple((k, tuple(x for x in v if x[0] != "secret_lost") if k == "frame" else v) for k, v in state.decision.context)
        bad.decision = type(state.decision)(**{**state.decision.__dict__, "context": context})
        self.assertTrue([p for p in check_invariants(bad) if "バトル場にポケモンがいないまま" in p])


if __name__ == "__main__":
    unittest.main()
