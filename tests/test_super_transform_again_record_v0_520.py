"""v0.520（docs/super-transform-again-record-v0.520.md）: ［すごいへんしん］で、すでに姿を写しているメタモンをもう一度選んだときも、続行規約の記録を 1 回ごとに書く。"""

import unittest

from kyuura_engine import EndTurn, UsePokemonPower, apply_command, check_invariants
from tests import helpers as H
from tests import test_play_convention_tr93_v0_387 as T93
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

SUPER, CLASSIC, HD, W = T93.SUPER, T93.CLASSIC, T93.HD, T93.W


def noted(state):
    return [e["pokemon_id"] for e in state.log if e["kind"] == "convention_applied" and e["code"] == T93.SV3]


class ChosenAgainTest(unittest.TestCase):
    def test_recorded_every_time(self):
        for source in (SUPER, CLASSIC):
            with self.subTest(source=source):
                done = T93.choose(T93.choosing(tr(149), bench=source))
                for times in (1, 2, 3):
                    pid = done.players[0].active.pokemon_id
                    self.assertEqual(noted(done), [pid] * times)
                    self.assertEqual((s2a_problems(done), observation_problems(done), check_invariants(done)), ([], [], []))
                    later = apply_command(apply_command(done, EndTurn(0)), EndTurn(1))
                    self.assertEqual(noted(later), [pid] * times)  # 選び直さなければ、ふえない
                    done = T93.choose(apply_command(H.with_coin_results(later, HD), UsePokemonPower(0, pid, 0, card=later.players[0].active.card)))

    def test_log_audit_from_the_start(self):
        g = Game((deck({SUPER: 4, W: 12}), deck({H.CHANSEY: 4, H.RATTATA: 4})), ((SUPER, SUPER, W), (H.CHANSEY, H.RATTATA)), conventions="CS-KYUURA-PLAY-TR149@1")
        g.place(0, SUPER, (SUPER,)).place(1, H.CHANSEY, (H.RATTATA,)).start()
        for _ in range(2):
            g.state = H.with_coin_results(g.state, HD)
            g.do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).answer((g.state.players[0].bench[0].pokemon_id,)).end(2)
        self.assertEqual(len(noted(g.state)), 2)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))
        last = position(g.state.log, kind="convention_applied")
        self.assertNotEqual(s2a_problems(rewritten(g.state, lambda log: log.pop(last))), [])


if __name__ == "__main__":
    unittest.main()
