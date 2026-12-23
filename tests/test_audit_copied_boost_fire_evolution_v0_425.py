"""v0.425（docs/audit-gaps-v0.425.md）: 0.424.0 の全デッキの対戦で、監査が誤って指摘した 3 つの場面を直す（エンジンの処理は正しい）。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack, UsePokemonPower
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

W, HD, TL, TR = H.WATER, H.CoinSide.HEADS, H.CoinSide.TAILS, "CS-KYUURA-PLAY-TR117@1"
SUPER, ENTEI, SMEARGLE, RATTATA, LARVITAR, PUPITAR, TYRANITAR = "ES2-032", "PF3-005", "neo2-052", "PMCG5-056", "neo4-073", "neo4-076", "neo4-079"


class AuditGapsTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def coins(self, g, *sides):
        g.state = H.with_coin_results(g.state, *sides)
        return g

    def test_mega_flame_by_super_transform(self):
        """［すごいへんしん］でエンテイの姿のメタモンが、「うら」2 枚の「メガフレイム」で「水」のカードをトラッシュする（どの色としても扱う規約）。"""
        g = Game((deck({SUPER: 4, W: 20}), deck({ENTEI: 4})), ((SUPER, W, W, W), (ENTEI,)), conventions=TR)
        g.place(0, SUPER).place(1, ENTEI).start().attach(0).end(2).attach(0).end(2).attach(0)
        self.coins(g, HD).do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).answer((g.active(1).pokemon_id,))
        done = self.coins(g, TL, TL).do(UseAttack(0, 0)).answer_all().end().state
        self.assertEqual(sum(e["kind"] == "discard_energy" for e in done.log), 2)
        self.clean(done)
        bad = rewritten(done, lambda log: log.pop(position(log, kind="convention_applied", element="discard_own_energy")))
        self.assertTrue([p for p in log_problems(bad) if "「うら」の数ぶん" in p])  # 規約の記録がなければ、今までどおり見つける

    def test_sketched_focus_energy(self):
        """ドーブルが「スケッチ」で「きあいだめ」を写し、次の自分の番に「でんこうせっか」を写すと 2 倍になる。"""
        g = Game((deck({SMEARGLE: 4}), deck({RATTATA: 4})), ((SMEARGLE, W, W), (RATTATA, W, W)), conventions=TR)
        g.place(0, SMEARGLE).place(1, RATTATA).start().attach(0).end().attach(1).end().attach(0).end().attach(1).do(UseAttack(1, 0)).do(UseAttack(0, 0))
        self.coins(g, TL).do(UseAttack(1, 1))
        done = self.coins(g, TL).do(UseAttack(0, 0)).end().state
        self.assertEqual([(e["amount"], e.get("damage_multiplied") is not None) for e in done.log if e["kind"] == "damage"], [(20, True), (20, True)])
        self.clean(done)
        at = max(i for i, e in enumerate(done.log) if e["kind"] == "damage")
        self.assertTrue([p for p in log_problems(rewritten(done, lambda log: log[at].pop("damage_multiplied"))) if "2 段階" in p])

    def test_explosive_evolution_without_a_card(self):
        """わるいサナギラスの「ばくれつしんか」の「おもて」で、山札にわるいバンギラスがない・ある。"""
        for tyranitar in (0, 4):
            with self.subTest(tyranitar=tyranitar):
                g = Game((deck({LARVITAR: 4, PUPITAR: 4, TYRANITAR: tyranitar}), deck({H.CHANSEY: 4})), ((LARVITAR, PUPITAR, W, W, W), (H.CHANSEY,)), conventions=TR)
                g.place(0, LARVITAR).place(1, H.CHANSEY).start().attach(0).end(2).evolve(0, PUPITAR).attach(0).end(2).attach(0)
                done = self.coins(g, HD).do(UseAttack(0, 1)).answer_all().end().state
                self.assertEqual(sum(e["kind"] == "evolve_from_deck_none" for e in done.log), int(tyranitar == 0))
                self.clean(done)
                if not tyranitar:
                    bad = rewritten(done, lambda log: log[position(log, kind="evolve_from_deck_none")].update(effect=f"{PUPITAR}#0"))
                    self.assertTrue([p for p in log_problems(bad) if "山札から進化させるワザの処理の中にない" in p])


if __name__ == "__main__":
    unittest.main()
