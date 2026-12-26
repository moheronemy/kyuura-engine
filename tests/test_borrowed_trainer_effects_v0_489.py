"""v0.489（docs/borrowed-trainer-effects-v0.489.md）: ナツメのサイキックコントロールで、相手のトラッシュの、番に続く効果を与えるトレーナーなどを使う。
v0.488 までは、状態の確かめが相手のカードを使った記録を不具合とみなし、内部エラーで断っていた。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

CONTROL, W = "PMCG6-088", H.WATER
GAS, MISTY, KOGA, WALL, BLAINE = H.GOOP_GAS_ATTACK, "PMCG5-085", "PMCG6-094", "PMCG6-079", "PMCG6-093"
RECALL, BREEDER, EXPERIMENT = "PMCG5-071", "PMCG1-094", "PMCG6-091"
STARYU, ABRA, ALAKAZAM = "PMCG5-027", "ES1-020", "PMCG4-035"
HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS


def board(card, key=C.DEFAULT_SET, active=H.CHANSEY, hand=()):
    return under(H.build_test_state([{"active": active, "bench": [H.CHANSEY], "hand": [CONTROL, W, W, *hand], "deck": [W] * 10},
                                     {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": [W] * 10, "discard": [card]}], turn_number=7), key)


def borrow(state, card, *coins):
    """サイキックコントロールの「おもて」で、相手のトラッシュの ``card`` を使い、決定にはじめの選べるもので答える。"""
    state = apply_command(H.with_coin_results(state, HD, *coins), PlayTrainer(0, H.uids(state, 0, "hand", CONTROL)[0]))
    state = apply_command(state, ResolveDecision(0, state.decision.id, (H.uids(state, 1, "discard", card)[0],)))
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
    return state


class BorrowedTrainerTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.log), ("restored", state.log))

    def test_turn_effects(self):
        """効果は使ったプレイヤーのもの。カードは持ち主のトラッシュにもどり、期限の番の終わりに効果が消える。"""
        for card in (GAS, MISTY, KOGA, WALL, BLAINE):
            for key in (C.DEFAULT_SET, tr(149)):
                with self.subTest(card=card, key=key[0]):
                    done = borrow(board(card, key), card)
                    uid = H.uids(done, 1, "discard", card)[0]
                    self.assertEqual([(e.player, e.source_card, e.created_turn) for e in done.trainer_effects], [(0, uid, 7)])
                    self.clean(done)
                    after = apply_command(done, EndTurn(0))
                    if done.trainer_effects[0].expires_turn > 7:
                        after = apply_command(after, EndTurn(1))
                    self.assertEqual(after.trainer_effects, ())

    def test_misty_damage(self):
        """相手の「カスミ」でも、自分の「カスミのポケモン」のワザに 20 加える。"""
        done = borrow(board(MISTY, active={"card": STARYU, "energy": [W]}), MISTY)
        self.assertEqual(apply_command(H.with_coin_results(done, TL), UseAttack(0, 0)).players[1].active.damage, 40)

    def test_recall(self):
        """相手の「思い出させる」で、自分の対戦ポケモンが進化前のワザを使える。"""
        done = borrow(board(RECALL, active={"card": H.WARTORTLE, "evolved_from": H.SQUIRTLE, "energy": [W] * 3}), RECALL)
        self.clean(done)
        lower = done.players[0].active.evolution_stack[-1]
        attacked = apply_command(H.with_coin_results(done, TL), UseAttack(0, 0, lower))
        self.assertEqual(attacked.log[position(attacked.log, kind="attack")]["card_id"], H.SQUIRTLE)
        self.assertEqual(attacked.recalls, ())

    def test_breeder(self):
        """相手の「ポケモン育て屋さん」で、自分のたねポケモンを 2 進化ポケモンに進化させる。"""
        done = borrow(board(BREEDER, active=ABRA, hand=(ALAKAZAM,)), BREEDER)
        self.assertEqual(done.card_def(done.players[0].active.card).id, ALAKAZAM)
        self.clean(done)
        self.clean(apply_command(done, EndTurn(0)))

    def test_experiment_tails(self):
        """相手の「ロケット団の実験」の「うら」で、使ったプレイヤーが次の自分の番にトレーナーを使えない。"""
        done = borrow(board(EXPERIMENT), EXPERIMENT, TL)
        self.assertEqual([(lock.player, lock.expires_turn) for lock in done.trainer_locks], [(0, 9)])
        self.clean(done)

    def test_the_state_check_still_needs_the_record(self):
        """相手のカードを使った記録がなければ、今までどおり見つける。"""
        done = borrow(board(MISTY), MISTY)
        bad = rewritten(done, lambda log: log.pop(position(log, kind="play_trainer", via=H.uids(done, 0, "discard", CONTROL)[0])))
        self.assertTrue([p for p in check_invariants(bad) if "使ったプレイヤーのそのカードではない" in p])

    def test_audit(self):
        """正式な対戦開始からの局。監査は指摘せず、効果の記録のカードを書きかえると見つける。"""
        g = Game((deck({H.CHANSEY: 4, CONTROL: 4}), deck({H.CHANSEY: 4, MISTY: 4})), ((H.CHANSEY, CONTROL), (H.CHANSEY, MISTY, W, W)), conventions="CS-KYUURA-PLAY-TR149@1")
        g.place(0, H.CHANSEY).place(1, H.CHANSEY).start().end().trainer(1, MISTY).answer_all().end()
        g.state = borrow(g.state, MISTY)
        done = g.end(2).state
        self.assertEqual(sum(e["kind"] == "trainer_effect_added" for e in done.log), 2)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        self.assertTrue(log_problems(rewritten(done, lambda log: log[position(log, kind="trainer_effect_added")].update(trainer_card=done.players[0].deck[0]))))


if __name__ == "__main__":
    unittest.main()
