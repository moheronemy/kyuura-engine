"""v0.484（docs/reused-turn-effect-trainer-v0.484.md）: 期限のある効果を与えるトレーナー（まきちらせ!ベトベトガス・カスミ・退化スプレーHYPER など）を、ダウジングマシーンで手札にもどして、同じ番にもう一度使う。
v0.483 までは、状態の確かめが同じカードの効果 2 つを不具合とみなし、内部エラーで断っていた。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

GAS, FINDER, W = H.GOOP_GAS_ATTACK, "PMCG1-087", H.WATER  # ダウジングマシーン: 手札を 2 枚トラッシュし、トラッシュのトレーナーカード 1 枚を手札に加える
MISTY, KOGA, WALL, BLAINE, SPRAY = "PMCG5-085", "PMCG6-094", "PMCG6-079", "PMCG6-093", "neo2-056"
STARYU = "PMCG5-027"


def play(state, card, player=0):
    return apply_command(state, PlayTrainer(player, H.uids(state, player, "hand", card)[0]))


def recover(state, uid):
    """ダウジングマシーンで、水エネルギー 2 枚をトラッシュして ``uid`` を手札にもどす。"""
    state = play(state, FINDER)
    while state.decision is not None:
        d = state.decision
        choice = (uid,) if uid in d.options and d.max_choices == 1 else tuple(H.uids(state, 0, "hand", W)[:d.min_choices])
        state = apply_command(state, ResolveDecision(d.player, d.id, choice))
    return state


def settle(state):
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, tuple(d.options[-max(1, d.min_choices):])))
    return state


def board(card, active=H.CHANSEY, bench=(H.CHANSEY,), key=C.DEFAULT_SET, opponent=H.CHANSEY):
    return under(H.build_test_state([{"active": active, "bench": list(bench), "hand": [card, FINDER] + [W] * 6, "deck": [W] * 10},
                                     {"active": opponent, "bench": [H.CHANSEY], "deck": [W] * 10}], turn_number=7), key)


class ReusedTrainerTest(unittest.TestCase):
    def twice(self, card, **kw):
        state = board(card, **kw)
        uid = H.uids(state, 0, "hand", card)[0]
        once = settle(play(state, card))
        return once, settle(play(recover(once, uid), card)), uid

    def test_every_trainer_with_a_turn_effect(self):
        """どのカードでも、効果が 2 つになり、期限の番の終わりに 2 つとも消える。"""
        for card in (GAS, MISTY, KOGA, WALL, BLAINE):
            for key in (C.DEFAULT_SET, tr(149)):
                with self.subTest(card=card, key=key[0]):
                    once, done, uid = self.twice(card, key=key)
                    self.assertEqual([(e.source_card, e.created_turn) for e in done.trainer_effects], [(uid, 7)] * 2)
                    self.assertEqual(done.trainer_effects[0], once.trainer_effects[0])
                    self.assertEqual((check_invariants(done), observation_problems(done), s2a_problems(done)), ([], [], []))
                    report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(done)))
                    self.assertEqual((report.status, report.state.trainer_effects), ("restored", done.trainer_effects))
                    ended = apply_command(done, EndTurn(0))
                    if done.trainer_effects[0].expires_turn > 7:
                        self.assertEqual(len(ended.trainer_effects), 2)
                        ended = apply_command(ended, EndTurn(1))
                    self.assertEqual(ended.trainer_effects, ())
                    self.assertEqual(sum(e["kind"] == "trainer_effect_removed" for e in ended.log), 2)

    def test_misty_adds_twenty_for_each_use(self):
        """「カスミ」を 2 回使えば、2 枚使ったときと同じに、20 ずつ 2 回加える。"""
        damage = []
        for state in self.twice(MISTY, active={"card": STARYU, "energy": [W]})[:2]:
            done = apply_command(H.with_coin_results(state, H.CoinSide.TAILS), UseAttack(0, 0))
            damage.append(done.players[1].active.damage)
        self.assertEqual(damage, [40, 60])

    def test_devolution_spray_on_two_pokemon(self):
        """退化スプレーHYPER を 2 匹に使うと、どちらもこの番は進化できない。"""
        grown = {"card": H.WARTORTLE, "evolved_from": H.SQUIRTLE, "played_turn": 1, "evolved_turn": 5}
        _, done, uid = self.twice(SPRAY, active=dict(grown), bench=(dict(grown), H.CHANSEY))
        targets = [p for p in done.players[0].in_play() if done.card_def(p.card).id == H.SQUIRTLE]
        self.assertEqual(len(targets), 2)
        self.assertEqual([E.evolution_ban(done, p).source_card for p in targets], [uid] * 2)
        self.assertEqual((check_invariants(done), observation_problems(done)), ([], []))
        self.assertEqual(apply_command(done, EndTurn(0)).trainer_effects, ())

    def test_the_state_check_still_finds_a_wrong_count(self):
        """効果の数がログと違えば、今までどおり見つける。"""
        once, done, _ = self.twice(GAS)
        for state, effects in ((once, once.trainer_effects * 2), (done, done.trainer_effects[:1]), (done, done.trainer_effects + done.trainer_effects[:1])):
            bad = state.clone()
            bad.trainer_effects = effects
            self.assertTrue([p for p in check_invariants(bad) if "期限のあるトレーナーの効果" in p])

    def test_audit(self):
        """正式な対戦開始からの局。監査は指摘せず、もう一度使った記録を消すと見つける。"""
        g = Game((deck({H.CHANSEY: 4, GAS: 4, FINDER: 4}), deck({H.CHANSEY: 4})), ((H.CHANSEY, GAS, FINDER, W, W), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR149@1")
        g.place(0, H.CHANSEY).place(1, H.CHANSEY).start()
        uid = g.uid(0, GAS)
        g.do(PlayTrainer(0, uid))
        g.state = recover(g.state, uid)
        done = g.do(PlayTrainer(0, uid)).end(2).state
        self.assertEqual(sum(e["kind"] == "trainer_effect_added" for e in done.log), 2)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, kind="play_trainer", card=uid)))))
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, kind="trainer_effect_removed")))))


if __name__ == "__main__":
    unittest.main()
