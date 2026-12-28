"""v0.546（docs/play-convention-tr156-v0.546.md）: ［ポイズンミスト］を使ったポケモンが場にいるまま特殊能力が消えたら、その効果も終わるプレイ用の続行規約 PC-POISON-MIST-POWER-LOST@1
（開発用の集合 CS-KYUURA-PLAY-TR156@1）。

利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD6 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EvolvePokemon, Phase, PlayTrainer, UseAttack, UsePokemonPower
from kyuura_engine import conventions as C
from tests import helpers as H
from tests import test_poison_mist_play_po_v0_145 as T145
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

PO3, WEEZING, KOFFING, HD = T145.PO3, T145.WEEZING, "IP1-039", H.CoinSide.HEADS
attack, last = T145.attack, T145.last


class PoisonMistPowerLostTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 156, "0.546.0", "PC-POISON-MIST-POWER-LOST", (PO3 + "#power-lost",)
    DOC, SHEET, CARDS = "play-convention-tr156-v0.546", "play-stop-decision-sheet-v0.541.md", (WEEZING,)

    def stops(self):
        return []

    CASES = {"gas": T145.gas_power_lost, "devolution": T145.devolved_power_lost}

    def test_strict_and_previous_sets_still_halt(self):
        for name, make in self.CASES.items():
            for key in (C.DEFAULT_SET, tr(155)):
                with self.subTest(name=name, key=key[0]):
                    done = attack(under(make(), key), 0, HD)
                    self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, PO3))
                    self.assertNotIn("poison_damage", [e["kind"] for e in done.log])

    def test_the_effect_ends(self):
        for name, make in self.CASES.items():
            with self.subTest(name=name):
                state = under(make(), tr(156))
                (mist,) = state.poison_mists
                done = attack(state, 0, HD)
                checked = last(done, "poison_damage")
                self.assertEqual((done.phase, checked["amount"], checked.get("poison_mists")), (Phase.MAIN, 10, None))
                (record,) = records(done, self.CONV)
                self.assertEqual((record["pokemon_id"], record["amount"], record["ended_mists"]), (checked["pokemon_id"], 10, (mist.pokemon_id,)))
                self.assertEqual(done.log[position(done.log, convention=self.CONV) + 1], checked)
                self.audited(done)

    def two(self, *hand):
        state = T145.board(T145.mon(H.WEEDLE, (H.GRASS,)), bench=(T145.mon(WEEZING), T145.mon(WEEZING), T145.mon(H.GRIMER)), opponent=T145.mon(H.HITMONCHAN), hand=hand)
        first, second = (p.pokemon_id for p in state.players[0].bench[:2])
        return T145.use_mist(T145.use_mist(state, first), second), first, second

    def test_one_left_and_one_lost(self):
        """1 匹は場をはなれ、もう 1 匹は力が消えた: 2 つの規約の記録を、どくのダメージの前に続けて書く。"""
        misted, first, second = self.two(H.MR_FUJI, H.MUK)
        left = T145.play_trainer(misted, H.MR_FUJI, (first,))
        gassed = H.apply_kernel(left, EvolvePokemon(0, T145.uid(left, H.MUK), T145.pid(left, H.GRIMER)))
        done = attack(under(gassed, tr(156)), 0, HD)
        self.assertEqual(last(done, "poison_damage")["amount"], 10)
        self.assertEqual([(e["convention"], e["ended_mists"]) for e in done.log if e["kind"] == "convention_applied"], [(T145.SOURCE_LEFT, (first,)), (self.CONV, (second,))])
        self.audited(done)

    def test_another_working_source(self):
        """片方だけ退化した: もう 1 匹の効果がはたらくので、どの集合でも 20（記録なし）。"""
        misted, first, second = self.two(H.DEVOLUTION_SPRAY)
        state = T145.play_trainer(misted, H.DEVOLUTION_SPRAY, (first,), (1,))
        logs = [[dict(e) for e in attack(under(state, tr(n)), 0, HD).log] for n in (155, 156)]
        self.assertEqual(*logs)
        self.assertEqual(next(e for e in reversed(logs[1]) if e["kind"] == "poison_damage")["amount"], 20)

    def test_audit_from_the_start_and_tampering(self):
        """正式な対戦開始からの局: ドガースから進化して［ポイズンミスト］を使い、「退化スプレー」でもどしてから「どくガス」を使う。"""
        g = Game((deck({KOFFING: 4, WEEZING: 4, H.DEVOLUTION_SPRAY: 4, H.GRASS: 20}), deck({H.CHANSEY: 4})), ((KOFFING, WEEZING, H.DEVOLUTION_SPRAY, H.GRASS), (H.CHANSEY,)),
                 conventions="CS-KYUURA-PLAY-TR156@1")
        g.place(0, KOFFING).place(1, H.CHANSEY).start().attach(0, H.GRASS).end(2).evolve(0, WEEZING)
        g.state = H.with_coin_results(g.state, HD, HD)
        g.do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).do(PlayTrainer(0, g.uid(0, H.DEVOLUTION_SPRAY))).answer().answer((1,))
        done = g.do(UseAttack(0, 0)).answer_all().state
        self.assertEqual((last(done, "poison_damage")["amount"], len(records(done, self.CONV))), (10, 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("dropped", lambda log: log.pop(at(log))), ("amount", lambda log: log[at(log)].update(amount=20)), ("mists", lambda log: log[at(log)].update(ended_mists=(99,))),
                              ("damage", lambda log: log[at(log) + 1].update(amount=20))):
            with self.subTest(label=label):
                self.assertTrue(log_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
