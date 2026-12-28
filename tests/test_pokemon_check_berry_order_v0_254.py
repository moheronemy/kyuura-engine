"""v0.254: ポケモンチェックの 1 の「指示されたこと」で、悪エネルギーのダメージにより、きのみがはたらく条件を満たすかだけが変わる場面（docs/pokemon-check-berry-order-v0.254.md）。

v0.535（docs/pokemon-check-order-v0.535.md）から、番を終えたプレイヤーに順番を聞く（p.323）。このファイルは、「ダメージが先」と答えたときの結果が v0.254 と同じことと、次の場面を確かめる
（v0.254〜v0.534 は、聞かずに悪エネルギーを先に処理し、次の場面は BY1 で止めていた）:

- 悪エネルギーで HP 以上になってから、きのみで HP より小さくなる（1 の途中のきぜつの判定の時点の問い）
- きのみの回復が悪エネルギーの効果（対象・量・止める理由）を変える
- くろこげマーカーのダメージがある

カードはどれも前の版で登録したもの。ガイドブックは読んでいない。
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import EndTurn, Phase, ResolveDecision, UnsupportedError
from kyuura_engine import effects as E
from kyuura_engine.state import MARKER_CHAR
from tests import helpers as H
from tests.helpers import apply_kernel, build_test_state
from tests.test_neo_trainer_components_v0_80 import audited, mon

ROOT = pathlib.Path(__file__).resolve().parents[1]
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


def end(state, first=0):
    """番を終え、順番を聞かれたら ``first``（0: ダメージが先・1: きのみが先）と答える。"""
    after = apply_kernel(state, EndTurn(0))
    if after.decision is not None and after.decision.kind == "reaction_order":
        after = apply_kernel(after, ResolveDecision(0, after.decision.id, (first,)))
    return after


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


class AskedTest(unittest.TestCase):
    """v0.534 まで BY1 で止めていた場面。v0.535 から、ダメージ・回復・コインの前に順番を聞く。"""

    def asked(self, state, unresolved=None):
        after = apply_kernel(state, EndTurn(0))
        self.assertEqual((after.phase, after.decision.kind, after.decision.player, after.decision.options), (Phase.DECISION, "reaction_order", 0, (0, 1)))
        self.assertEqual(after.decision.context_value("unresolved_choices"), unresolved)
        self.assertEqual(field(after), field(state))
        self.assertEqual(kinds(state, after), [])
        self.assertEqual([e for e in after.log[len(state.log):] if e["kind"] == "coin_flip"], [])

    def test_hp_reached_mid_check_then_healed(self):
        """悪エネルギーで HP 以上（60 + 10 = 70）になってから、きのみで 50 にもどる（1 の途中のきぜつの判定の時点で結果が変わる）。"""
        state = check_board(mon(H.HITMONCHAN, (FT, DK), damage=60, trainers=[berry()]))
        self.assertEqual(E.max_hp(state, state.players[0].active), 70)
        self.asked(state, unresolved=(0,))  # きのみが先なら、60 - 20 + 10 = 50 で、途中で HP に届かない
        with self.assertRaises(UnsupportedError) as caught:
            end(state, 0)
        self.assertEqual(caught.exception.code, BY1)
        done = end(state, 1)
        self.assertEqual((done.phase, done.players[0].active.damage, kinds(state, done)), (Phase.MAIN, 50, ["tool_heal", "discard_attached_trainer", "darkness_energy_damage"]))
        audited(self, done)

    def test_cure_changes_the_darkness_target(self):
        """こんらん状態のメタモンのきせきのみ: 回復すると［へんしん］で悪タイプになり、悪エネルギーの 10 を受けない（きのみが悪エネルギーの効果を変える）。"""
        state = check_board(mon(H.DITTO, (DK,), confusion=True, trainers=[berry(MIRACLE_BERRY)]), mon(H.HOUNDOUR_NEO4, (DK,)))
        self.asked(state)
        for first, damage in ((0, 10), (1, 0)):
            done = end(state, first)
            self.assertEqual((done.phase, done.players[0].active.damage, done.players[0].active.conditions.names()), (Phase.MAIN, damage, ()))
            audited(self, done)

    def test_char_marker_with_darkness_and_berry(self):
        """くろこげマーカーのコインの前に聞く。"""
        state = check_board(mon(H.HITMONCHAN, (FT,)), mon(H.CHANSEY, (DK,), trainers=[berry()], markers=[MARKER_CHAR]))
        self.asked(state)
        for first in (0, 1):
            done = end(state, first)
            tails = next(e for e in done.log[len(state.log):] if e["kind"] == "char_check")["damaged"]
            total = 10 + 20 * tails
            self.assertEqual((done.phase, done.players[1].active.damage), (Phase.MAIN, total - 20 if first == 0 and total >= 20 else total))
            audited(self, done)


class DocumentTest(unittest.TestCase):
    def test_document_and_numbers(self):
        text = (ROOT / "docs" / "pokemon-check-berry-order-v0.254.md").read_text(encoding="utf-8")
        raw = (ROOT / "docs" / "pokemon-check-berry-order-v0.254.json").read_text(encoding="utf-8")
        for phrase in ("_step_one_stop", "pokemon_check_poison", "eb238a6", "6eead39", "bebf135", "vai-by1254-run", "W118 対 D81", BY1, "実装解釈",
                       "カードの公式裁定ではありません", "問題は 0", "IA-POKEMON-CHECK-DARKNESS-BEFORE-BERRY"):
            self.assertIn(phrase, text)
        data = json.loads(raw)
        self.assertEqual(data["engine_version"], "0.254.0")
        self.assertEqual(data["total"], {"games": 1, "reached_same_pokemon_check": 1, "berry_used_there": 1, "continued_to_next_turn": 1, "rerun_halted": 0,
                                         "rerun_ended_by_game_over": 1})
        stop = data["stop"]
        self.assertEqual((stop["code"], stop["turn"], stop["turn_ended_by"]), (BY1, 63, 0))
        self.assertEqual(stop["step_one"], {"darkness_energy": 1, "char_markers": 0, "berries": 2, "berries_triggered_before_darkness": 0})
        self.assertEqual(stop["distinct_results"], 2)
        self.assertEqual(sorted((r["berries_before_darkness"] == [] or r["berries_before_darkness"] == [11], r["result"][0]["damage"], r["result"][0]["berry_left"])
                                for r in stop["readings"]), [(False, 20, True), (False, 20, True), (True, 0, False), (True, 0, False)])
        for r in stop["readings"]:
            self.assertEqual((r["stop"], r["darkness"], r["hp_reached_mid_check"], r["hp_or_more_after_two"]), (None, [{"pokemon_id": 9, "amount": 10}], [], []))
        rerun = data["rerun"]
        check = rerun["same_pokemon_check"]
        self.assertEqual(check["kinds"], ["darkness_energy_damage", "tool_heal", "discard_attached_trainer"])
        self.assertEqual((check["tool_heal"][0]["counters"], check["tool_heal"][0]["total_damage"]), (2, 0))
        self.assertEqual((rerun["common_prefix_attempts"], rerun["continued_to_next_turn"], rerun["berry_order_rejections"], rerun["halted"]), (188, True, 0, 0))
        self.assertEqual((rerun["end"]["termination"], rerun["end"]["winner"], rerun["end"]["rejected"]), ("game_over", 0, 0))
        self.assertEqual(data["distribution"]["check_distribution"], {"exit": 0, "required": 62, "problems": 0})
        for t in (text, raw):
            self.assertNotRegex(t, r"(?<![0-9a-f])91[0-9]{2}(?![0-9a-f])")  # seed の値を公開の文書に書かない
            self.assertNotIn("\r", t)
            self.assertNotIn("は変わらない", t)


if __name__ == "__main__":
    unittest.main()
