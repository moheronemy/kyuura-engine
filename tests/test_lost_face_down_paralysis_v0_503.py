"""v0.503（docs/lost-face-down-paralysis-v0.503.md）: バトル場のうらのカードがトレーナーカードのとき、相手が、ダメージのあとのコインでマヒにするワザを使う。
v0.502 までは、おもてにしてトラッシュしたトレーナーカードの HP を読んで、内部エラーになった。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, Retreat, UseAttack, apply_command, check_invariants
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, PLAN, L = H.WATER, "PMCG5-093", H.LIGHTNING
PIKACHU = {"card": "PR1-003", "energy": [L] * 3}  # でんきショック: コインが「おもて」なら相手をマヒ


def facing(hidden, key=tr(149)):
    """プレイヤー 0 が ``hidden`` をうらにして出し、にげてバトル場に出し、相手の番になった盤面。規約のない集合では、うらのカードがほかのカードのとき
    （``UNRESOLVED_PREVENTED_EFFECT_COIN``）のために、どのカードでも同じ理由で止まるので、続行規約のある集合で確かめる。"""
    state = under(H.build_test_state([{"active": {"card": H.CHANSEY, "energy": [W] * 2}, "bench": [H.CHANSEY], "hand": [PLAN, hidden], "deck": [W] * 5},
                                      {"active": dict(PIKACHU), "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7), key)
    uid = H.uids(state, 0, "hand", hidden)[0]
    state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", PLAN)[0]))
    state = apply_command(state, ResolveDecision(0, state.decision.id, (uid,)))
    return apply_command(apply_command(state, Retreat(0, tuple(state.players[0].active.energy[:1]), uid)), EndTurn(0)), uid


class LostFaceDownParalysisTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_a_trainer_card(self):
        """トレーナーカードならトラッシュされ、対象がいないので、マヒのコインを投げない。きぜつではなく、サイドを取らない。"""
        for hidden in (H.SWITCH,):
            with self.subTest(hidden=hidden):
                state, uid = facing(hidden)
                done = apply_command(state, UseAttack(1, 1))
                self.assertIn(uid, done.players[0].discard)
                self.assertEqual((done.decision.kind, done.decision.player, len(done.players[1].prizes)), ("promote_active", 0, 6))
                self.assertFalse([e for e in done.log if e["kind"] == "coin_flip" and e.get("effect") == "PR1-003#1"])
                self.clean(done)

    def test_a_basic_pokemon(self):
        """たねポケモンなら、おもてになって、今までどおりダメージとマヒを受ける。"""
        state, uid = facing(H.CHANSEY)
        done = apply_command(H.with_coin_results(state, H.CoinSide.HEADS), UseAttack(1, 1))
        self.assertEqual(done.players[0].active.card, uid)
        self.assertGreater(done.players[0].active.damage, 0)
        self.assertTrue(done.players[0].active.conditions.paralyzed)
        self.clean(done)


if __name__ == "__main__":
    unittest.main()
