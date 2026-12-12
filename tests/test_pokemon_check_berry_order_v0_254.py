"""v0.254: ポケモンチェックの 1 の「指示されたこと」で、悪エネルギーのダメージにより、きのみがはたらく条件を満たすかだけが変わる場面（docs/pokemon-check-berry-order-v0.254.md）。

プレイ用エンジンの実装解釈として、普段の処理と同じく悪エネルギーの効果を先に処理し、その時点の場で、きのみがはたらく条件を判断する（カードの公式裁定ではない）。
v0.253 までは BY1（``UNRESOLVED_POKEMON_CHECK_BERRY_ORDER``）で止めていた。次の場面は BY1 のまま（対照）:

- 悪エネルギーで HP 以上になってから、きのみで HP より小さくなる（1 の途中のきぜつの判定の時点の問い）
- きのみの回復が悪エネルギーの効果（対象・量・止める理由）を変える
- くろこげマーカーのダメージがある

カードはどれも前の版で登録したもの。ガイドブックは読んでいない。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase
from kyuura_engine import effects as E
from kyuura_engine.state import MARKER_CHAR
from tests import helpers as H
from tests.helpers import apply_kernel, build_test_state
from tests.test_neo_trainer_components_v0_80 import audited, mon

TURN = 7
W, FT = H.WATER, H.FIGHTING
DK = H.DARKNESS_ENERGY_NEO1
BERRY = "neo1-073"  # きのみ（ダメージカウンターが 2 個以上なら 2 個とりのぞく）
MIRACLE_BERRY = "neo1-081"
BY1 = "UNRESOLVED_POKEMON_CHECK_BERRY_ORDER"
WATCHED = ("darkness_energy_damage", "char_damage", "tool_heal", "discard_attached_trainer", "special_conditions_removed", "poison_damage", "knock_out")


def berry(card=BERRY):
    return (card, None)


def dark_raticate(**extra):
    return {"card": H.DARK_RATICATE, "evolved_from": H.RATTATA, "evolved_turn": TURN - 1, "played_turn": TURN - 3, **extra}  # 持ち主（プレイヤー 1）の番


def check_board(mine, theirs=None, *, their_bench=(H.RATTATA,)):
    """番のプレイヤー 0 が番を終えるとポケモンチェックになる盤面。"""
    return build_test_state([
        {"active": mine, "bench": [H.RATTATA], "deck": [W] * 10, "prizes": 6},
        {"active": theirs or mon(H.HITMONCHAN, (FT,)), "bench": list(their_bench), "deck": [W] * 10, "prizes": 6},
    ], turn_number=TURN)


def end(state):
    return apply_kernel(state, EndTurn(0))


def kinds(state, after):
    return [e["kind"] for e in after.log[len(state.log):] if e["kind"] in WATCHED]


def field(state):
    return {p.pokemon_id: (p.damage, p.conditions.names(), len(E.attached_tools(state, p))) for player in state.players for p in player.in_play()}


class ReachTest(unittest.TestCase):
    """悪エネルギーのダメージで、きのみの条件（ダメージカウンター 2 個以上）に達する。"""

    def test_active_berry_works_after_darkness(self):
        state = check_board(mon(H.HITMONCHAN, (FT, DK), damage=10, trainers=[berry()]))
        after = end(state)
        self.assertIs(after.phase, Phase.MAIN)
        self.assertIsNone(after.halt)
        holder = after.players[0].active
        self.assertEqual((holder.damage, E.attached_tools(after, holder)), (0, ()))
        self.assertEqual(kinds(state, after), ["darkness_energy_damage", "tool_heal", "discard_attached_trainer"])
        heal = next(e for e in after.log[len(state.log):] if e["kind"] == "tool_heal")
        self.assertEqual((heal["counters"], heal["total_damage"]), (2, 0))
        audited(self, after)

    def test_saved_board_shape_on_the_opponent_bench(self):
        """保存盤面と同じ形: 番を終えていないプレイヤーの控えのポッポ（ダメージ 10・悪エネルギー・きのみ）と、ダメージのない控えのわるいラッタ（きのみ）。"""
        state = check_board(mon(H.HITMONCHAN, (FT,)), dark_raticate(damage=40),
                            their_bench=(mon(H.PIDGEY, (DK,), damage=10, trainers=[berry()]), dark_raticate(energy=[W], trainers=[berry()])))
        pidgey, raticate = (p.pokemon_id for p in state.players[1].bench)
        after = end(state)
        self.assertIs(after.phase, Phase.MAIN)
        now = field(after)
        self.assertEqual(now[pidgey], (0, (), 0))
        self.assertEqual(now[raticate], (0, (), 1))
        self.assertEqual(now[state.players[1].active.pokemon_id], (40, (), 0))
        self.assertEqual(kinds(state, after), ["darkness_energy_damage", "tool_heal", "discard_attached_trainer"])
        audited(self, after)

    def test_poison_after_the_berry(self):
        """2 の「どく」は、きのみで回復したあとの場で与える: 10 + 10（悪エネルギー）→ きのみで 0 → どく 10。"""
        state = check_board(mon(H.HITMONCHAN, (FT, DK), damage=10, poison=10, trainers=[berry()]))
        after = end(state)
        self.assertIs(after.phase, Phase.MAIN)
        holder = after.players[0].active
        self.assertEqual((holder.damage, holder.conditions.names(), E.attached_tools(after, holder)), (10, ("poison",), ()))
        self.assertEqual(kinds(state, after), ["darkness_energy_damage", "tool_heal", "discard_attached_trainer", "poison_damage"])
        audited(self, after)


class NotReachTest(unittest.TestCase):
    """悪エネルギーのダメージでも、きのみの条件に達しない・すでに達している（v0.253 までも止まらなかった）。"""

    def test_darkness_does_not_reach_the_berry(self):
        state = check_board(mon(H.HITMONCHAN, (FT, DK), trainers=[berry()]))
        after = end(state)
        self.assertIs(after.phase, Phase.MAIN)
        holder = after.players[0].active
        self.assertEqual((holder.damage, len(E.attached_tools(after, holder))), (10, 1))
        self.assertEqual(kinds(state, after), ["darkness_energy_damage"])
        audited(self, after)

    def test_already_reached_is_the_same_in_both_orders(self):
        state = check_board(mon(H.HITMONCHAN, (FT, DK), damage=30, trainers=[berry()]))
        after = end(state)
        self.assertIs(after.phase, Phase.MAIN)
        holder = after.players[0].active
        self.assertEqual((holder.damage, E.attached_tools(after, holder)), (20, ()))
        audited(self, after)


class KeptStopTest(unittest.TestCase):
    """BY1 のまま止める場面（ダメージ・回復の前に止まり、場は変わらない）。"""

    def assert_by1_before_change(self, state):
        after = end(state)
        self.assertEqual((after.phase, after.halt.code), (Phase.HALTED, BY1))
        self.assertEqual(field(after), field(state))
        self.assertEqual(kinds(state, after), [])
        self.assertEqual([e for e in after.log[len(state.log):] if e["kind"] == "coin_flip"], [])
        return after

    def test_hp_reached_mid_check_then_healed(self):
        """悪エネルギーで HP 以上（60 + 10 = 70）になってから、きのみで 50 にもどる（1 の途中のきぜつの判定の時点で結果が変わる）。"""
        state = check_board(mon(H.HITMONCHAN, (FT, DK), damage=60, trainers=[berry()]))
        self.assertEqual(E.max_hp(state, state.players[0].active), 70)
        self.assert_by1_before_change(state)

    def test_cure_changes_the_darkness_target(self):
        """こんらん状態のメタモンのきせきのみ: 回復すると［へんしん］で悪タイプになり、悪エネルギーの 10 を受けない（きのみが悪エネルギーの効果を変える）。"""
        state = check_board(mon(H.DITTO, (DK,), confusion=True, trainers=[berry(MIRACLE_BERRY)]), mon(H.HOUNDOUR_NEO4, (DK,)))
        self.assert_by1_before_change(state)

    def test_char_marker_with_darkness_and_berry(self):
        """くろこげマーカーのダメージがある読み方は当てはめない（コインの前に止める）。"""
        state = check_board(mon(H.HITMONCHAN, (FT,)), mon(H.CHANSEY, (DK,), trainers=[berry()], markers=[MARKER_CHAR]))
        self.assert_by1_before_change(state)


if __name__ == "__main__":
    unittest.main()
