"""v0.499（docs/dark-drain-decisions-v0.499.md）: わるいクロバット（neo4-012）の「ダークドレイン」の途中に、［ぶんれつ］・［ベンチガード］の決定が入る。
v0.498 までは、与えたダメージの合計を決定のあとに運ばず、内部エラー（``KeyError``）になった。"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, G, KOFFING, GUARD = H.WATER, "PMCG1-097", "ES2-003", "PMCG5-055"
CROBAT = {"card": "neo4-012", "evolved_from": ["ES1-008", "PMCG4-009"], "energy": [G] * 3, "damage": 50}
RHYDON = {"card": GUARD, "evolved_from": "GD1-012"}
HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS


def board(bench, key=C.DEFAULT_SET):
    return under(H.build_test_state([{"active": dict(CROBAT), "bench": [H.CHANSEY], "deck": [W] * 5},
                                     {"active": H.CHANSEY, "bench": list(bench), "deck": [KOFFING, W, W, W]}], turn_number=7), key)


def damages(state):
    return [p.damage for p in state.players[1].in_play()]


class DarkDrainDecisionsTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_split(self):
        """［ぶんれつ］で出す・出さないのどちらでも、与えた合計 20 の 2 個をとりのぞく。"""
        for key in (C.DEFAULT_SET, tr(149)):
            asked = apply_command(H.with_coin_results(board([KOFFING], key), HD, HD), UseAttack(0, 0))
            self.assertEqual((asked.decision.kind, asked.decision.context_value("dealt_totals")), ("split_from_deck", (("dark_drain", 20),)))
            self.clean(asked)
            for choice in ((), asked.decision.options[:1]):
                with self.subTest(key=key[0], choice=choice):
                    done = apply_command(asked, ResolveDecision(1, asked.decision.id, choice))
                    self.assertEqual((done.decision, done.players[0].active.damage, damages(done)[:2]), (None, 30, [10, 10]))
                    self.clean(done)

    def test_bench_guard(self):
        """［ベンチガード］を使う・使わないのどちらでも、残りのポケモンにダメージを続け、合計 30 の 3 個をとりのぞく。"""
        for key in (C.DEFAULT_SET, tr(149)):
            asked = apply_command(H.with_coin_results(board([H.PONYTA, RHYDON, H.CHANSEY], key), HD, HD, TL, HD), UseAttack(0, 0))
            self.assertEqual(asked.decision.kind, "bench_guard")
            self.clean(asked)
            for use in (False, True):
                with self.subTest(key=key[0], use=use):
                    state = asked
                    while state.decision is not None:
                        d = state.decision
                        self.assertEqual(d.kind, "bench_guard")
                        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:1] if use else ()))
                        self.clean(state)
                    self.assertEqual((sum(damages(state)), state.players[0].active.damage, state.turn_number), (30, 20, 8))
                    self.assertEqual(damages(state), [10, 0, 20, 0] if use else [10, 10, 0, 10])

    def test_no_decision_keeps_the_same_result(self):
        done = apply_command(H.with_coin_results(board([H.PONYTA]), HD, TL), UseAttack(0, 0))
        self.assertEqual((done.players[0].active.damage, damages(done)), (40, [10, 0]))


if __name__ == "__main__":
    unittest.main()
