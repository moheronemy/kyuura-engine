"""v0.488（docs/old-rod-baby-v0.488.md）: トラッシュにベイビィポケモンカードがあるときの、ボロのつりざお（neo3-053）。
v0.487 までは、候補の作成と使用が内部エラーになった。"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine.legal_actions import ActionHost
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

ROD, PICHU, BILL, FINDER, W = "neo3-053", "neo1-042", "PMCG1-074", "PMCG1-087", H.WATER
HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS


def board(discard, key=C.DEFAULT_SET, hand=(ROD,)):
    return under(H.build_test_state([{"active": H.CHANSEY, "bench": [H.CHANSEY], "hand": list(hand), "deck": [W] * 5, "discard": list(discard)},
                                     {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7), key)


def offered(state):
    """合法手 API の候補にある、手札のトレーナーカード（送れるものだけ）。"""
    session = ActionHost.from_state(state).session(0)
    found = session.candidates()
    for candidate in found["candidates"]:
        if candidate["kind"] == "play_trainer":
            stage = session.inputs(found["game"], found["revision"], candidate["id"])["stages"][0]
            return [o["card_id"] for o in stage["options"] if o["processability"] == "may_stop_later"]
    return []


class OldRodBabyTest(unittest.TestCase):
    def rod(self, state, *coins):
        return apply_command(H.with_coin_results(state, *coins), PlayTrainer(0, H.uids(state, 0, "hand", ROD)[0]))

    def test_a_baby_is_a_pokemon_card(self):
        """「おもて」2 枚なら、ベイビィポケモンカードも選べて、手札に加わる。"""
        for key in (C.DEFAULT_SET, tr(149)):
            with self.subTest(key=key[0]):
                state = board([PICHU, H.CHANSEY, BILL, W], key)
                self.assertEqual(offered(state), [ROD])
                asked = self.rod(state, HD, HD)
                self.assertEqual([asked.cards[u].card_id for u in asked.decision.options], [PICHU, H.CHANSEY])
                done = apply_command(asked, ResolveDecision(0, asked.decision.id, asked.decision.options[:1]))
                self.assertEqual([done.cards[u].card_id for u in done.players[0].hand], [PICHU])
                for s in (asked, done):
                    self.assertEqual((check_invariants(s), observation_problems(s), s2a_problems(s)), ([], [], []))

    def test_a_baby_alone_is_enough(self):
        """トラッシュのポケモンのカードがベイビィだけでも使える。「うら」2 枚ならトレーナーカードだけを選ぶ。"""
        state = board([PICHU, BILL])
        self.assertEqual(offered(state), [ROD])
        asked = self.rod(state, TL, TL)
        self.assertEqual([asked.cards[u].card_id for u in asked.decision.options], [BILL])

    def test_every_baby(self):
        """登録されているどのベイビィポケモンカードも、ポケモンのカードとして選べる。"""
        pool = H.load_card_pool()
        babies = sorted(i for i, d in pool.definitions.items() if d.is_baby_pokemon)
        self.assertEqual(len(babies), 13)
        for baby in babies:
            with self.subTest(baby=baby):
                asked = self.rod(board([baby, BILL]), HD, HD)
                self.assertEqual([asked.cards[u].card_id for u in asked.decision.options], [baby])

    def test_audit(self):
        """正式な対戦開始からの局。監査は指摘せず、コインの記録を書きかえると見つける。"""
        g = Game((deck({H.CHANSEY: 4, ROD: 4, FINDER: 4, PICHU: 4, BILL: 4}), deck({H.CHANSEY: 4})), ((H.CHANSEY, ROD, FINDER, PICHU, BILL), (H.CHANSEY,)),
                 conventions="CS-KYUURA-PLAY-TR149@1")
        g.place(0, H.CHANSEY).place(1, H.CHANSEY).start()
        pichu, bill = g.uid(0, PICHU), g.uid(0, BILL)
        g.trainer(0, BILL)
        cost = (pichu, g.uid(0, W))
        g.trainer(0, FINDER)
        while g.state.decision is not None:
            g.answer((bill,) if bill in g.state.decision.options else cost)
        g.state = H.with_coin_results(g.state, HD, HD)
        done = g.trainer(0, ROD).answer((pichu,)).end().state
        self.assertIn(pichu, done.players[0].hand)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        self.assertTrue(log_problems(rewritten(done, lambda log: log[position(log, kind="retrieve_trainer", card=pichu)].update(card=cost[1]))))


if __name__ == "__main__":
    unittest.main()
