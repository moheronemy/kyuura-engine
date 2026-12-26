"""v0.498（docs/repeated-quiz-v0.498.md）: クイズ・「ポケモン性格判定」を、ダウジングマシーンで手札にもどして、同じ番に、同じカードを置いてもう一度使う。
v0.497 までは、状態の確かめが 1 回目の置いた記録と取りちがえて、内部エラーになった。"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

W, FINDER = H.WATER, "PMCG1-087"
QUIZZES = ("GD5-016", "PMCG6-082", "neo4-105")  # カツラのクイズ その1・その3・ポケモン性格判定


def play(state, card):
    return apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", card)[0]))


def quiz(test, state, card, put):
    """``put`` を置いてクイズを使い終える。ほかの決定ははじめの選べるもの。"""
    state = play(state, card)
    while state.decision is not None:
        d = state.decision
        choice = (put,) if put in d.options and d.kind == "quiz_card" else d.options[:max(1, d.min_choices)] if d.options else (5,)
        state = apply_command(state, ResolveDecision(d.player, d.id, choice))
        test.clean(state)
    return state


def recover(state, uid):
    state = play(state, FINDER)
    while state.decision is not None:
        d = state.decision
        choice = (uid,) if uid in d.options and d.max_choices == 1 else tuple(H.uids(state, 0, "hand", W)[:d.min_choices])
        state = apply_command(state, ResolveDecision(d.player, d.id, choice))
    return state


class RepeatedQuizTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_twice(self):
        grown = next(i for i, d in sorted(H.load_card_pool().definitions.items()) if d.category == "pokemon" and d.is_evolution_pokemon and d.attacks and d.dex)
        for card in QUIZZES:
            for key in (C.DEFAULT_SET, tr(149)):
                with self.subTest(card=card, key=key[0]):
                    state = under(H.build_test_state([{"active": H.CHANSEY, "bench": [H.CHANSEY], "hand": [card, FINDER, grown] + [W] * 6, "deck": [W] * 30},
                                                      {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": [W] * 30}], turn_number=7), key)
                    uid, put = (H.uids(state, 0, "hand", c)[0] for c in (card, grown))
                    once = quiz(self, state, card, put)
                    self.assertIn(put, once.players[0].hand)
                    twice = quiz(self, recover(once, uid), card, put)
                    self.assertEqual((twice.set_aside, sum(e["kind"] == "play_trainer" and e["card"] == uid for e in twice.log)), ((), 2))
                    self.assertIn(put, twice.players[0].hand)

    def test_audit(self):
        """正式な対戦開始からの局。監査は指摘せず、2 回目の置いた記録を消すと見つける。"""
        card = QUIZZES[1]
        g = Game((deck({H.CHANSEY: 4, card: 4, FINDER: 4, H.PONYTA: 4}), deck({H.CHANSEY: 4})), ((H.CHANSEY, card, FINDER, H.PONYTA, W, W), (H.CHANSEY,)),
                 conventions="CS-KYUURA-PLAY-TR149@1")
        g.place(0, H.CHANSEY).place(1, H.CHANSEY).start()
        uid, put = g.uid(0, card), g.uid(0, H.PONYTA)
        g.state = quiz(self, g.state, card, put)
        g.state = recover(g.state, uid)
        g.state = quiz(self, g.state, card, put)
        done = g.end().state
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        last = max(i for i, e in enumerate(done.log) if e["kind"] == "play_trainer" and e["card"] == uid)
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(last + 1))))


if __name__ == "__main__":
    unittest.main()
