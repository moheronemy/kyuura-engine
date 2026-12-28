"""v0.537（docs/promote-dead-end-halt-v0.537.md）: バトル場に出す決定などで、どの答えも最大HPの低下（TK1・MH1）・［ずらかる］の力がもどる（SC2）ために受け付けられないなら、答えのない決定を残さずに、
その前の状態で対戦を止める（エンジンの不具合の直し。どの規約集合でも同じ動作）。"""

from __future__ import annotations

import unittest
from unittest import mock

from kyuura_engine import EndTurn, Phase, PromoteActive, ResolveDecision, TakePrize, UnsupportedError, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import engine
from kyuura_engine import snapshot as S
from kyuura_engine.decisions import PROMOTE_ACTIVE
from kyuura_engine.effects import scram_restored
from kyuura_engine.legal_actions import ActionHost
from tests import helpers as H
from tests.convention_checks import snap, tr, under
from tests.log_audit import observation_problems, s2a_problems

TK1 = "UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING"
SIDE = {"deck": [H.WATER] * 12, "prizes": [H.WATER] * 3}
KEYS = (C.DEFAULT_SET, tr(150), tr(151))


def waiting(bench, *, key=C.DEFAULT_SET, turn=7, ditto_damage=40):
    """プレイヤー 0 のメタモン（HP 50。［へんしん］）の前で、プレイヤー 1 の対戦ポケモンが「どく」できぜつし、サイドを取ったあとの、バトル場に出す決定。"""
    state = under(H.build_test_state([{**SIDE, "active": {"card": H.DITTO, "damage": ditto_damage}, "bench": [H.CHANSEY]},
                                      {**SIDE, "active": {"card": H.CHANSEY, "damage": 110, "poison": 10}, "bench": list(bench)}], turn_number=turn, current_player=(turn + 1) % 2), key)
    state = apply_command(state, EndTurn(state.current_player))
    while state.decision is not None and state.decision.kind != PROMOTE_ACTIVE:
        state = apply_command(state, TakePrize(state.decision.player, state.decision.options[0]))
    return state


def promote(state, option):
    """バトル場に出すコマンド（決定の選べるものは場のポケモンの番号、コマンドはカードの番号）。"""
    return PromoteActive(1, next(p.card for p in state.players[1].bench if p.pokemon_id == option))


class PromoteDeadEndTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((check_invariants(state), s2a_problems(state), observation_problems(state)), ([], [], []))
        self.assertEqual(snap(S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state))).state), snap(state))

    def test_halts_when_every_answer_is_refused(self):
        """控えが HP 40 のポケモンだけなら、だれを出してもメタモンの HP が 40 になり、のっているダメージ 40 に届く（TK1）。"""
        for key in KEYS:
            for turn in (7, 8):
                for bench in ((H.PONYTA,), (H.PONYTA, H.PONYTA)):
                    with self.subTest(key=key[0], turn=turn, bench=len(bench)):
                        state = waiting(bench, key=key, turn=turn)
                        self.audited(state)
                        before = snap(state)
                        for option in state.decision.options:
                            for command in (promote(state, option), ResolveDecision(1, state.decision.id, (option,))):
                                done = apply_command(state, command)
                                self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, TK1))
                                self.assertIsNone(done.players[1].active)  # その前の状態のまま（だれも出していない）
                                self.assertEqual((len(done.players[1].bench), done.players[0].active.damage), (len(bench), 40))
                                self.audited(done)
                        self.assertEqual(snap(state), before)

    def test_only_the_answer_is_refused_when_another_is_possible(self):
        """HP 120 のポケモンも控えにいれば、HP 40 のポケモンを出す答えだけを断り、対戦は続く。"""
        for key in KEYS:
            with self.subTest(key=key[0]):
                state = waiting((H.PONYTA, H.CHANSEY), key=key)
                small, large = state.decision.options
                with self.assertRaises(UnsupportedError) as caught:
                    apply_command(state, promote(state, small))
                self.assertEqual(caught.exception.code, TK1)
                done = apply_command(state, promote(state, large))
                self.assertEqual((done.phase, done.current_player), (Phase.MAIN, 1))
                self.audited(done)

    def test_not_reached(self):
        done = waiting((H.PONYTA,), ditto_damage=30)
        done = apply_command(done, promote(done, done.decision.options[0]))
        self.assertEqual((done.phase, done.players[0].active.damage), (Phase.MAIN, 30))
        self.audited(done)

    def test_commands_outside_a_decision_are_still_refused(self):
        """決定への答えでないコマンドは、今までどおり断るだけ（ほかの操作ができる）。"""
        state = under(H.build_test_state([{**SIDE, "active": {"card": H.DITTO, "damage": 40}}, {**SIDE, "active": H.CHANSEY}], turn_number=7), C.DEFAULT_SET)
        self.assertFalse(engine._no_answer_left(state, EndTurn(0), None))

    def test_scram_restored_uses_the_same_rule(self):
        """［ずらかる］の力がもどる理由（SC2）でも同じ。この形になる盤面は見つけていないので、確かめる関数を置きかえて経路だけを確かめる。"""
        state = waiting((H.CHANSEY, H.CHANSEY))
        owner_and_pokemon = [(0, state.players[0].bench[0])]
        self.assertEqual(scram_restored(state, state), [])
        with mock.patch.object(engine, "scram_restored", lambda before, after: owner_and_pokemon):
            done = apply_command(state, promote(state, state.decision.options[0]))
        self.assertIs(done.phase, Phase.HALTED)
        self.assertIsNone(done.players[1].active)
        only = state.decision.options[1]
        with mock.patch.object(engine, "scram_restored", lambda before, after: [] if after.players[1].active is not None and after.players[1].active.pokemon_id == only else owner_and_pokemon):
            with self.assertRaises(UnsupportedError) as caught:
                apply_command(state, promote(state, state.decision.options[0]))
            self.assertEqual(caught.exception.code, done.halt.code)
            self.assertIs(apply_command(state, promote(state, only)).phase, Phase.MAIN)

    def test_action_host(self):
        """対戦の入口: 行き止まりにならず、止まった理由のある終わりになる。"""
        host = ActionHost.from_state(waiting((H.PONYTA,), key=tr(151)))
        actor = host.session(1)
        resp = actor.candidates()
        c = resp["candidates"][0]
        stage = actor.inputs(resp["game"], resp["revision"], c["id"])["stages"][0]
        actor.submit(resp["game"], resp["revision"], c["id"], [stage["options"][0]["id"]])
        self.assertEqual((host.game.state.phase, host.game.state.halt.code), (Phase.HALTED, TK1))


if __name__ == "__main__":
    unittest.main()
