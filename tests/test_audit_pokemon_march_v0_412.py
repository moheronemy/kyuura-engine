"""v0.412（docs/audit-pokemon-march-v0.412.md）: ポケモンマーチ（neo1-076）でベイビィポケモンをベンチに出した局を、監査が誤って指摘していたのを直す（エンジンの処理は正しい）。"""

from __future__ import annotations

import unittest

from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

MARCH, PICHU, RAICHU = "neo1-076", "neo1-042", "PMCG1-038"
WORD = "ポケモンマーチでベンチに出したカード"


def played(wanted):
    """1 番にポケモンマーチを使い、おたがいに山札の ``wanted`` を出す（なければ選ばない）。"""
    g = Game((deck({H.CHANSEY: 4, PICHU: 4, H.RATTATA: 4, MARCH: 4}), deck({H.CHANSEY: 4, PICHU: 4, H.RATTATA: 4, RAICHU: 4})), ((H.CHANSEY, MARCH), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR107@1")
    g.place(0, H.CHANSEY).place(1, H.CHANSEY).start().trainer(0, MARCH)
    while g.state.decision is not None:
        g.answer([next(uid for uid in g.state.decision.options if g.state.cards[uid].card_id == wanted)])
    return g.end().state


class PokemonMarchAuditTest(unittest.TestCase):
    def test_baby_and_basic(self):
        for wanted in (PICHU, H.RATTATA):
            with self.subTest(wanted=wanted):
                done = played(wanted)
                self.assertEqual([done.cards[e["card"]].card_id for e in done.log if e["kind"] == "trainer_bench_from_deck"], [wanted, wanted])
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_other_cards_are_still_found(self):
        """進化カード（ライチュウ）に書きかえると、今までどおり見つける。"""
        done = played(PICHU)
        evolved = next(uid for uid, card in done.cards.items() if card.owner == 1 and card.card_id == RAICHU and uid in done.players[1].deck)
        self.assertTrue([p for p in log_problems(rewritten(done, lambda log: log[position(log, kind="trainer_bench_from_deck", player=1)].update(card=evolved))) if WORD in p])


if __name__ == "__main__":
    unittest.main()
