"""v0.491（docs/recall-after-moving-v0.491.md）: 「思い出させる」（PMCG5-071）を使ったあと、同じ番に、そのカードがトラッシュをはなれる（トラッシュ交換・ダウジングマシーン）。
v0.490 までは、状態の確かめが、使ったカードがトラッシュにないのを不具合とみなし、内部エラーで断っていた。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

RECALL, EXCHANGE, FINDER, W = "PMCG5-071", "PMCG6-077", "PMCG1-087", H.WATER
TL = H.CoinSide.TAILS
GROWN = {"card": H.WARTORTLE, "evolved_from": H.SQUIRTLE, "energy": [W] * 3}


def board(key=C.DEFAULT_SET):
    return under(H.build_test_state([{"active": dict(GROWN), "bench": [H.CHANSEY], "hand": [RECALL, EXCHANGE, FINDER] + [W] * 5, "deck": [W] * 30},
                                     {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": [W] * 10}], turn_number=7), key)


def play(state, card):
    return apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", card)[0]))


def recover(state, uid):
    state = play(state, FINDER)
    while state.decision is not None:
        d = state.decision
        choice = (uid,) if uid in d.options and d.max_choices == 1 else tuple(H.uids(state, 0, "hand", W)[:d.min_choices])
        state = apply_command(state, ResolveDecision(d.player, d.id, choice))
    return state


class RecallAfterMovingTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.recalls), ("restored", state.recalls))

    def lower_attack(self, state):
        """進化前のワザを使う。効果はその番だけ。"""
        done = apply_command(H.with_coin_results(state, TL), UseAttack(0, 0, state.players[0].active.evolution_stack[-1]))
        self.assertEqual((done.log[position(done.log, kind="attack")]["card_id"], done.recalls), (H.SQUIRTLE, ()))
        return done

    def test_trash_exchange(self):
        """トラッシュ交換でカードが山札にもどっても、この番は進化前のワザを使える。"""
        for key in (C.DEFAULT_SET, tr(149)):
            with self.subTest(key=key[0]):
                recalled = play(board(key), RECALL)
                uid = recalled.players[0].discard[0]
                done = play(recalled, EXCHANGE)
                self.assertIn(uid, [*done.players[0].deck, *done.players[0].discard])
                self.assertEqual(done.recalls, recalled.recalls)
                self.clean(done)
                self.lower_attack(done)

    def test_used_again_after_the_item_finder(self):
        """ダウジングマシーンで手札にもどし、もう一度使える。記録は使った数だけ持つ。"""
        for key in (C.DEFAULT_SET, tr(149)):
            with self.subTest(key=key[0]):
                recalled = play(board(key), RECALL)
                uid = recalled.players[0].discard[0]
                held = recover(recalled, uid)
                self.assertIn(uid, held.players[0].hand)
                self.clean(held)
                again = play(held, RECALL)
                self.assertEqual(again.recalls, recalled.recalls * 2)
                self.clean(again)
                self.lower_attack(again)
                self.assertEqual(apply_command(again, EndTurn(0)).recalls, ())

    def test_the_state_check_still_finds_problems(self):
        """記録の数がログと違う・使い終えた記録がない状態は見つける。"""
        recalled = play(board(), RECALL)
        for records in (recalled.recalls * 2, ()):
            bad = recalled.clone()
            bad.recalls = records
            self.assertEqual(bool([p for p in check_invariants(bad) if "「思い出させる」の記録" in p]), bool(records))
        lost = rewritten(recalled, lambda log: log.pop(position(log, kind="discard_trainer")))
        self.assertTrue([p for p in check_invariants(lost) if "使用中でも使い終えたものでもない" in p])

    def test_audit(self):
        """正式な対戦開始からの局。監査は指摘せず、使った記録を消すと見つける。"""
        g = Game((deck({H.SQUIRTLE: 4, H.WARTORTLE: 4, RECALL: 4, EXCHANGE: 4}), deck({H.CHANSEY: 4})),
                 ((H.SQUIRTLE, H.WARTORTLE, RECALL, EXCHANGE), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR149@1")
        g.place(0, H.SQUIRTLE).place(1, H.CHANSEY).start().attach(0).end(2).evolve(0, H.WARTORTLE).trainer(0, RECALL).trainer(0, EXCHANGE)
        done = g.end(2).state
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        uid = done.log[position(done.log, kind="recall")]["card"]
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, kind="play_trainer", card=uid)))))


if __name__ == "__main__":
    unittest.main()
