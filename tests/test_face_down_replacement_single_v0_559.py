"""v0.559（docs/face-down-replacement-single-v0.559.md）: 「ガスばくはつ」で片方の対戦ポケモンだけがきぜつし、かわりに出したうらのカードが「たねポケモン」でなくトラッシュしたら、
番の終わりとポケモンチェックの前に、すぐに出し直す（公式ルール p.311・p.313）。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase, PlayTrainer, ResolveDecision, UseAttack, apply_command
from tests import helpers as H
from tests.log_audit import s2a_problems
from tests.test_face_down_replacement_discarded_v0_552 import PLAN, WEEZING, answer, board, kinds, placed_face_down

SETS = (None, "CS-KYUURA-PLAY-TR161")
POISONED = {"damage": 10, "poison": 10}  # うらのカードを出した番の終わりに 10、ワザで 30、そのあとのポケモンチェックで 10 のり、HP 60 できぜつする


class SingleReplacementTest(unittest.TestCase):
    def replaced(self, attacker, *, placed=H.WATER, theirs=(H.CHANSEY,), mine=(H.CHANSEY,), weezing=None, key=None):
        """``attacker`` の「ガスばくはつ」で相手の対戦ポケモンだけがきぜつし、相手がうらのカードを出したところ。"""
        other = 1 - attacker
        state = board(other, {"active": {"card": H.HITMONCHAN, "damage": 40}, "bench": list(theirs), "hand": [PLAN, placed]},
                      {"active": {**WEEZING, **(weezing or {})}, "bench": list(mine)}, key)
        state, _, pid = placed_face_down(state, other, placed)
        state = apply_command(apply_command(state, EndTurn(other)), UseAttack(attacker, 0))
        while state.decision.kind != "promote_active":
            state = answer(self, state, state.decision.options[0])
        self.assertEqual((state.decision.player, state.players[attacker].active is None), (other, False))
        return answer(self, state, pid), pid

    def finish(self, state):
        """残りの決定に、選べるものの始めで答える。"""
        while state.decision is not None:
            state = answer(self, state, state.decision.options[0])
        return state

    def test_chosen_again_before_the_turn_ends(self):
        for key in SETS:
            for attacker in (0, 1):
                with self.subTest(key=key, attacker=attacker):
                    state, pid = self.replaced(attacker, key=key)
                    self.assertEqual((state.decision.kind, state.decision.player), ("promote_active", 1 - attacker))
                    self.assertNotIn(pid, state.decision.options)
                    self.assertEqual(kinds(state)[-4:], ["promote_active", "replacement_poison", "secret_plan_revealed", "secret_plan_discarded"])
                    state = answer(self, state, state.decision.options[0])
                    after = kinds(state)[kinds(state).index("secret_plan_discarded") + 1:]
                    self.assertEqual(after, ["promote_active", "turn_end", "pokemon_check", "turn_start", "draw"])
                    self.assertEqual((state.phase, state.current_player), (Phase.MAIN, 1 - attacker))
                    self.assertIsNone(state.players[1 - attacker].active.conditions.poison)

    def test_attacker_knocked_out_in_the_check(self):
        """v0.558 までは、両方のバトル場が空き、サイドを取る決定に答えられなかった。"""
        for key in SETS:
            for attacker in (0, 1):
                with self.subTest(key=key, attacker=attacker):
                    state, _ = self.replaced(attacker, weezing=POISONED, key=key)
                    state = answer(self, state, state.decision.options[0])
                    self.assertEqual((state.decision.kind, state.decision.player), ("take_prize", 1 - attacker))
                    self.assertEqual([p.active is None for p in state.players], [p == attacker for p in (0, 1)])
                    state = self.finish(state)
                    self.assertEqual((state.phase, state.current_player, [len(p.prizes) for p in state.players]), (Phase.MAIN, 1 - attacker, [3, 3]))

    def test_no_replacement_loses_before_the_check(self):
        """出し直せなければ、その時点で負け。v0.558 までは、ポケモンチェックでワザを使った側もきぜつし、サドンデスになることがあった。"""
        for mine in ((), (H.CHANSEY,)):
            with self.subTest(mine=mine):
                state, _ = self.replaced(0, theirs=(), mine=mine, weezing=POISONED)
                self.assertEqual((state.phase, state.log[-1]["kind"], state.log[-1]["winner"]), (Phase.GAME_OVER, "game_end", 0))
                self.assertNotIn("turn_end", kinds(state)[kinds(state).index("secret_plan_discarded"):])

    def test_attacker_without_bench_loses_in_the_check(self):
        state, _ = self.replaced(0, mine=(), weezing=POISONED)
        state = self.finish(state)
        self.assertEqual((state.phase, state.log[-1]["winner"], state.players[1].active is not None), (Phase.GAME_OVER, 1, True))

    def test_second_face_down_card_stays_face_down(self):
        """もう 1 枚のうらのカードも出し直せる。「どく」の効果は受け終わっているので、うらのまま。"""
        state = board(1, {"active": {"card": H.HITMONCHAN, "damage": 40}, "bench": [], "hand": [PLAN, PLAN, H.WATER, H.FIRE]}, {"active": WEEZING, "bench": [H.CHANSEY]}, None)
        state, _, first = placed_face_down(state, 1, H.WATER)
        card = H.uids(state, 1, "hand", H.FIRE)[0]
        state = apply_command(state, PlayTrainer(1, H.uids(state, 1, "hand", PLAN)[0]))
        state = apply_command(state, ResolveDecision(1, state.decision.id, (card,)))
        second = next(p for p in state.players[1].bench if p.card == card).pokemon_id
        state = apply_command(apply_command(state, EndTurn(1)), UseAttack(0, 0))
        while state.decision.kind != "promote_active":
            state = answer(self, state, state.decision.options[0])
        state = answer(self, answer(self, state, first), second)
        self.assertEqual((state.phase, state.players[1].active.pokemon_id, state.face_down_cards), (Phase.MAIN, second, (card,)))

    def test_basic_stays_and_is_poisoned(self):
        state, pid = self.replaced(0, placed=H.RATTATA)
        active = state.players[1].active
        self.assertEqual((state.phase, active.pokemon_id, active.conditions.poison is not None, active.damage), (Phase.MAIN, pid, True, 10))

    def test_audit_finds_a_late_replacement(self):
        """監査: 番の終わりのあとに代わりを出した記録（v0.558 までの順番）を見つける。"""
        state, _ = self.replaced(0)
        state = answer(self, state, state.decision.options[0])
        at = max(i for i, e in enumerate(state.log) if e["kind"] == "promote_active")
        self.assertEqual(kinds(state)[at + 1:at + 3], ["turn_end", "pokemon_check"])
        state.log = type(state.log)([*state.log[:at], *state.log[at + 1:at + 3], state.log[at], *state.log[at + 3:]])
        self.assertTrue(any("代わりを、turn_end の前に出していない" in x for x in s2a_problems(state)))


if __name__ == "__main__":
    unittest.main()
