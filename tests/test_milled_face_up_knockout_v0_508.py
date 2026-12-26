"""v0.508（docs/milled-face-up-knockout-v0.508.md）: アリゲイツ（PF1-008）の「まきこむ」で、自分の山札の上のおもてのカード（フラッシュ）をトラッシュし、相手をきぜつさせる。
v0.507 までは、きぜつのあとに書いた山札の上のカードの記録のために、状態の確かめがきぜつを見つけられず、内部エラーになった。"""

from __future__ import annotations

import unittest

from kyuura_engine import EvolvePokemon, PlayTrainer, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.audit_games import Game, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

W, FLASH, TOTODILE, CROCONAW, MAGBY = H.WATER, "ES2-035", "PF1-007", "PF1-008", "PMCG1-016"


class MilledFaceUpKnockoutTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def game(self):
        """正式な対戦開始からの局。プレイヤー 0 がフラッシュを使い、「まきこむ」（50。弱点で 100）でポニータをきぜつさせる。"""
        mine = [TOTODILE] * 4 + [CROCONAW] * 4 + [FLASH] * 4 + [H.WATER] * 48
        theirs = [MAGBY] * 4 + [H.FIRE] * 56
        g = Game((mine, theirs), ((TOTODILE, CROCONAW, FLASH, W, W, W), (MAGBY, MAGBY)), conventions="CS-KYUURA-PLAY-TR149@1")
        g.place(0, TOTODILE).place(1, MAGBY, (MAGBY,)).start().attach(0).end(2).attach(0)
        g.do(EvolvePokemon(0, g.uid(0, CROCONAW), g.active(0).pokemon_id)).end(2).attach(0)
        return g.trainer(0, FLASH).answer_all()

    def test_the_prize_decision(self):
        g = self.game()
        self.assertTrue([u for u in g.state.face_up_deck if u in g.state.players[0].deck[:3]])
        g.do(UseAttack(0, 1))
        self.assertEqual((g.state.decision.kind, g.state.decision.player), ("take_prize", 0))
        log = g.state.log
        self.assertGreater(position(log, kind="face_up_deck_top"), position(log, kind="knock_out"))
        self.clean(g.state)
        done = g.answer_all().end().state
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_the_state_check_still_needs_the_knockout(self):
        g = self.game()
        g.do(UseAttack(0, 1))
        bad = rewritten(g.state, lambda log: log.pop(position(log, kind="knock_out")))
        self.assertTrue([p for p in check_invariants(bad) if "きぜつ（ログ knock_out）がない" in p])


if __name__ == "__main__":
    unittest.main()
