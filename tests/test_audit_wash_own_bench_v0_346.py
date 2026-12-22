"""v0.346（docs/audit-wash-own-bench-v0.346.md）: ログの監査で、「あらいながす」が自分の控えポケモンのエネルギーカードをトラッシュすることを受け入れる。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL = CoinSide.HEADS, CoinSide.TAILS
SET = "CS-KYUURA-PLAY-TR59@1"
from kyuura_engine import AttachEnergy


EEVEE, VAPOREON = "PMCG2-037", "neo4-034"  # イーブイ・やさしいシャワーズ（0: あらいながす）


class WashOwnBenchTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change, word):
        """``change`` でログを書きかえると、``word`` を含む指摘が出る。"""
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if word in p])

    def game(self):
        g = Game((deck({EEVEE: 4, VAPOREON: 4, H.RATTATA: 4}), deck({H.CHANSEY: 4})), ((EEVEE, VAPOREON, H.RATTATA, H.WATER, H.WATER, H.WATER), (H.CHANSEY,)), conventions=SET)
        g.place(0, EEVEE, (H.RATTATA,)).place(1, H.CHANSEY).start()
        for _ in range(2):
            g.do(AttachEnergy(0, g.uid(0, H.WATER), g.state.players[0].bench[0].card)).end(2)
        g.evolve(0, VAPOREON).attach(0)
        g.state = H.with_coin_results(g.state, HD)
        return g.do(UseAttack(0, 0)).answer_all().end().state

    def test_own_bench_energy_is_accepted(self):
        done = self.game()
        self.assertEqual([e["player"] for e in done.log if e["kind"] == "discard_attached_energy"], [0, 0])
        self.assertEqual(done.players[0].bench[0].energy, [])
        self.clean(done)

    def test_tampering_is_reported(self):
        done = self.game()
        word = "エネルギーのトラッシュ"
        self.found(done, lambda log: log[position(log, kind="discard_attached_energy")].update(player=1), word)
        self.found(done, lambda log: log[position(log, kind="discard_attached_energy")].update(energy=0), word)
        active = done.players[0].active.pokemon_id
        self.found(done, lambda log: log[position(log, kind="discard_attached_energy")].update(pokemon_id=active), "選んだ自分の控え 1 匹ではない")


if __name__ == "__main__":
    unittest.main()
