"""v0.502（docs/knockout-between-switches-v0.502.md）: 「ポケモンぎゃくしめい」「ワープポイント」の 1 つめの入れ替えで、［まきびし］のダメージでポケモンの残りHPがなくなる。
v0.501 までは、2 つめの入れ替えを選ぶあいだ、そのポケモンが場にいるのを不具合とみなして内部エラーになった。"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, REVERSE, WARPS, FORRETRESS = H.WATER, "neo1-075", ("PMCG6-080", "GD6-024"), {"card": "neo2-044", "evolved_from": "neo4-005"}


def board(card, key=C.DEFAULT_SET, damage=110):
    """使うのはプレイヤー 0。相手の場のフォレトスの［まきびし］が、プレイヤー 0 の出したポケモンに 10 ダメージ。"""
    return under(H.build_test_state([{"active": H.CHANSEY, "bench": [{"card": H.CHANSEY, "damage": damage}, H.PONYTA], "hand": [card], "deck": [W] * 5},
                                     {"active": H.CHANSEY, "bench": [dict(FORRETRESS)], "deck": [W] * 5}], turn_number=7), key)


def step(state, pick=0):
    d = state.decision
    return apply_command(state, ResolveDecision(d.player, d.id, d.options[pick:pick + max(1, d.min_choices)]))


class KnockoutBetweenSwitchesTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_reverse_switch(self):
        """きぜつの処理は、2 つめの入れ替えが終わってから。相手がサイドを 1 枚取り、次のポケモンを出して、番が続く。"""
        for key in (C.DEFAULT_SET, tr(149)):
            with self.subTest(key=key[0]):
                state = board(REVERSE, key)
                victim = state.players[0].bench[0].pokemon_id
                second = step(apply_command(state, PlayTrainer(0, state.players[0].hand[0])))
                self.assertEqual((second.players[0].active.pokemon_id, second.players[0].active.damage), (victim, 120))
                self.assertEqual((second.decision.kind, second.decision.player, second.decision.context_value("stage")), ("select_pokemon", 0, 1))
                self.clean(second)
                prize = step(second)
                self.assertEqual((prize.decision.kind, prize.decision.player), ("take_prize", 1))
                self.assertIsNone(prize.find_pokemon(victim))
                self.clean(prize)
                promote = step(prize)
                self.assertEqual((promote.decision.kind, promote.decision.player), ("promote_active", 0))
                done = step(promote)
                self.assertEqual((done.decision, done.current_player, done.turn_number, len(done.players[1].prizes)), (None, 0, 7, 5))
                kinds = [e["kind"] for e in done.log if e["kind"] in ("switch", "spikes_damage", "knock_out", "discard_trainer")]
                # 最後の spikes_damage は、かわりにバトル場に出したポケモンが受けたもの（今までどおり）
                self.assertEqual(kinds, ["switch", "spikes_damage", "switch", "discard_trainer", "knock_out", "spikes_damage"])
                self.clean(done)

    def test_warp_point(self):
        """ワープポイントの、どの順番の入れ替えでも同じ。"""
        for card in WARPS:
            with self.subTest(card=card):
                state = apply_command(board(card), PlayTrainer(0, board(card).players[0].hand[0]))
                while state.decision is not None:
                    self.clean(state)
                    state = step(state)
                self.clean(state)
                self.assertEqual(sum(e["kind"] == "knock_out" for e in state.log), 1)

    def test_no_knockout_is_unchanged(self):
        state = board(REVERSE, damage=0)
        done = step(step(apply_command(state, PlayTrainer(0, state.players[0].hand[0]))))
        self.assertEqual((done.decision, done.players[0].active.damage), (None, 10))

    def test_the_state_check_still_finds_other_damage(self):
        """［まきびし］のダメージでなければ、今までどおり見つける。"""
        state = board(REVERSE)
        second = step(apply_command(state, PlayTrainer(0, state.players[0].hand[0])))
        bad = second.clone()
        bad.players[1].active.damage = 120
        self.assertTrue([p for p in check_invariants(bad) if "HP 以上のダメージで場に残っている" in p])


if __name__ == "__main__":
    unittest.main()
