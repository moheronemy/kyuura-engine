"""v0.464（docs/audit-gaps-v0.464.md）: 0.462.0 の全デッキの対戦で、監査が誤って指摘した場面を直す（エンジンの処理は正しい）。でこぼこジムのベイビィポケモンと、そこから進化した
たねポケモン、［おくりもの］で手札に加えた「ポケモンのどうぐ」、手順 4 のコインの前にある宣言の時点の記録。"""

from __future__ import annotations

import unittest

from kyuura_engine import Retreat, UseAttack
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

TR = "CS-KYUURA-PLAY-TR139@1"
HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS
FIRE, FIGHTING, LIGHTNING = "PMCG1-098", "PMCG1-102", "PMCG1-100"
MAGBY, BROKEN_GROUND, BALLOON_BERRY = "NIP1X-002", "neo4-110", "neo3-055"


class AuditCase(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change):
        """記録を書きかえたら見つける。"""
        self.assertNotEqual(log_problems(rewritten(state, change)), [])


class BrokenGroundTest(AuditCase):
    def play(self, evolve):
        """でこぼこジムがあるときの、ブビィ（にげる 0）か、ブビィから進化したブーバー（にげる 2）の「にげる」。"""
        g = Game((deck({MAGBY: 4, H.CHANSEY: 4, H.MAGMAR: 4}), deck({H.CHANSEY: 4, BROKEN_GROUND: 4})), ((MAGBY, H.CHANSEY, H.MAGMAR, H.WATER, H.WATER), (H.CHANSEY, BROKEN_GROUND)),
                 conventions=TR)
        g.place(0, MAGBY, (H.CHANSEY,)).place(1, H.CHANSEY).start().attach(0).end().trainer(1, BROKEN_GROUND).end()
        if evolve:
            g.evolve(0, H.MAGMAR).attach(0)
        active = g.active(0)
        return g.do(Retreat(0, tuple(active.energy), g.state.players[0].bench[0].card)).state

    def test_baby_pokemon_pays_one_more(self):
        done = self.play(False)
        at = position(done.log, kind="retreat")
        self.assertEqual((len(done.log[at]["discarded"]), len(done.log[at]["retreat_cost_stadium"])), (1, 1))
        self.clean(done)
        self.found(done, lambda log: log[at].pop("retreat_cost_stadium"))

    def test_basic_evolved_from_baby_pays_the_printed_cost(self):
        """対戦で出た場面。"""
        done = self.play(True)
        at = position(done.log, kind="retreat")
        self.assertEqual((len(done.log[at]["discarded"]), "retreat_cost_stadium" in done.log[at]), (2, False))
        self.clean(done)
        stadium = next(e["card"] for e in done.log if e["kind"] == "stadium_placed")
        self.found(done, lambda log: log[at].update(retreat_cost_stadium=((stadium, 1),)))


class GiftTest(AuditCase):
    def test_a_tool_card_is_taken(self):
        """対戦で出た場面: ［おくりもの］で、どちらのプレイヤーも山札の「ふうせんのみ」を手札に加える。"""
        g = Game((deck({H.TOGEPI_NEO1: 4, H.LIGHT_TOGETIC: 4, BALLOON_BERRY: 4}), deck({H.CHANSEY: 4, BALLOON_BERRY: 4})), ((H.TOGEPI_NEO1, H.LIGHT_TOGETIC), (H.CHANSEY,)), conventions=TR)
        done = g.place(0, H.TOGEPI_NEO1).place(1, H.CHANSEY).start().end(2).evolve(0, H.LIGHT_TOGETIC).answer_all().state
        shown = [e for e in done.log if e["kind"] == "reveal_from_deck"]
        self.assertEqual([(e["player"], done.cards[e["card"]].card_id) for e in shown], [(0, BALLOON_BERRY), (1, BALLOON_BERRY)])
        self.clean(done)
        at = position(done.log, kind="reveal_from_deck")
        water = next(u for u in done.players[1].deck if done.cards[u].card_id == H.WATER)
        self.found(done, lambda log: log[at].update(card=water))


class CheckCoinTest(AuditCase):
    """「すなかけ」を受けたポケモンのワザ。宣言の時点の記録は、手順 4 のコインの前にある。"""

    def sanded(self, cards, hand, start, bench=()):
        """プレイヤー 1 の「すなかけ」のあとの、プレイヤー 0 の番まで進める前の局。"""
        g = Game((deck(cards), deck({H.SANDSHREW: 4, H.FARFETCHD: 4, FIGHTING: 20})), (hand, (H.SANDSHREW, FIGHTING, *bench)), conventions=TR)
        return g.place(0, start).place(1, H.SANDSHREW, bench).start()

    def check(self, state, before):
        at = position(state.log, kind="coin_flip", source="attack_check")
        self.assertEqual([e["kind"] for e in state.log[at - 2:at]], ["attack", before])
        self.clean(state)

        def missing(log):  # コインと結果がない記録なら見つける
            del log[at:at + 2]
        self.found(state, missing)

    def test_attack_usable_once(self):
        """対戦で出た場面: カモネギの「ネギでたたく」（ひっさつばりも同じ）。"""
        for side in (HD, TL):
            with self.subTest(side=side):
                g = self.sanded({H.FARFETCHD: 4}, (H.FARFETCHD, H.WATER), H.FARFETCHD)
                g.attach(0).end().attach(1, FIGHTING).do(UseAttack(1, 0))
                g.state = H.with_coin_results(g.state, side, HD)
                self.check(g.do(UseAttack(0, 0)).answer_all().state, "once_attack_recorded")

    def test_copied_attack_usable_once(self):
        """メタモンの［へんしん］で、カモネギの「ネギでたたく」を使う（続行規約の記録）。"""
        g = self.sanded({H.DITTO: 4, H.GUST: 4}, (H.DITTO, H.GUST, H.WATER), H.DITTO, (H.FARFETCHD,))
        g.attach(0).end().attach(1, FIGHTING).do(UseAttack(1, 0)).trainer(0, H.GUST).answer_all()
        g.state = H.with_coin_results(g.state, HD, HD)
        self.check(g.do(UseAttack(0, 0)).answer_all().state, "convention_applied")

    def test_power_used_with_the_attack(self):
        """ランターンの［すいりょくはつでん］を、「まぶしいひかり」といっしょに使う。"""
        g = self.sanded({H.CHINCHOU_NEO1: 4, H.LANTURN_NEO1: 4, LIGHTNING: 20}, (H.CHINCHOU_NEO1, H.LANTURN_NEO1, LIGHTNING, LIGHTNING, H.WATER), H.CHINCHOU_NEO1)
        g.attach(0, LIGHTNING).end(2).evolve(0, H.LANTURN_NEO1).attach(0, LIGHTNING).end().attach(1, FIGHTING).end().attach(0).end().do(UseAttack(1, 0))
        g.state = H.with_coin_results(g.state, HD, TL)
        self.check(g.do(UseAttack(0, 0, attack_power=True)).answer_all().state, "attack_power")


if __name__ == "__main__":
    unittest.main()
