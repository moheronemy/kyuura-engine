"""v0.481（docs/audit-gaps-v0.481.md）: 特殊能力のダメージで「かげぶんしん」の効果が消えたとき、監査が、ダメージを受けたポケモンを記録の ``target_pokemon_id`` で確かめる（エンジンの処理は正しい）。
［わんぱくパンチ］（全デッキの対戦で出た）と、同じ形の記録を残す［かんでん］・［ファイナルビーム］。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack, UsePokemonPower
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

TR = "CS-KYUURA-PLAY-TR148@1"
HD, G, W, L = H.CoinSide.HEADS, H.GRASS, H.WATER, H.LIGHTNING
SCYTHER, ELEKID = "PMCG5-016", "neo1-044"  # R団のストライク（「かげぶんしん」）・エレキッド（［わんぱくパンチ］）
MAREEP, D_FLAAFFY, D_AMPHAROS = "neo1-038", "neo4-044", "neo4-046"  # わるいデンリュウ（［かんでん］）
MAGIKARP, D_GYARADOS = "PMCG4-020", "PMCG4-025"  # わるいギャラドス（［ファイナルビーム］）


class ShadowImagesRemovedByPowerDamageTest(unittest.TestCase):
    def guarded(self, theirs, hand):
        """プレイヤー 0 のストライクが、最初の番に「かげぶんしん」を使った局。"""
        g = Game((deck({SCYTHER: 4, G: 40}), deck(theirs)), ((SCYTHER, G, G, G), hand), conventions=TR)
        g.place(0, SCYTHER).place(1, hand[0]).start().attach(0, G)
        g.state = H.with_coin_results(g.state, HD)  # エレキッド（ベイビィポケモン）が相手のときのコイン
        return g.do(UseAttack(0, 0))

    def check(self, state, kind):
        """``kind`` のダメージのすぐあとに「かげぶんしん」が消える。監査は指摘せず、受けたポケモンを書きかえると見つける。"""
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))
        at = position(state.log, kind="persistent_effect_removed", reason="damaged")
        cause, removed = state.log[at - 1], state.log[at]
        self.assertEqual((cause["kind"], cause["target_pokemon_id"], removed["persistent_effect"]), (kind, removed["pokemon_id"], "tails_damage_guard"))
        self.assertNotEqual(cause["pokemon_id"], removed["pokemon_id"])

        def flagged(change):
            return [p for p in log_problems(rewritten(state, change)) if "ダメージのすぐあとのかげぶんしんではない" in p]

        self.assertTrue(flagged(lambda log: log[at - 1].update(target_pokemon_id=cause["pokemon_id"])))
        self.assertTrue(flagged(lambda log: log[at].update(pokemon_id=cause["pokemon_id"])))

    def test_playful_punch(self):
        g = self.guarded({ELEKID: 4}, (ELEKID,))
        g.state = H.with_coin_results(g.state, HD)
        self.check(g.do(UsePokemonPower(1, g.active(1).pokemon_id, 0)).state, "power_damage")

    def test_conductivity(self):
        g = self.guarded({MAREEP: 4, D_FLAAFFY: 4, D_AMPHAROS: 4}, (MAREEP, D_FLAAFFY, D_AMPHAROS))
        g.end(2).evolve(1, D_FLAAFFY).end(2).evolve(1, D_AMPHAROS).end().attach(0, G)
        self.check(g.state, "conductivity")

    def test_final_beam(self):
        g = self.guarded({MAGIKARP: 4, D_GYARADOS: 4}, (MAGIKARP, D_GYARADOS, W))
        g.attach(1, W).end().attach(0, G).end().evolve(1, D_GYARADOS).end().attach(0, G)
        g.state = H.with_coin_results(g.state, HD)
        self.check(g.do(UseAttack(0, 1)).answer_all().state, "knock_out_power_damage")


if __name__ == "__main__":
    unittest.main()
