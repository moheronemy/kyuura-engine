"""v0.448（docs/observation-hidden-uids-v0.448.md）: 観測の記録（番ごとの記録・ワザの履歴など）は、見えない場所にもどったカードの uid を書かない。"""

from __future__ import annotations

import unittest
from unittest import mock

from kyuura_engine import observation
from kyuura_engine.coins import CoinSide
from kyuura_engine.observation import observe
from kyuura_engine.serialize import state_to_dict
from kyuura_engine.state import BasicEntry, PoisonMist, ReplacementPoison, SuperTransform
from tests import helpers as H
from tests import test_sketch_perish_song_history_v0_100 as T100
from tests.log_audit import observation_problems

AIPOM, W, G = "neo1-067", H.WATER, H.GRASS
VIEWERS = (0, 1, None)


def pilfered():
    """相手のエイパムが「もちさる」で山札にもどった次の番。自分のドーブル（「スケッチ」）がいるので、番ごとの記録がある。"""
    return T100.opponent_turn(T100.mon(T100.SMEARGLE, (W, W)), T100.mon(AIPOM, (G,)), coins=(CoinSide.TAILS,), opponent_bench=(H.RATTATA,))


def attacks(state, viewer):
    return [r for r in observe(state, viewer)["turn_history"] if r["kind"] == "turn_attack"]


class HiddenUidTest(unittest.TestCase):
    def test_attacker_returned_to_deck_is_not_named(self):
        """対戦で見つかった場面: 使ったワザの記録のカードが山札にある。uid は書かず、番号・使ったワザは残る。"""
        state = pilfered()
        (record,) = [r for r in state_to_dict(state, 26)["turn_history"] if r["kind"] == "turn_attack"]
        self.assertIn(record["card"], state.players[1].deck)
        for viewer in VIEWERS:
            self.assertEqual(attacks(state, viewer), [{**record, "card": None}])
        self.assertEqual(record["declared"], [AIPOM, 0])
        self.assertEqual(observation_problems(state), [])

    def test_field_record_hides_only_hidden_cards(self):
        """場のカードの記録: 山札・相手の手札・うらのサイドにあるカードだけを None にし、並び・枚数は変えない。手札のカードは持ち主には見える。"""
        state = pilfered()
        index = next(i for i, r in enumerate(state.turn_history) if type(r).__name__ == "TurnField")
        hand, deck, prize, seen = state.players[1].hand[0], state.players[0].deck[0], state.players[0].prizes[0], state.players[0].active.card
        records = list(state.turn_history)
        records[index] = T100.dataclasses.replace(records[index], cards=(hand, seen, deck, prize))
        state.turn_history = tuple(records)
        for viewer, first in ((0, None), (1, hand), (None, None)):
            self.assertEqual(observe(state, viewer)["turn_history"][index]["cards"], [first, seen, None, None])
        self.assertEqual(observation_problems(state), [])

    def test_other_records(self):
        """同じ形の記録（［ポイズンミスト］・「ガスばくはつ」・進化元のない出し方・変身のもと）も同じ。"""
        state = pilfered()
        deck, seen = state.players[0].deck[0], state.players[0].active.card
        for card, shown in ((deck, None), (seen, seen)):
            state.poison_mists = (PoisonMist(0, 1, card, "ES3-007", 0, state.turn_number),)
            state.replacement_poisons = (ReplacementPoison(0, 1, "ES3-007", 0, 1, 2, card, True, state.turn_number),)
            for viewer in VIEWERS:
                with self.subTest(card=card, viewer=viewer):
                    view = observe(state, viewer)
                    self.assertEqual((view["poison_mists"][0]["source_card"], view["replacement_poisons"][0]["attacker_card"]), (shown, shown))
                    entry = {"card": card, "source_card": deck, "card_id": "x"}
                    self.assertEqual(observation._seen_record(state, entry, viewer), {"card": shown, "source_card": None, "card_id": "x"})
                    self.assertEqual(entry, {"card": card, "source_card": deck, "card_id": "x"})  # もとの記録は変えない
        self.assertTrue(all("card" in t.__dataclass_fields__ for t in (BasicEntry, SuperTransform)))

    def test_visible_records_are_unchanged(self):
        """記録のカードがすべて場にあれば、書き出しと同じ値（v0.447 までと同じ）。"""
        state = T100.opponent_turn(T100.mon(T100.SMEARGLE, (W, W)), T100.mon(H.RATTATA, (G,)))
        for viewer in VIEWERS:
            self.assertEqual(observe(state, viewer)["turn_history"], state_to_dict(state, 26)["turn_history"])

    def test_audit_finds_both_kinds(self):
        """直す前の形なら、監査が見つける（使ったワザの ``card`` と、v0.448 で加えた場の ``cards``）。"""
        state = pilfered()
        card = next(r.card for r in state.turn_history if type(r).__name__ == "TurnAttack")
        with mock.patch.object(observation, "_seen_record", lambda state, record, viewer: record):
            self.assertEqual([str(card) in p for p in observation_problems(state)], [True] * 3)
            state.turn_history = tuple(r for r in state.turn_history if type(r).__name__ == "TurnField")
            self.assertEqual(observation_problems(state), [])
            state.turn_history = (T100.dataclasses.replace(state.turn_history[0], cards=(card,)),)
            self.assertEqual([str(card) in p for p in observation_problems(state)], [True] * 3)
        self.assertEqual(observation_problems(state), [])


if __name__ == "__main__":
    unittest.main()
