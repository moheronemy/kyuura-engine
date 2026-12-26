"""v0.511（docs/audit-sweep-v0.511.md）: 登録済みの全カードでの無作為の調べで、監査が誤って指摘した場面を直す（エンジンの処理は正しい）。代表の場面と、書きかえた記録を見つけること。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

TR = "CS-KYUURA-PLAY-TR149@1"
HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS
MAGBY = "neo1-022"
TRADER, SURGE, PERFUME = "QSG-053", "GD3-021", "GD4-018"
CHAOS, FOSSIL, WAVE, QUIZ, EGG, EXPERIMENT, SUPER_REMOVAL = "PMCG5-087", "PMCG3-046", "neo4-108", "GD5-016", "neo2-055", "PMCG6-091", "PMCG1-088"
FIRE, FIGHTING, GOOP, MR_MIME = "PMCG1-098", "PMCG1-102", "PMCG4-056", "PMCG2-027"


class AuditCase(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change):
        """記録を書きかえたら見つける。"""
        self.assertNotEqual(log_problems(rewritten(state, change)) + s2a_problems(rewritten(state, change)), [])

    def coins(self, g, *sides):
        g.state = H.with_coin_results(g.state, *sides)
        return g


class BabyInOldTextTest(AuditCase):
    """ネオより前の説明の「たねポケモン」は、ベイビィポケモンのカードもふくむ（GR-2000-P325-PRE-NEO-BABY）。"""

    def test_trader(self):
        g = Game((deck({H.CHANSEY: 4, MAGBY: 4, TRADER: 4}), deck({H.CHANSEY: 4})), ((H.CHANSEY, MAGBY, TRADER), (H.CHANSEY,)), conventions=TR)
        g.place(0, H.CHANSEY).place(1, H.CHANSEY).start().trainer(0, TRADER)
        while g.state.decision is not None:
            d = g.state.decision
            baby = next((o for o in d.options if o in g.state.cards and g.state.cards[o].card_id == MAGBY), None)
            g.answer(None if baby is None else (baby,))
        for kind in ("return_to_deck", "reveal_from_deck"):
            with self.subTest(kind=kind):
                at = position(g.state.log, kind=kind)
                self.assertEqual(g.state.log[at]["card_id"], MAGBY)
                water = next(u for u in g.state.players[0].hand + g.state.players[0].deck if g.state.cards[u].card_id == H.WATER)
                self.found(g.state, lambda log: log[at].update(card=water, card_id=H.WATER))
        self.clean(g.state)

    def test_surge(self):
        g = Game((deck({H.CHANSEY: 4, MAGBY: 4, SURGE: 4}), deck({H.CHANSEY: 4})), ((H.CHANSEY, MAGBY, SURGE), (H.CHANSEY,)), conventions=TR)
        g.place(0, H.CHANSEY).place(1, H.CHANSEY).start().trainer(0, SURGE)
        while g.state.decision is not None:
            baby = next((o for o in g.state.decision.options if o in g.state.cards and g.state.cards[o].card_id == MAGBY), None)
            g.answer(None if baby is None else (baby,))
        self.assertEqual(g.state.cards[g.active(0).card].card_id, MAGBY)
        self.clean(g.state)

    def test_perfume(self):
        g = Game((deck({H.CHANSEY: 4, PERFUME: 4}), deck({H.CHANSEY: 4, MAGBY: 4})), ((H.CHANSEY, PERFUME), (H.CHANSEY, MAGBY)), conventions=TR)
        g.place(0, H.CHANSEY).place(1, H.CHANSEY).start().trainer(0, PERFUME)
        while g.state.decision is not None:
            babies = tuple(o for o in g.state.decision.options if o in g.state.cards and g.state.cards[o].card_id == MAGBY)
            g.answer(babies[:1] or None)
        self.assertEqual([g.state.cards[p.card].card_id for p in g.state.players[1].bench if g.state.cards[p.card].card_id == MAGBY], [MAGBY])
        self.clean(g.state)


class ChaosGymTest(AuditCase):
    """［錯乱ジム］のコインと、相手が借りて使う・使わない答え。"""

    def game(self, card, *hand):
        g = Game((deck({H.CHANSEY: 4, CHAOS: 4, card: 4}), deck({H.CHANSEY: 4})), ((H.CHANSEY, CHAOS, card, *hand), (H.CHANSEY,)), conventions=TR)
        return g.place(0, H.CHANSEY).place(1, H.CHANSEY).start().attach(0).end().attach(1).end().trainer(0, CHAOS)

    def played(self, g, card, accept, *sides):
        """「うら」で使えず、相手が ``accept`` なら借りて使う。``sides`` は、そのあとのコイン。"""
        self.coins(g, TL, *sides).trainer(0, card)
        self.assertEqual(g.state.decision.player, 1)
        return g.answer(g.state.decision.options[:1] if accept else ()).answer_all()

    def answered(self, state, accept):
        self.assertEqual(state.log[position(state.log, kind="chaos_answered")]["accepted"], accept)

    def test_fossil_after_heads(self):
        g = self.game(FOSSIL)
        self.coins(g, HD).trainer(0, FOSSIL)
        at = position(g.state.log, kind="play_trainer_as_pokemon")
        self.assertEqual(g.state.log[at - 1]["kind"], "chaos_check")
        self.clean(g.state)
        self.found(g.state, lambda log: log[at - 1].update(heads=False))

    def test_declined_cards_do_nothing(self):
        for card in (WAVE, QUIZ):
            with self.subTest(card=card):
                g = self.played(self.game(card, H.CHANSEY), card, False).end()
                self.answered(g.state, False)
                self.clean(g.state)

    def test_borrowed_egg(self):
        g = self.played(self.game(EGG), EGG, True, HD)
        self.answered(g.state, True)
        self.assertEqual(g.state.log[position(g.state.log, kind="look_at_deck")]["player"], 1)
        self.clean(g.state)
        at = position(g.state.log, kind="shuffle")
        self.found(g.state, lambda log: log.pop(at))

    def test_borrowed_experiment_locks_the_next_own_turn(self):
        g = self.played(self.game(EXPERIMENT), EXPERIMENT, True, TL)
        self.answered(g.state, True)
        at = position(g.state.log, kind="trainer_lock_added")
        lock = g.state.log[at]
        self.assertEqual((lock["player"], lock["expires_turn"]), (1, lock["turn"] + 1))
        self.clean(g.state)
        self.found(g.state, lambda log: log[at].update(expires_turn=lock["turn"] + 2))

    def test_borrowed_super_removal_with_one_energy(self):
        """1 枚しかついていないので、あるだけはがす（続行規約の記録）。"""
        g = self.played(self.game(SUPER_REMOVAL), SUPER_REMOVAL, True)
        self.answered(g.state, True)
        self.assertEqual([e["player"] for e in g.state.log if e["kind"] == "trainer_discard_energy"], [1, 0])
        self.clean(g.state)
        at = position(g.state.log, kind="convention_applied", convention="PC-STATED-CARDS-SHORT")
        self.found(g.state, lambda log: log[at].update(available=0, processed=0))


class SuppressedPowerTest(AuditCase):
    def test_goop_gas_stops_the_invisible_wall(self):
        """まきちらせ!ベトベトガスのあいだは［なぞのかべ］がはたらかず、30 のダメージを受ける。"""
        g = Game((deck({H.MACHOP: 4, GOOP: 4, FIGHTING: 20}), deck({MR_MIME: 4})), ((H.MACHOP, GOOP, FIGHTING), (MR_MIME,)), conventions=TR)
        g.place(0, H.MACHOP).place(1, MR_MIME).start().attach(0, FIGHTING).trainer(0, GOOP).do(UseAttack(0, 0)).answer_all()
        self.assertGreater(g.state.log[position(g.state.log, kind="damage")]["amount"], 0)
        self.clean(g.state)

    def test_smog_used_again(self):
        """「モクモク」を続けて使うと、前の効果が消えても新しい効果は残る。"""
        g = Game((deck({MAGBY: 4, FIRE: 20}), deck({MR_MIME: 4})), ((MAGBY, FIRE), (MR_MIME,)), conventions=TR)
        g.place(0, MAGBY).place(1, MR_MIME).start().attach(0, FIRE).do(UseAttack(0, 0)).answer_all().end().do(UseAttack(0, 0)).answer_all().end().do(UseAttack(0, 0)).answer_all()
        added = [e for e in g.state.log if e["kind"] == "trainer_effect_added" and e["effect_kind"] == "attack_field_power_suppression"]
        self.assertEqual(len({e["trainer_card"] for e in added}), 1)
        self.assertGreater(len(added), 1)
        self.clean(g.state)


if __name__ == "__main__":
    unittest.main()
