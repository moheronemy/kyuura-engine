"""v0.340（docs/transparency-once-across-decision-v0.340.md）: 決定をはさむワザで、同じ相手の［とうめい］のコインを 2 回投げる誤りの直し。1 つのワザで 1 匹につき 1 回（T4）。"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from kyuura_engine import snapshot as S
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.audit_games import Game, deck
from tests.log_audit import log_problems, observation_problems, s2a_problems


HD, TL = CoinSide.HEADS, CoinSide.TAILS
CHARMANDER, HAUNTER, GASTLY, R, P = "PMCG6-025", "PMCG3-030", "PMCG3-029", H.FIRE, H.PSYCHIC  # カツラのヒトカゲ（0: メラメラ）・ゴースト（とうめい）


def board(*sides, opponent=None):
    opponent = opponent or T61.mon(HAUNTER, (P, P), evolved_from=GASTLY)
    return H.with_coin_results(T61.table(T61.mon(CHARMANDER, (R,)), bench=(H.RATTATA,), opponent_active=opponent), *sides)


def play(state, player=0):
    """メラメラ: 宣言 → 自分のエネルギーを選ぶ → （受けるなら）相手のエネルギーを選ぶ。途中の状態も返す。"""
    seen, state = [], apply_command(state, UseAttack(player, 0))
    turn = state.turn_number
    while state.decision is not None and state.turn_number == turn and "energy" in state.decision.kind:
        seen.append(state)
        state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:1]))
    return seen, state


def checks(state):
    return [e["result"] for e in state.log if e["kind"] == "evade_check"]


class TransparencyOnceTest(unittest.TestCase):
    def test_tails_receives_both_without_a_second_coin(self):
        """ダメージのときのコインが「うら」なら、決定のあとのエネルギーのトラッシュも受ける。次のコイン（「おもて」）は投げない。"""
        seen, done = play(board(TL, HD))
        self.assertEqual(checks(done), ["tails"])
        self.assertEqual((done.players[1].active.damage, len(done.players[1].active.energy)), (10, 1))
        self.assertEqual([s.decision.kind for s in seen], ["discard_energy", "discard_opponent_energy"])
        for state in (*seen, done):
            T11.audited(self, state)

    def test_heads_receives_neither(self):
        seen, done = play(board(HD, TL))
        self.assertEqual(checks(done), ["heads"])
        self.assertEqual((done.players[1].active.damage, len(done.players[1].active.energy)), (0, 2))
        self.assertEqual(len(seen), 1)
        T11.audited(self, done)

    def test_saved_and_restored_between_the_decisions(self):
        seen, done = play(board(TL, HD))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(seen[0])))
        self.assertEqual(report.status, "restored")
        state = report.state
        while state.decision is not None and "energy" in state.decision.kind:
            state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:1]))
        self.assertEqual([dict(e) for e in state.log], [dict(e) for e in done.log])

    def test_every_preflight_mode_agrees(self):
        results = {repr(T11.snap(H.apply_kernel(board(TL, HD), UseAttack(0, 0), preflight=mode))) for mode in PREFLIGHT_MODES}
        self.assertEqual(len(results), 1)

    def test_decision_form_is_unchanged_without_transparency(self):
        """［とうめい］のない相手では、決定の続きの情報に結果を書かない（今までと同じ形）。"""
        seen, done = play(board(opponent=T61.mon(H.CHANSEY, (P, P))))
        self.assertNotIn("reception", dict(seen[0].decision.context_value("frame") or ()))
        self.assertIn("reception", dict(play(board(TL, HD))[0][0].decision.context_value("frame")))
        self.assertEqual(len(done.players[1].active.energy), 1)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: 5 番に、カツラのヒトカゲがゴーストに「メラメラ」を使う。"""
        for first, second in ((TL, HD), (HD, TL)):
            with self.subTest(first=first):
                g = Game((deck({CHARMANDER: 4, R: 12}), deck({GASTLY: 4, HAUNTER: 4, P: 12})), ((CHARMANDER, R), (GASTLY, HAUNTER, P, P)), conventions="CS-KYUURA-PLAY-TR59@1")
                g.place(0, CHARMANDER).place(1, GASTLY).start().attach(0, R).end().attach(1, P).end(2).evolve(1, HAUNTER).attach(1, P).end()
                g.state = H.with_coin_results(g.state, first, second)
                done = g.do(UseAttack(0, 0)).answer_all().end().state
                self.assertEqual(checks(done), [first.value])
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))


if __name__ == "__main__":
    unittest.main()
