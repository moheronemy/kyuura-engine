"""v0.353（docs/play-convention-tr62-v0.353.md）: 「おいうち」を受けたポケモンが「にげる」とき、入れ替えのあと、ベンチで受けるダメージにする（RR1）プレイ用の続行規約
PC-PURSUIT-AFTER-SWITCH@1（開発用の集合 CS-KYUURA-PLAY-TR62@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J13 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import dataclasses
import unittest

from kyuura_engine import Retreat, UnsupportedError, UseAttack, apply_command
from kyuura_engine.state import Confused
from tests import helpers as H
from tests import test_retreat_return_active_powers_v0_117 as T117
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

RR1, MURKROW, DARK, F = "UNRESOLVED_RETREAT_REACTION_TIMING", T117.MURKROW, T117.DARK, H.FIGHTING


def pursued(key, defender=None, **extra):
    """悪エネルギーのついたヤミカラスの「おいうち」（20 + 10）を受けたエビワラー（HP70）の持ち主の番。"""
    return under(T117.pursued(defender or T117.mon(H.HITMONCHAN, (F, F)), **extra), key)


def flee(state):
    p = state.players[1]
    return Retreat(1, tuple(p.active.energy[:state.card_def(p.active.card).retreat_cost]), p.bench[0].card)


class PursuitAfterSwitchTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 62, "0.353.0", "PC-PURSUIT-AFTER-SWITCH", (RR1,)
    PATHS, DOC, SHEET, CARDS = ("pursuit_after_switch",), "play-convention-tr62-v0.353", "play-stop-decision-sheet-v0.349.md", (MURKROW,)

    def stops(self):
        return [("dark_energy", pursued, flee(pursued(tr(62))), RR1)]

    def test_damage_on_the_bench(self):
        state = pursued(tr(62))
        done = apply_command(state, flee(state))
        benched = done.players[1].bench[0]
        self.assertEqual((done.cards[benched.card].card_id, benched.damage), (H.HITMONCHAN, 40))  # 30 と、悪エネルギーの +10 のない 10
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "source", "pokemon_id", "amount")], [1, f"{MURKROW}#1", benched.pokemon_id, 10])
        self.assertEqual((done.current_player, done.phase.value), (1, "main"))
        self.audited(done)

    def test_knocked_out_on_the_bench(self):
        state = pursued(tr(62), T117.mon(H.HITMONCHAN, (F, F), damage=30))
        done = apply_command(state, flee(state))
        self.assertEqual([(e["player"], e["timing"]) for e in done.log if e["kind"] == "knock_out"], [(1, "retreat")])
        self.assertEqual((done.decision.kind, done.decision.player), ("take_prize", 0))
        self.audited(done)

    def test_same_damage_has_no_record(self):
        """場所でダメージが変わらない（悪エネルギーをはがした）なら、1 つ前の集合と同じログ。"""
        logs = []
        for n in (61, 62):
            state = T117.without_dark(pursued(tr(n)))
            logs.append([dict(e) for e in apply_command(state, flee(state)).log])
        self.assertEqual(*logs)

    def test_confused_retreat_still_stops(self):
        state = pursued(tr(62))
        state = state.clone()
        state.players[1].active.conditions = dataclasses.replace(state.players[1].active.conditions, exclusive=Confused())
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, flee(state))
        self.assertEqual(caught.exception.code, RR1)

    def game(self):
        """正式な対戦開始からの局: 3 番に「おいうち」、4 番に「にげる」。"""
        g = Game((deck({MURKROW: 4, DARK: 4}), deck({H.HITMONCHAN: 4, H.CHANSEY: 4, F: 12})), ((MURKROW, DARK, H.WATER), (H.HITMONCHAN, H.CHANSEY, F, F)),
                 conventions="CS-KYUURA-PLAY-TR62@1")
        g.place(0, MURKROW).place(1, H.HITMONCHAN, (H.CHANSEY,)).start().attach(0, DARK).end().attach(1, F).end().attach(0, H.WATER).do(UseAttack(0, 1)).attach(1, F)
        return g.do(flee(g.state))

    def test_log_audit_from_the_start(self):
        done = self.game().state
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        state = pursued(tr(62))
        done = apply_command(state, flee(state))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=0)), ("other_amount", lambda log: log[at(log)].update(amount=20)),
                              ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)), ("no_retreat", lambda log: log.pop(position(log, kind="retreat"))),
                              ("no_damage", lambda log: log.pop(position(log, kind="pursuit_damage")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
