"""v0.552（docs/face-down-replacement-discarded-v0.552.md）: 「ガスばくはつ」で両方の対戦ポケモンがきぜつし、かわりに出したうらのカードが「たねポケモン」でなくトラッシュしたら、
同じプレイヤーがすぐに出し直す（v0.551 までは、状態の確かめのエラーで、うらのカードを出せなかった）。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase, PlayTrainer, ResolveDecision, UseAttack, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.test_play_convention_tr11_v0_258 import audited

PLAN, GRASS = "PMCG5-093", "PMCG1-097"
WEEZING = {"card": "ES3-007", "evolved_from": ["PMCG1-006"], "energy": [GRASS] * 3}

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


def placed_face_down(state, player, card_id):
    """``player`` が「マチスの秘策」で、手札の ``card_id`` をうらにしてベンチに出した状態と、そのカード・場の番号。"""
    card = H.uids(state, player, "hand", card_id)[0]
    state = apply_command(state, PlayTrainer(player, H.uids(state, player, "hand", PLAN)[0]))
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, (card,) if card in d.options else d.options[:1]))
    assert state.face_down_cards == (card,)
    return state, card, next(p for p in state.players[player].in_play() if p.card == card).pokemon_id


class FaceDownReplacementTest(unittest.TestCase):
    def exploded(self, attacker, placed, *, both=True, bench=(H.CHANSEY,)):
        """相手がうらのカードを出して番を終え、``attacker`` が「ガスばくはつ」で（``both`` なら両方の）対戦ポケモンをきぜつさせ、サイドを取り終えたところ。"""
        other = 1 - attacker
        state = board(other, {"active": {"card": H.HITMONCHAN, "damage": 40}, "bench": list(bench), "hand": [PLAN, placed]},
                      {"active": {**WEEZING, "damage": 30 if both else 0}, "bench": [H.CHANSEY]})
        state, card, pid = placed_face_down(state, other, placed)
        state = apply_command(apply_command(state, EndTurn(other)), UseAttack(attacker, 0))
        while state.decision.kind != "promote_active":
            state = answer(self, state, state.decision.options[0])
        self.assertEqual(state.decision.player, other)
        return state, pid

    def test_discarded_then_chosen_again_before_the_other_player(self):
        for attacker in (0, 1):
            with self.subTest(attacker=attacker):
                other = 1 - attacker
                state, pid = self.exploded(attacker, H.WATER)
                state = answer(self, state, pid)
                self.assertEqual(kinds(state)[-4:], ["promote_active", "replacement_poison", "secret_plan_revealed", "secret_plan_discarded"])
                self.assertEqual((state.decision.kind, state.decision.player, state.replacement_poisons), ("promote_active", other, ()))
                self.assertNotIn(pid, state.decision.options)
                state = answer(self, state, state.decision.options[0])
                self.assertEqual((state.decision.kind, state.decision.player), ("promote_active", attacker))
                state = answer(self, state, state.decision.options[0])
                self.assertEqual((state.phase, state.current_player, [len(p.prizes) for p in state.players]), (Phase.MAIN, other, [3, 3]))
                self.assertIsNone(state.players[other].active.conditions.poison)  # 片方だけがきぜつしたときと同じ

    def test_no_other_pokemon_loses(self):
        state, pid = self.exploded(0, H.WATER, bench=())
        state = answer(self, state, pid)
        self.assertEqual((state.phase, state.log[-1]["winner"]), (Phase.GAME_OVER, 0))

    def test_basic_stays_and_is_poisoned(self):
        state, pid = self.exploded(0, H.RATTATA)
        state = answer(self, state, pid)
        self.assertEqual((state.players[1].active.pokemon_id, state.players[1].active.conditions.poison is not None), (pid, True))
        self.assertEqual((state.decision.kind, state.decision.player), ("promote_active", 0))

    def test_single_knock_out(self):
        """片方だけのきぜつ。v0.559 から、番の終わり・ポケモンチェックの前に出し直す（v0.558 までは、あと）。"""
        state, pid = self.exploded(0, H.WATER, both=False)
        state = answer(self, state, pid)
        self.assertEqual((state.decision.kind, state.decision.player, kinds(state)[-2:]), ("promote_active", 1, ["secret_plan_revealed", "secret_plan_discarded"]))
        state = answer(self, state, state.decision.options[0])
        self.assertEqual((state.phase, state.current_player, state.players[1].active.conditions.poison), (Phase.MAIN, 1, None))


if __name__ == "__main__":
    unittest.main()
