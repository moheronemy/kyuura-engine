"""v0.355（docs/play-convention-tr64-v0.355.md）: ［きせきのかぜ］がはたらいているあいだは、ミラクルエネルギーのトラッシュする効果も消え、場に残る（MEW1）プレイ用の続行規約
PC-MIRACLE-ENERGY-KEPT-UNDER-WIND@1（開発用の集合 CS-KYUURA-PLAY-TR64@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J15 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, EndTurn, IllegalActionError, Phase, PlayTrainer, ResolveDecision, Retreat, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_entry_powers_energy_lifecycle_v0_85 as T85
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

MEW1, MIR = T85.MEW1, T85.MIR


def attach(state, player=0):
    return AttachEnergy(player, H.uids(state, player, "hand", MIR)[0], state.players[player].active.card)


def flee(state):
    p = state.players[state.current_player]
    return Retreat(state.current_player, (), p.bench[0].card)


def blown(key, hand=()):
    """やさしいトゲチックにミラクルエネルギーをつけ、にげて、やさしいカイリュー（［きせきのかぜ］）をバトル場に出した番。"""
    state = under(T85.board(T85.togetic(), hand=(MIR, *hand), bench=(T85.light_dragonite(),)), key)
    state = apply_command(state, attach(state))
    return apply_command(state, flee(state))


def miracles(state):
    return [state.cards[p.card].card_id for side in state.players for p in side.in_play() for u in p.energy if state.cards[u].card_id == MIR]


def discards(state):
    return [e["reason"] for e in state.log if e["kind"] == "miracle_energy_discarded"]


class MiracleEnergyUnderWindTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 64, "0.355.0", "PC-MIRACLE-ENERGY-KEPT-UNDER-WIND", (MEW1,)
    DOC, SHEET, CARDS = "play-convention-tr64-v0.355", "play-stop-decision-sheet-v0.349.md", (MIR, H.LIGHT_DRAGONITE)

    @staticmethod
    def windy(key):
        return under(T85.board(T85.togetic(), hand=(MIR,), opponent=T85.light_dragonite()), key)

    def stops(self):
        return [("attach", self.windy, attach(self.windy(tr(64))), MEW1)]

    def test_strict_and_previous_sets_still_halt(self):
        for key in (C.DEFAULT_SET, tr(63)):
            done = apply_command(blown(key), EndTurn(0))
            self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, MEW1))

    def test_kept_at_the_end_of_the_turn(self):
        state = blown(tr(64))
        done = apply_command(state, EndTurn(0))
        self.assertEqual((done.phase, done.current_player, miracles(done), discards(done)), (Phase.MAIN, 1, [H.LIGHT_TOGETIC], []))
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], [done.cards[u].card_id for u in record["cards"]]), (0, [MIR]))
        self.audited(done)
        # 風が続くあいだも、記録は増えない
        later = apply_command(apply_command(done, EndTurn(1)), EndTurn(0))
        self.assertEqual((len(records(later, self.CONV)), miracles(later)), (1, [H.LIGHT_TOGETIC]))

    def test_kept_after_the_wind_stops(self):
        """風が止んだあとも、過ぎた番の終わりのトラッシュは起こらない。すべての色のエネルギー 2 個ぶんにもどる。"""
        state = apply_command(apply_command(blown(tr(64), hand=(H.SWITCH,)), EndTurn(0)), EndTurn(1))
        state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.SWITCH)[0]))
        while state.decision is not None:
            state = apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))
        self.assertEqual(state.cards[state.players[0].active.card].card_id, H.LIGHT_TOGETIC)
        self.assertEqual(len(E.attached_units(state, state.players[0].active)), 2)
        done = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
        self.assertEqual((miracles(done), discards(done)), ([H.LIGHT_TOGETIC], []))
        self.audited(done)

    def test_attached_under_the_wind(self):
        state = self.windy(tr(64))
        done = apply_command(state, attach(state))
        self.assertEqual(E.attached_units(done, done.players[0].active), [E.COLORLESS_UNIT])
        ended = apply_command(done, EndTurn(0))
        self.assertEqual((miracles(ended), len(records(ended, self.CONV))), ([H.LIGHT_TOGETIC], 1))
        self.audited(ended)
        plain = under(T85.board(H.CHANSEY, hand=(MIR,), opponent=T85.light_dragonite()), tr(64))
        with self.assertRaises(IllegalActionError):  # つけられるのは「ひかる」「やさしい」だけ（手札のカードの効果は消えない）
            apply_command(plain, attach(plain))

    def test_without_the_wind_is_unchanged(self):
        logs = []
        for n in (63, 64):
            state = under(T85.board(T85.togetic(), hand=(MIR,), bench=(T85.light_dragonite(),)), tr(n))
            done = apply_command(apply_command(state, attach(state)), EndTurn(0))
            self.assertEqual(discards(done), ["end_of_turn"])
            logs.append([dict(e) for e in done.log])
        self.assertEqual(*logs)

    def test_audit_detects_tampering(self):
        done = apply_command(blown(tr(64)), EndTurn(0))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        card = records(done, self.CONV)[0]["cards"][0]
        other = done.players[0].active.card
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_card", lambda log: log[at(log)].update(cards=(other,))), ("no_card", lambda log: log[at(log)].update(cards=())),
                              ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))), ("outside", lambda log: log.append(log.pop(at(log)))),
                              ("discarded", lambda log: log.append({"kind": "miracle_energy_discarded", "turn": 9, "player": 0, "card": card, "reason": "end_of_turn"}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
