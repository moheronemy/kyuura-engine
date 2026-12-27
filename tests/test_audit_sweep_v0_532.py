"""v0.532（docs/audit-sweep-v0.532.md）: 3 回目の seed での無作為の調べで、監査が誤って指摘した場面を直す（エンジンの処理は正しい）。代表の場面と、書きかえた記録を見つけること。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack, apply_command
from kyuura_engine import conventions as C
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

TR, HD, TL = "CS-KYUURA-PLAY-TR149", H.CoinSide.HEADS, H.CoinSide.TAILS
BELLOSSOM, GLOOM, ODDISH, MEW, SUICUNE, BEEDLE, ENTEI = "PRN-043", "neo1-008", "PMCG4-003", "PR1-012", "neo3-021", "neo2-002", "PF2-008"


class ConventionRecordTest(unittest.TestCase):
    def board(self, mine, theirs, bench=True):
        side = {"deck": [H.WATER] * 6, "prizes": [H.WATER] * 3, "bench": [H.CHANSEY]}
        state = H.build_test_state([{**side, "active": mine, "bench": [H.CHANSEY] if bench else []}, {**side, "active": theirs}], turn_number=7, seed=1)
        state.conventions = C.registered_identity((TR, 1))
        return state

    def test_tails_that_only_moves_the_attacker(self):
        """キレイハナの「フローラルスピン」の「うら」は自分の入れ替え。相手が受けなかった効果の記録はない。"""
        mine = {"card": BELLOSSOM, "evolved_from": [ODDISH, GLOOM], "energy": [H.GRASS] * 3}
        done = {}
        for side in (HD, TL):
            state = apply_command(H.with_coin_results(self.board(mine, MEW, bench=False), side), UseAttack(0, 0))
            done[side] = state
            self.assertTrue([e for e in state.log if e["kind"] == "convention_applied"])
            self.assertEqual((s2a_problems(state), observation_problems(state)), ([], []))
        at = position(done[TL].log, kind="coin_flip")
        self.assertNotEqual(s2a_problems(rewritten(done[TL], lambda log: log[at].update(result="heads"))), [])

    def test_no_record_for_a_pokemon_without_hp(self):
        """［クリスタルボディ］のスイクンが、「オーロラウェーブ」のダメージで HP 以上になった。効果の対象がないので、受けなかった記録もない。"""
        for damage, prevented in ((40, 0), (0, 1)):
            with self.subTest(damage=damage):
                state = self.board({"card": SUICUNE, "energy": [H.WATER] * 3}, {"card": SUICUNE, "damage": damage})
                done = apply_command(H.with_coin_results(state, HD, TL), UseAttack(0, 0))
                self.assertEqual(len([e for e in done.log if e["kind"] == "effect_prevented"]), prevented)
                self.assertEqual((s2a_problems(done), observation_problems(done)), ([], []))
                if prevented:
                    at = position(done.log, kind="effect_prevented")
                    self.assertNotEqual(s2a_problems(rewritten(done, lambda log: log.pop(at))), [])


class FromTheStartTest(unittest.TestCase):
    def test_returned_to_the_deck_before_the_poison(self):
        """ビードルの「とげでつつく」を受けたエンテイが、［はしりさる］で山札にもどったら、どくにする対象がいない。"""
        for side in (HD, TL):
            with self.subTest(side=side):
                g = Game((deck({BEEDLE: 4, H.GRASS: 30}), deck({ENTEI: 4, H.CHANSEY: 4})), ((BEEDLE, H.GRASS), (ENTEI, H.CHANSEY)), conventions=f"{TR}@1")
                g.place(0, BEEDLE).place(1, ENTEI, (H.CHANSEY,)).start().attach(0, H.GRASS)
                g.state = H.with_coin_results(g.state, HD, side)
                g.do(UseAttack(0, 0)).answer_all().end()
                self.assertEqual([e["returned"] for e in g.state.log if e["kind"] == "bolt_check"], [side is HD])
                self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))
                if side is TL:
                    at = position(g.state.log, kind="special_condition")
                    self.assertNotEqual(log_problems(rewritten(g.state, lambda log: log.pop(at))), [])


if __name__ == "__main__":
    unittest.main()
