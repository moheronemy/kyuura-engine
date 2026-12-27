"""v0.527（docs/permitted-evolution-next-turn-v0.527.md）: 「サカキ」で、場に出した番に進化したポケモンは、次の自分の番にもう一度進化できる。"""

import unittest

from kyuura_engine import EvolvePokemon, IllegalActionError, check_invariants
from tests import helpers as H
from tests.audit_games import Game, deck
from tests.log_audit import log_problems, observation_problems, s2a_problems
from kyuura_engine import PlayBasicToBench

NIDORAN, NIDORINO, NIDOKING, GIOVANNI = "PMCG6-004", "PMCG6-013", "PMCG6-021", "PMCG6-095"


class PermittedEvolutionTest(unittest.TestCase):
    def game(self):
        g = Game((deck({H.CHANSEY: 4, NIDORAN: 4, NIDORINO: 4, NIDOKING: 4, GIOVANNI: 4}), deck({H.CHANSEY: 4})),
                 ((H.CHANSEY, NIDORAN, NIDORINO, NIDOKING, GIOVANNI), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR150@1")
        return g.place(0, H.CHANSEY).place(1, H.CHANSEY).start().end(2)

    def bench(self, g):
        return g.state.players[0].bench[0]

    def test_evolves_again_in_the_next_own_turn(self):
        g = self.game()
        g.do(PlayBasicToBench(0, g.uid(0, NIDORAN))).trainer(0, GIOVANNI)
        while g.state.decision is not None:
            g.answer((self.bench(g).pokemon_id,))
        g.do(EvolvePokemon(0, g.uid(0, NIDORINO), self.bench(g).pokemon_id)).end(2)
        g.do(EvolvePokemon(0, g.uid(0, NIDOKING), self.bench(g).pokemon_id))
        self.assertEqual((g.state.cards[self.bench(g).card].card_id, check_invariants(g.state)), (NIDOKING, []))
        g.end(2)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))

    def test_without_the_permission(self):
        g = self.game()
        g.do(PlayBasicToBench(0, g.uid(0, NIDORAN)))
        with self.assertRaises(IllegalActionError):
            g.do(EvolvePokemon(0, g.uid(0, NIDORINO), self.bench(g).pokemon_id))
        # 許可のない重なりの記録は、今までどおり状態の確かめが見つける
        g.end(2).do(EvolvePokemon(0, g.uid(0, NIDORINO), self.bench(g).pokemon_id))
        with self.assertRaises(IllegalActionError):
            g.do(EvolvePokemon(0, g.uid(0, NIDOKING), self.bench(g).pokemon_id))


if __name__ == "__main__":
    unittest.main()
