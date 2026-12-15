"""v0.239（docs/destiny-bond-one-side-win-v0.239.md）: ［みちづれ］（ゴース PMCG1-044 のワザ 1）で双方がきぜつするとき、双方のきぜつとサイドを反映して勝ちの条件を
満たすのが片方のプレイヤーだけなら、HC2（UNRESOLVED_DESTINY_BOND_KNOCKOUT）で止めずに、双方のきぜつを同時のきぜつとして処理する（読み S。プレイ用エンジンの
実装解釈で、当時の公式裁定ではない。docs/destiny-bond-hc2-v0.238.md）。

- 処理は双方にサイドが残る場合と同じ: 両方のプレイヤーがサイドを取るなら、先に取るプレイヤーを番のプレイヤーが選び（USER-PRIZE-ORDER-ALWAYS-CHOSEN）、
  負ける側もサイドを取ってから、勝ち負けの表（p.311）で決める
- 双方が勝ちの条件を満たす場合（双方が最後のサイドを取る・双方の場にポケモンがいなくなる・片方はサイド、もう片方はベンチ）は、今までどおり宣言の前に HC2 で
  止め、状態・ログ・乱数を変えない
- ［みちづれ］の発動の条件と期間、どちらも勝ちの条件を満たさない場合は変えない

v0.245（docs/both-win-v0.245.md）: 双方が勝ちの条件を満たす場合も HC2 で止めず、同じ読み S で処理して勝ち負けの表（p.311）で決める（tests/test_both_win_v0_245.py）。
``test_both_sides_meet_a_condition_still_stop`` は、その結果を確かめる ``test_both_sides_meet_a_condition`` にした。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, apply_command
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests.helpers import BASE_GASTLY, FIGHTING, FIRE, HITMONCHAN, MAGMAR, PSYCHIC, RATTATA, H, T, apply_kernel, build_test_state, with_coin_results
from tests.test_held_cards_v0_31_mechanisms import snapshot
from tests.test_held_cards_v0_31_stops import StopTestCase

CODE = "UNRESOLVED_DESTINY_BOND_KNOCKOUT"
GASTLY_SIDE, ATTACKER = 0, 1
R = (RATTATA,)


def bonded(gastly_prizes, attacker_prizes, gastly_bench=R, attacker_bench=R, *, attacker=None, action="bond"):
    """番 7: プレイヤー 0 のゴースが［みちづれ］（action が "end_turn" なら番を終えるだけ）。番 8: プレイヤー 1 の番（"expired" なら番 10）。"""
    me = {"active": {"card": BASE_GASTLY, "energy": [PSYCHIC, PSYCHIC]}, "bench": list(gastly_bench), "prizes": gastly_prizes, "deck": [RATTATA] * 6}
    them = {"active": attacker or {"card": MAGMAR, "energy": [FIRE, FIRE]}, "bench": list(attacker_bench), "prizes": attacker_prizes, "deck": [RATTATA] * 6}
    state = build_test_state([me, them], turn_number=7)
    if action == "end_turn":
        state = apply_command(state, EndTurn(0))
    else:
        state = apply_command(state, UseAttack(0, 1))
        while state.decision is not None and state.decision.player == 0:
            state = apply_command(state, ResolveDecision(0, state.decision.id, (state.decision.options[0],)))
        if action == "expired":
            state = apply_command(apply_command(state, EndTurn(1)), EndTurn(0))
    assert state.current_player == ATTACKER and state.decision is None
    return state


def run(state, command, *, first=None, mode="derived"):
    """宣言（``mode`` が None なら直接のコマンド）のあと、サイドの順番（``first`` を選ぶ。None なら先頭）・サイド・バトル場に出す決定に答え、答えた決定の (種類, プレイヤー) と最後の状態を返す。"""
    def apply(st, cmd):
        return apply_command(st, cmd) if mode is None else apply_kernel(st, cmd, preflight=mode)

    new = apply(state, command)
    answered = []
    while new.decision is not None and new.result is None and new.decision.kind in ("prize_first", "take_prize", "promote_active"):
        d = new.decision
        choice = (first,) if d.kind == "prize_first" and first is not None else tuple(d.options[:max(1, d.min_choices)])
        answered.append((d.kind, d.player))
        new = apply(new, ResolveDecision(d.player, d.id, choice))
    return answered, new


def kinds(before, after, kind):
    return [dict(e) for e in after.log[len(before.log):] if e["kind"] == kind]


class OneSideWinTest(StopTestCase):
    def assert_one_side_win(self, state, winner, conditions):
        for first in (ATTACKER, GASTLY_SIDE):
            for mode in PREFLIGHT_MODES:
                with self.subTest(first=first, mode=mode):
                    answered, new = run(with_coin_results(state, H, H), UseAttack(1, 0), first=first, mode=mode)
                    self.assertEqual(answered[0], ("prize_first", ATTACKER))  # 番のプレイヤーが先に取るプレイヤーを選ぶ
                    self.assertEqual(sorted(answered[1:]), [("take_prize", GASTLY_SIDE), ("take_prize", ATTACKER)])  # 負ける側も取る
                    takers = [p for k, p in answered[1:]]
                    self.assertEqual(takers[0], first)
                    self.assertEqual([len(new.players[p].prizes) for p in (0, 1)], [len(state.players[p].prizes) - 1 for p in (0, 1)])
                    self.assertEqual(len(kinds(state, new, "destiny_bond")), 1)
                    self.assertEqual(sorted(e["player"] for e in kinds(state, new, "knock_out")), [GASTLY_SIDE, ATTACKER])
                    self.assertIsNotNone(new.result)
                    self.assertEqual((new.result.outcome, new.result.winner), ("win", winner))
                    self.assertEqual(sorted(c[1] for c in new.result.conditions if c[0] == winner), sorted(conditions))
                    self.assertTrue(all(c[0] == winner for c in new.result.conditions))
                    self.assertIsNone(new.decision)

    def test_old_game_shape_gastly_side_takes_last_prize(self):
        """旧局（0.238.0 の監査の G118 対 E31 第3局 番80）の形: 攻撃側の残りサイド 3、ゴース側 1、双方にベンチ。ゴース側がサイドで勝つ。"""
        self.assert_one_side_win(bonded(1, 3), GASTLY_SIDE, ["ALL_PRIZES_TAKEN"])

    def test_attacker_takes_last_prize(self):
        self.assert_one_side_win(bonded(3, 1), ATTACKER, ["ALL_PRIZES_TAKEN"])

    def test_gastly_side_without_bench(self):
        self.assert_one_side_win(bonded(3, 3, gastly_bench=()), ATTACKER, ["OPPONENT_CANNOT_FIELD_ACTIVE"])

    def test_attacker_without_bench(self):
        self.assert_one_side_win(bonded(3, 3, attacker_bench=()), GASTLY_SIDE, ["OPPONENT_CANNOT_FIELD_ACTIVE"])

    def test_one_side_meets_both_conditions(self):
        """片方だけが 2 つの条件（最後のサイド・相手の場にポケモンがいない）を満たす。もう片方は満たさないので止めない。"""
        self.assert_one_side_win(bonded(1, 3, attacker_bench=()), GASTLY_SIDE, ["ALL_PRIZES_TAKEN", "OPPONENT_CANNOT_FIELD_ACTIVE"])

    def test_both_sides_meet_a_condition(self):
        """双方が勝ちの条件を満たす場合: v0.244 までは条件が同じでも違っても HC2 で止めた（宣言の前）。v0.245 から止めず、勝ち負けの表どおり、条件の数が同じならサドン・デス、
        ゴース側だけが 2 つならゴース側の勝ち。"""
        sudden = ("sudden_death", None)
        for name, state, expected in (
            ("both_last_prize", bonded(1, 1), sudden),
            ("both_without_bench", bonded(3, 3, gastly_bench=(), attacker_bench=()), sudden),
            ("attacker_last_prize_attacker_without_bench", bonded(3, 1, attacker_bench=()), sudden),
            ("gastly_side_last_prize_gastly_side_without_bench", bonded(1, 3, gastly_bench=()), sudden),
            ("both_last_prize_attacker_without_bench", bonded(1, 1, attacker_bench=()), ("win", GASTLY_SIDE)),
        ):
            with self.subTest(board=name):
                _, new = run(with_coin_results(state, H, H), UseAttack(1, 0))
                self.assertEqual(len(kinds(state, new, "destiny_bond")), 1)
                self.assertEqual((new.result.outcome, new.result.winner), expected)

    def test_both_keep_prizes_and_bench(self):
        """双方にサイドとベンチが残る（今までと同じ）: 双方がきぜつし、サイドを 1 枚ずつ取り、ゴース側からバトル場に出す。"""
        state = bonded(3, 3)
        answered, new = run(state, UseAttack(1, 0), first=ATTACKER)
        self.assertIsNone(new.result)
        self.assertEqual(answered[0], ("prize_first", ATTACKER))
        promotions = [p for k, p in answered if k == "promote_active"]
        self.assertEqual(promotions, [GASTLY_SIDE, ATTACKER])
        self.assertEqual([len(new.players[p].prizes) for p in (0, 1)], [2, 2])

    def test_controls(self):
        """非致死のダメージ・［みちづれ］を使っていない・効果が切れたあと（双方の残りサイド 1）: ［みちづれ］ははたらかず、止めない。"""
        non_lethal = bonded(1, 1, attacker={"card": HITMONCHAN, "energy": [FIGHTING] * 3})
        _, new = run(non_lethal, UseAttack(1, 1))
        self.assertEqual(kinds(non_lethal, new, "destiny_bond"), [])
        self.assertIsNone(new.result)
        for action in ("end_turn", "expired"):
            with self.subTest(action=action):
                state = bonded(1, 1, action=action)
                _, new = run(state, UseAttack(1, 0))
                self.assertEqual(kinds(state, new, "destiny_bond"), [])
                self.assertEqual((new.result.outcome, new.result.winner), ("win", ATTACKER))
                self.assertEqual(len(new.players[GASTLY_SIDE].prizes), 1)

    def test_direct_command_matches_preflight(self):
        state = with_coin_results(bonded(1, 3), H, H)
        before = snapshot(state)
        _, direct = run(state, UseAttack(1, 0), first=ATTACKER, mode=None)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                self.assertEqual(snapshot(run(state, UseAttack(1, 0), first=ATTACKER, mode=mode)[1]), snapshot(direct))
        self.assertEqual(snapshot(state), before)


if __name__ == "__main__":
    unittest.main()
