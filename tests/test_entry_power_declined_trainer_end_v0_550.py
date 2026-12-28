"""v0.550（docs/entry-power-declined-trainer-end-v0.550.md）: トレーナーの効果の途中で出したポケモンの、場に出たときの特殊能力を使わなかったとき、姿が変わって HP に届いた
相手のメタモンのきぜつは、そのトレーナーを使い終えたときに判定する（v0.549 までは、状態の確かめのエラーで「使わない」を選べなかった）。"""

from __future__ import annotations

import unittest

from kyuura_engine import Phase, PlayTrainer, ResolveDecision, UnsupportedError, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.test_play_convention_tr11_v0_258 import audited

SURGE, UNOWN, DITTO = "GD3-021", "neo4-053", "PMCG3-042"

KEY = "CS-KYUURA-PLAY-TR159"
SIDE = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 4}


def board(player, mine, theirs, key=KEY):
    """番のプレイヤー ``player`` の場が ``mine``、相手の場が ``theirs`` の盤面。"""
    sides = [{**SIDE, **mine}, {**SIDE, **theirs}]
    state = H.build_test_state(sides if player == 0 else sides[::-1], turn_number=7 + player, current_player=player, seed=1)
    state.conventions = C.identity_of(C.SETS[C.DEFAULT_SET] if key is None else C.SETS[(key, 1)])
    return state


def answer(test, state, *choices):
    """今の決定に答える。前後の状態・観測・記録の確かめと、保存と読み直しもする。"""
    audited(test, state)
    state = SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state
    d = state.decision
    done = apply_command(state, ResolveDecision(d.player, d.id, choices))
    audited(test, done)
    return done


def kinds(state):
    return [e["kind"] for e in state.log]


class EntryPowerDeclinedTest(unittest.TestCase):
    def played(self, player, *, damage=40, key=KEY, bench=(H.CHANSEY,), other_bench=(H.CHANSEY,)):
        """「マチス」でアンノーンV（HP 40）をバトル場に出し、［VANISH］を使うかを聞くところ。相手の対戦ポケモンはダメージ ``damage`` のメタモン。"""
        state = board(player, {"active": H.CHANSEY, "bench": list(bench), "hand": [SURGE, UNOWN]}, {"active": {"card": DITTO, "damage": damage}, "bench": list(other_bench)}, key)
        state = apply_command(state, PlayTrainer(player, H.uids(state, player, "hand", SURGE)[0]))
        state = answer(self, state, *state.decision.options)
        self.assertEqual((state.decision.kind, state.decision.player), ("entry_power", player))
        return state

    def test_declined_then_the_copied_form_is_knocked_out_after_the_trainer(self):
        for player in (0, 1):
            with self.subTest(player=player):
                state = answer(self, self.played(player))
                order = [k for k in kinds(state) if k in ("entry_power_declined", "discard_trainer", "convention_applied", "knock_out")]
                self.assertEqual(order, ["entry_power_declined", "discard_trainer", "convention_applied", "knock_out"])
                self.assertEqual((state.log[-1]["timing"], state.log[-2]["element"], state.trainer_in_use), ("trainer", "trainer_end", None))
                self.assertEqual((state.decision.kind, state.decision.player), ("take_prize", player))
                state = answer(self, state, 0)
                self.assertEqual((state.decision.kind, state.decision.player), ("promote_active", 1 - player))
                state = answer(self, state, state.decision.options[0])
                self.assertEqual((state.decision, state.phase, state.current_player), (None, Phase.MAIN, player))

    def test_no_bench_ends_the_game(self):
        state = answer(self, answer(self, self.played(0, other_bench=())), 0)
        self.assertEqual((state.phase, state.trainer_in_use), (Phase.GAME_OVER, None))

    def test_without_a_knock_out_nothing_changes(self):
        state = answer(self, self.played(0, damage=30))
        self.assertEqual((state.decision, state.phase, kinds(state)[-2:]), (None, Phase.MAIN, ["entry_power_declined", "discard_trainer"]))

    def test_used_power_is_judged_at_its_end(self):
        """使ったときは今までどおり、特殊能力の処理の終わりに判定する。"""
        state = self.played(0, bench=("PRN-035",))
        state = answer(self, H.with_coin_results(state, H.CoinSide.TAILS), *state.decision.options)
        knocked = next(e for e in state.log if e["kind"] == "knock_out")
        self.assertEqual((knocked["timing"], state.decision.kind), ("power", "take_prize"))

    def test_strict_set_still_stops(self):
        """きぜつの時点を決める続行規約のない集合では、今までどおり使う前に止まる。"""
        state = board(0, {"active": H.CHANSEY, "bench": [H.CHANSEY], "hand": [SURGE, UNOWN]}, {"active": {"card": DITTO, "damage": 40}, "bench": [H.CHANSEY]}, None)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", SURGE)[0]))
        self.assertEqual(caught.exception.code, "UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING")


if __name__ == "__main__":
    unittest.main()
