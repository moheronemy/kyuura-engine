"""v0.495（docs/afterburn-between-switches-v0.495.md）: 「ポケモンぎゃくしめい」「ワープポイント」の 1 つめの入れ替えで、［やけのこり］のマグカルゴ（neo3-009）が控えにもどる。
v0.494 までは、［やけのこり］の決定の続きに 2 つめの入れ替えがある状態を、状態の確かめが不具合とみなして内部エラーになった。"""

from __future__ import annotations

import unittest

import dataclasses

from kyuura_engine import EvolvePokemon, PlayTrainer, ResolveDecision, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

W, REVERSE, SLUGMA, MAGCARGO = H.WATER, "neo1-075", "neo4-017", "neo3-009"
WARPS = ("PMCG6-080", "GD6-024")
MAGMA = {"card": MAGCARGO, "evolved_from": SLUGMA, "energy": [H.FIRE] * 2}
PLAIN = {"active": H.CHANSEY, "bench": [H.CHANSEY, H.PONYTA]}


def board(card, side, key=C.DEFAULT_SET):
    """``side`` のプレイヤーのバトル場がマグカルゴ。使うのはプレイヤー 0。"""
    players = [dict(PLAIN, hand=[card], deck=[W] * 5), dict(PLAIN, deck=[W] * 5)]
    players[side] = dict(players[side], active=dict(MAGMA))
    return under(H.build_test_state(players, turn_number=7), key)


def step(state):
    d = state.decision
    return apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))


class AfterburnBetweenSwitchesTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_first_switch(self):
        """1 つめに入れ替わる側がマグカルゴ: つけ替えるエネルギーを選び、そのあと 2 つめの入れ替えに進む。"""
        for card, side in ((REVERSE, 0), *((warp, 1) for warp in WARPS)):
            for key in (C.DEFAULT_SET, tr(149)):
                with self.subTest(card=card, key=key[0]):
                    state = board(card, side, key)
                    magma = state.players[side].active.pokemon_id
                    state = apply_command(state, PlayTrainer(0, state.players[0].hand[0]))
                    self.assertEqual(state.decision.kind, "select_pokemon")
                    burn = step(state)
                    self.assertEqual((burn.decision.player, burn.decision.kind), (side, "magma_pool_energy"))
                    self.clean(burn)
                    second = step(burn)
                    self.assertEqual((second.decision.kind, second.decision.resume), ("select_pokemon", "trainer"))
                    self.assertEqual((len(second.players[side].active.energy), len(second.find_pokemon(magma)[1].energy)), (1, 1))
                    self.clean(second)
                    done = step(second)
                    self.assertEqual((done.decision, done.trainer_in_use, sum(e["kind"] == "switch" for e in done.log)), (None, None, 2))
                    self.clean(done)

    def test_the_state_check_still_finds_another_trainer(self):
        state = board(REVERSE, 0)
        burn = step(apply_command(state, PlayTrainer(0, state.players[0].hand[0])))
        bad = burn.clone()
        context = []
        for key, value in burn.decision.context:
            if key == "followup":
                value = tuple((s[0], (*s[1][:6], tuple((k, (0, burn.players[0].deck[0], REVERSE)) if k == "use" else (k, v) for k, v in s[1][6]))) if s[0] == "restore" else s
                              for s in value)
            context.append((key, value))
        bad.decision = dataclasses.replace(bad.decision, context=tuple(context))
        self.assertTrue([p for p in check_invariants(bad) if "出し直す決定のトレーナー" in p])

    def test_audit(self):
        """正式な対戦開始からの局。監査は指摘せず、つけ替えの記録を消すと見つける。"""
        magma = [SLUGMA] * 4 + [MAGCARGO] * 4 + [H.CHANSEY] * 4 + [REVERSE] * 4 + [H.FIRE] * 44
        g = Game((magma, deck({H.CHANSEY: 4})), ((SLUGMA, MAGCARGO, H.CHANSEY, REVERSE, H.FIRE), (H.CHANSEY, H.CHANSEY)), conventions="CS-KYUURA-PLAY-TR149@1")
        g.place(0, SLUGMA, (H.CHANSEY,)).place(1, H.CHANSEY, (H.CHANSEY,)).start().attach(0, H.FIRE).end(2)
        g.do(EvolvePokemon(0, g.uid(0, MAGCARGO), g.active(0).pokemon_id)).trainer(0, REVERSE).answer_all()
        done = g.end().state
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, kind="magma_pool")))))


if __name__ == "__main__":
    unittest.main()
