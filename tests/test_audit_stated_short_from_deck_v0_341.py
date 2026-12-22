"""v0.341（docs/audit-stated-short-from-deck-v0.341.md）: ログの監査で、山札の基本エネルギーカードが足りず、続行規約であるだけを処理した「てじな」「はらだいこ」を受け入れる。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL = CoinSide.HEADS, CoinSide.TAILS
SET = "CS-KYUURA-PLAY-TR59@1"
from kyuura_engine.cards import load_card_pool


MR_MIME, POLIWHIRL, POLIWAG, P = "PMCG6-046", "neo2-016", "neo2-013", H.PSYCHIC  # ナツメのバリヤード（0: てじな）・ニョロゾ（0: はらだいこ）・ニョロモ


def few_energy(cards):
    """``cards`` の残りを、たねポケモン 4 枚ずつにした 60 枚（基本エネルギーカードが少ない）。"""
    listed = [card for card, count in cards.items() for _ in range(count)]
    names = {load_card_pool().definitions[c].name_ja for c in cards}
    for card, definition in sorted(load_card_pool().definitions.items()):
        if len(listed) >= 60:
            break
        if definition.category == "pokemon" and definition.supported and definition.stage == "basic" and not definition.powers and definition.name_ja not in names \
                and definition.deck_limit is None and definition.deck_group_limit is None:
            names.add(definition.name_ja)
            listed += [card] * min(4, 60 - len(listed))
    return listed


class StatedShortFromDeckTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change, word):
        """``change`` でログを書きかえると、``word`` を含む指摘が出る。"""
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if word in p])

    def trick(self):
        """てじな: 手札から 3 枚をもどすが、山札の基本エネルギーカードは 2 枚だけ。"""
        g = Game((few_energy({MR_MIME: 4, P: 4}), deck({H.CHANSEY: 4})), ((MR_MIME, P), (H.CHANSEY,)), conventions=SET)
        g.place(0, MR_MIME).place(1, H.CHANSEY).start().attach(0, P).do(UseAttack(0, 0))
        others = [u for u in g.state.decision.options if g.state.cards[u].card_id != P]
        return g.answer(others[:3]).answer_all().end().state

    def drum(self):
        """はらだいこ: 2 枚つけるが、山札の基本エネルギーカードは 1 枚だけ。"""
        g = Game((few_energy({POLIWAG: 4, POLIWHIRL: 4, P: 2}), deck({H.CHANSEY: 4})), ((POLIWAG, POLIWHIRL, P), (H.CHANSEY,)), conventions=SET)
        g.place(0, POLIWAG).place(1, H.CHANSEY).start().attach(0, P).end(2).evolve(0, POLIWHIRL)
        return g.do(UseAttack(0, 0)).answer_all().end().state

    def record(self, state):
        (e,) = [e for e in state.log if e["kind"] == "convention_applied" and e["convention"] == "PC-STATED-CARDS-SHORT"]
        return e["required"], e["available"], e["processed"]

    def test_short_deck_is_accepted(self):
        for build, numbers in ((self.trick, (3, 2, 2)), (self.drum, (2, 1, 1))):
            with self.subTest(build=build.__name__):
                done = build()
                self.assertEqual(self.record(done), numbers)
                self.clean(done)

    def test_without_the_record_it_is_reported(self):
        for build, word in ((self.trick, "てじなで、"), (self.drum, "枚（つけないならそのログ）ではない")):
            self.found(build(), lambda log: log.pop(position(log, convention="PC-STATED-CARDS-SHORT")), word)

    def test_fewer_than_the_record_is_reported(self):
        self.found(self.trick(), lambda log: log.pop(position(log, kind="reveal_from_deck")), "てじなで、")
        self.found(self.drum(), lambda log: log[position(log, convention="PC-STATED-CARDS-SHORT")].update(available=0, processed=0), "枚（つけないならそのログ）ではない")


if __name__ == "__main__":
    unittest.main()
