"""v0.399（docs/evolution-song-stage2-v0.399.md）: 相手の番に相手の「しんかのうた」（やさしいプクリン neo4-090）で 1 進化したポケモンを、次の自分の番に 2 進化させられる
（状態の検査が、相手の番の 1 進化を数えず、対戦を続けられなくしていたのを直す）。"""

from __future__ import annotations

import functools
import unittest

from kyuura_engine import EvolvePokemon, UseAttack, check_invariants
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

JIGGLYPUFF, WIGGLYTUFF = "PMCG2-035", "neo4-090"
MACHOP, MACHOKE, MACHAMP = "neo4-069", "neo4-074", "neo4-077"  # ワンリキー・やさしいゴーリキー・やさしいカイリキー


@functools.lru_cache(maxsize=None)
def evolved():
    """3 番の「しんかのうた」で、相手（プレイヤー 1）のワンリキーがゴーリキーに進化し、4 番（プレイヤー 1 の番）になった状態。"""
    g = Game((deck({JIGGLYPUFF: 4, WIGGLYTUFF: 4}), deck({MACHOP: 4, MACHOKE: 4, MACHAMP: 4})), ((JIGGLYPUFF, WIGGLYTUFF, H.WATER), (MACHOP, MACHAMP)))
    g.place(0, JIGGLYPUFF).place(1, MACHOP).start().attach(0).end(2).evolve(0, WIGGLYTUFF).do(UseAttack(0, 0))
    while g.state.decision is not None and g.state.turn_number == 3:
        d = g.state.decision
        g.answer(d.options[:d.max_choices])
    return g.state


class SongThenStage2Test(unittest.TestCase):
    def test_stage_2_on_the_next_turn(self):
        state = evolved()
        pokemon = state.players[1].active
        self.assertEqual((state.turn_number, state.current_player, state.card_def(pokemon.card).id, pokemon.evolved_turn), (4, 1, MACHOKE, 3))
        g = Game.__new__(Game)
        g.state = state
        g.do(EvolvePokemon(1, g.uid(1, MACHAMP), pokemon.pokemon_id))
        done = g.active(1)
        self.assertEqual((g.state.card_def(done.card).id, len(done.evolution_stack), done.evolved_turn), (MACHAMP, 2, 4))
        self.assertEqual(check_invariants(g.state), [])
        g.answer_all().end(2)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state), check_invariants(g.state)), ([], [], [], []))

    def test_the_check_is_not_loosened(self):
        """1 進化が相手のワザの効果でなければ、今までどおり問題として見つける。"""
        g = Game.__new__(Game)
        g.state = evolved()
        g.do(EvolvePokemon(1, g.uid(1, MACHAMP), g.active(1).pokemon_id))
        for label, change in (("no_effect", lambda log: log[position(log, kind="evolve", to_card_id=MACHOKE)].pop("effect")),
                              ("other_attack", lambda log: log[position(log, kind="evolve", to_card_id=MACHOKE)].update(effect=f"{WIGGLYTUFF}#1"))):
            with self.subTest(label=label):
                self.assertTrue(any("1 進化できる持ち主の番がない" in p for p in check_invariants(rewritten(g.state, change))))


if __name__ == "__main__":
    unittest.main()
