"""v0.469（docs/audit-gaps-v0.469.md）: 0.468.0 の全デッキの対戦で、監査が誤って指摘した場面を直す（エンジンの処理は正しい）。「どくをだす」のダメージを与えるポケモン、うらのカードの上からもう一度使った
「フラッシュ」、コインで写すワザ（「ゆびをふる」）自身のコイン。"""

from __future__ import annotations

import unittest

from kyuura_engine import EvolvePokemon, ResolveDecision, UseAttack
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

TR = "CS-KYUURA-PLAY-TR142@1"
HD, TL, W, G, F = H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.GRASS, H.FIGHTING
WEEDLE, KAKUNA, BARRIER_DRATINI = "ES1-004", "neo2-007", "PMCG5-063"  # コクーンの「どくをだす」・エリカのミニリュウの［ふしぎなバリアー］
FLASH, RECYCLE = "ES2-035", "GD4-025"
TOGEPI, PHANPY, SHUCKLE, TENTACOOL, TENTACRUEL = "PR1-065", "neo1-053", "neo3-040", "PMCG3-011", "SI-016"


class AuditCase(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change):
        """記録を書きかえたら見つける。"""
        self.assertNotEqual(log_problems(rewritten(state, change)), [])


class SecretePoisonTest(AuditCase):
    def test_damage_is_dealt_by_the_pokemon_with_the_effect(self):
        """対戦で出た場面: 「たねポケモン」のワザを受けたコクーンの「どくをだす」のダメージ。与えるのは進化ポケモンなので、控えの［ふしぎなバリアー］は当てはまらない。"""
        g = Game((deck({WEEDLE: 4, KAKUNA: 4, G: 20}), deck({H.CHANSEY: 4, BARRIER_DRATINI: 4, H.RATTATA: 4, W: 40})), ((WEEDLE, KAKUNA, G, G), (H.RATTATA, BARRIER_DRATINI, W)), conventions=TR)
        g.place(0, WEEDLE).place(1, H.RATTATA, (BARRIER_DRATINI,)).start().attach(0, G).end().attach(1, W).end().evolve(0, KAKUNA).attach(0, G).do(UseAttack(0, 0)).do(UseAttack(1, 0))
        done = g.answer_all().state
        at = position(done.log, kind="damage", secrete_poison=True)
        self.assertEqual((done.log[at]["amount"], done.players[1].bench[0].damage), (10, 10))
        self.clean(done)
        self.found(done, lambda log: log[at].update(steps=(*log[at]["steps"], ("8 エリカのミニリュウ［ふしぎなバリアー］", 10))))


class FlashAgainTest(AuditCase):
    def game(self, again):
        g = Game((deck({H.CHANSEY: 4, FLASH: 4}), deck({H.CHANSEY: 4, H.BILL: 4, RECYCLE: 4})), ((H.CHANSEY, FLASH, FLASH), (H.CHANSEY, H.BILL, RECYCLE)), conventions=TR)
        g.place(0, H.CHANSEY).place(1, H.CHANSEY).start()

        def flash():
            g.trainer(0, FLASH)
            while g.state.decision is not None:
                g.answer(g.state.decision.options)

        flash()
        g.end().trainer(1, H.BILL)
        g.state = H.with_coin_results(g.state, HD)
        g.trainer(1, RECYCLE)
        g.answer_all().end()
        if again:
            flash()
        return g.end().end(2).state

    def test_a_covered_deck_is_turned_face_up_again(self):
        """対戦で出た場面: 「リサイクル」でうらのカードを置いた山札を、もう一度「フラッシュ」で並べておもてにする。"""
        for again in (True, False):
            with self.subTest(again=again):
                done = self.game(again)
                self.assertEqual(len([e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == "PC-CARD-PLACED-FACE-DOWN-ON-FACE-UP-DECK"]), 1)
                self.clean(done)
                at = position(done.log, kind="face_up_deck_top")
                self.found(done, lambda log: log[at].update(face_up_count=99))


class MetronomeCoinTest(AuditCase):
    """トゲピーの「ゆびをふる」（コインの「おもて」で相手のワザを写す）。そのコインは、写したワザのコインではない。"""

    def copy(self, index, *sides, cards=None, evolved=None, energy=W, ends=2):
        basic = cards
        g = Game((deck({TOGEPI: 4, energy: 40}), deck({basic: 4, **({evolved: 4} if evolved else {})})), ((TOGEPI, energy, energy), (basic, *([evolved] if evolved else []))), conventions=TR)
        g.place(0, TOGEPI).place(1, basic).start().attach(0, energy).end().end()
        g.attach(0, energy).end()
        if evolved:
            g.do(EvolvePokemon(1, g.uid(1, evolved), g.active(1).pokemon_id))
        g.end()
        g.state = H.with_coin_results(g.state, HD, *sides)
        g.do(UseAttack(0, 1))
        d = g.state.decision
        g.do(ResolveDecision(d.player, d.id, (d.options[index],)))
        return g.answer_all().end(ends).state

    def test_attack_with_coins_for_water_energy(self):
        """対戦で出た場面: 「しょくしゅをつかう」。"""
        for sides, cards in (((HD, TL), 2), ((TL, TL), 0)):
            with self.subTest(sides=sides):
                done = self.copy(0, *sides, cards=TENTACOOL, evolved=TENTACRUEL)
                at = position(done.log, kind="copy_attack")
                self.assertEqual([len(e["cards"]) for e in done.log[at:] if e["kind"] == "draw" and e["player"] == 0][0], cards)
                self.clean(done)
                self.found(done, lambda log: log.pop(position(log, kind="coin_flip", effect=f"{TENTACRUEL}#0")))

    def test_attack_without_any_coin(self):
        """水エネルギーがなければ、写した「しょくしゅをつかう」はコインを投げない。"""
        self.clean(self.copy(0, cards=TENTACOOL, evolved=TENTACRUEL, energy=G))

    def test_endure(self):
        """規則の見直しで見つけた場面: 「こらえる」。"""
        for side in (HD, TL):
            with self.subTest(side=side):
                done = self.copy(1, side, cards=PHANPY)
                self.assertEqual(any(e["kind"] == "persistent_effect_added" and e["effect"] == f"{PHANPY}#1" for e in done.log), side is HD)
                self.clean(done)

    def test_toxic_saliva(self):
        for side in (HD, TL):
            with self.subTest(side=side):
                done = self.copy(0, side, cards=SHUCKLE, ends=0)
                self.assertEqual(any(e["kind"] == "special_condition" for e in done.log), side is HD)
                self.clean(done)
        done = self.copy(0, HD, cards=SHUCKLE, ends=0)
        self.found(done, lambda log: log.pop(position(log, kind="coin_flip", effect=f"{SHUCKLE}#0")))


if __name__ == "__main__":
    unittest.main()
