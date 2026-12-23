"""v0.397（docs/audit-transform-knockout-v0.397.md）: ［すごいへんしん］で HP の低いメタモンの姿になり、その場できぜつした局を、監査が誤って指摘していたのを直す（エンジンの処理は正しい）。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, ResolveDecision, UsePokemonPower, apply_command
from tests import helpers as H
from tests.audit_games import position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import s2a_problems

SUPER, HD = "ES2-032", H.CoinSide.HEADS


def use(state, target):
    state = apply_command(H.with_coin_results(state, HD), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
    return apply_command(state, ResolveDecision(0, state.decision.id, (target,)))


class TransformKnockoutTest(unittest.TestCase):
    def test_knocked_out_by_the_lower_hp(self):
        """ラッキー（HP120）の姿でダメージ 50 のメタモンが、次の番に、ベンチの同じメタモン（HP40）を選ぶ。"""
        state = under(H.build_test_state([{"active": {"card": SUPER}, "bench": [SUPER, H.RATTATA]}, {"active": H.CHANSEY, "bench": [H.RATTATA]}], turn_number=7), tr(100))
        state = use(state, state.players[1].active.pokemon_id)
        state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
        state.players[0].active.damage = 50
        done = use(state, state.players[0].bench[0].pokemon_id)
        self.assertEqual(done.log[position(done.log, kind="knock_out")]["timing"], "power")
        self.assertEqual(s2a_problems(done), [])
        self.assertTrue(s2a_problems(rewritten(done, lambda log: log.pop(position(log, kind="knock_out")))))


if __name__ == "__main__":
    unittest.main()
