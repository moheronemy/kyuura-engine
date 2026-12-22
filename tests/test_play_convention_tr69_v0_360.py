"""v0.360（docs/play-convention-tr69-v0.360.md）: 相手のワザを自分のワザとして使い、「はがして手札にもどす」エネルギーカードがついていなければ、ワザは失敗する（HC9）プレイ用の続行規約
PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1（開発用の集合 CS-KYUURA-PLAY-TR69@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J10。書き落としていた公式の解説を加えて聞き直し、「ワザは失敗する」に決めた）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import IllegalActionError, ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HC9, W = "UNRESOLVED_COPIED_ATTACK", H.WATER
CLEFAIRY, CLEFABLE, ABRA, PIKACHU = H.CLEFAIRY, "PMCG2-044", "PMCG6-043", "PMCG1-035"  # ピッピ（1: ゆびをふる）・ピクシー（0: ゆびをふる）・ナツメのケーシィ（0: エネループ）


def board(key, energy=(W, W, W), card=CLEFAIRY, opponent=ABRA):
    active = T61.mon(card, energy, **({"evolved_from": CLEFAIRY} if card == CLEFABLE else {}))
    return under(T61.table(active, opponent_active=T61.mon(opponent, (H.PSYCHIC,))), key)


def finish(state):
    turn = state.turn_number
    while state.decision is not None and state.turn_number == turn:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
    return state


class CopiedReturnTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 69, "0.360.0", "PC-COPIED-RETURN-WITHOUT-CARD-FAILS", (HC9,)
    PATHS, DOC, SHEET = ("return_to_hand_without_card",), "play-convention-tr69-v0.360", "play-stop-decision-sheet-v0.349.md"
    CARDS = (CLEFAIRY, CLEFABLE, ABRA)

    def stops(self):
        return [("metronome", board, UseAttack(0, 1), HC9)]

    def test_the_attack_fails(self):
        state = board(tr(69))
        done = finish(apply_command(state, UseAttack(0, 1)))
        log = done.log[len(state.log):]
        self.assertEqual([e["kind"] for e in log if e["kind"] in ("copy_attack", "attack_failed", "damage", "turn_end")], ["copy_attack", "attack_failed", "turn_end"])
        self.assertNotIn("return_energy_to_hand", [e["kind"] for e in log])
        self.assertEqual(len(done.players[0].active.energy), 3)
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "source", "copied")], [0, f"{CLEFAIRY}#1", f"{ABRA}#0"])
        self.audited(done)

    def test_with_the_card_is_unchanged(self):
        logs = []
        for n in (68, 69):
            done = finish(apply_command(board(tr(n), (W, W, H.PSYCHIC)), UseAttack(0, 1)))
            self.assertIn("return_energy_to_hand", [e["kind"] for e in done.log])
            logs.append([dict(e) for e in done.log])
        self.assertEqual(*logs)

    def test_texts_with_a_condition_are_unchanged(self):
        """「ほかに必要な条件…がたりないときには使えない」と書くピクシーは、この集合でも使えない。"""
        errors = []
        for n in (68, 69):
            with self.assertRaises((UnsupportedError, IllegalActionError)) as caught:
                apply_command(board(tr(n), (W,), CLEFABLE), UseAttack(0, 0))
            errors.append(caught.exception.code)
        self.assertEqual(*errors)

    def test_discarding_attacks_still_stop(self):
        """「はがしてすてる」ワザ（ヒトカゲの「ひのこ」）は、1 つ前の集合と同じ。"""
        errors = []
        for n in (68, 69):
            try:
                state = apply_command(board(tr(n), opponent=H.CHARMANDER), UseAttack(0, 1))
                errors.append((state.decision.options, state.decision.context_value("unresolved_choices", ())))
            except UnsupportedError as error:
                errors.append(error.code)
        self.assertEqual(*errors)

    def test_log_audit_from_the_start(self):
        g = Game((deck({CLEFAIRY: 4}), deck({ABRA: 4, H.PSYCHIC: 4})), ((CLEFAIRY, W, W, W), (ABRA,)), conventions="CS-KYUURA-PLAY-TR69@1")
        g.place(0, CLEFAIRY).place(1, ABRA).start().attach(0).end(2).attach(0).end(2).attach(0).do(UseAttack(0, 1))
        done = finish(g.state)
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = finish(apply_command(board(tr(69)), UseAttack(0, 1)))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(copied=f"{CLEFAIRY}#0")),
                              ("not_copied", lambda log: log.pop(position(log, kind="copy_attack"))), ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))), ("not_failed", lambda log: log.pop(position(log, kind="attack_failed"))),
                              ("returned", lambda log: log.insert(at(log) + 1, {"kind": "return_energy_to_hand", "turn": log[at(log)]["turn"], "player": 0, "effect": f"{ABRA}#0"}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
