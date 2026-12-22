"""v0.337（docs/play-convention-tr58-v0.337.md）: きあいのハチマキのコインを学習装置より先に投げ、「うら」で「きぜつ」するときだけ学習装置を使える（G40・G16）プレイ用の続行規約
PC-FOCUS-BAND-BEFORE-EXP-ALL@1（開発用の集合 CS-KYUURA-PLAY-TR58@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H13 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine import effects as E
from kyuura_engine.decisions import EXP_ALL_ENERGY, EXP_ALL_ORDER
from tests import helpers as H
from tests import test_pokemon_tools_stadiums_v0_81 as T81
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

G40, HD, TL, W, FT = T81.G40, T81.HD, T81.TL, T81.W, T81.FT
BAND, EXP = T81.FOCUS_BAND, T81.EXP_ALL


def board(key, side=HD, *, holders=1, band=True, energy=(W, W)):
    machop = T81.mon(H.MACHOP, trainers=[T81.tool(EXP)])
    state = T81.build_test_state([
        {"active": T81.mon(H.HITMONCHAN, (FT, FT, FT)), "bench": [H.RATTATA], "deck": [W] * 10, "prizes": 6},
        {"active": T81.mon(H.RATTATA, energy, trainers=[T81.tool(BAND)] if band else []), "bench": [machop] * holders or [H.MACHOP], "deck": [W] * 10, "prizes": 6},
    ], turn_number=T81.TURN)
    return under(H.with_coin_results(state, side), key)


def two_holders(key):
    return board(key, holders=2)


class BandThenExpAllTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 58, "0.337.0", "PC-FOCUS-BAND-BEFORE-EXP-ALL", (G40,)
    PATHS, DOC = ("focus_band_then_exp_all",), "play-convention-tr58-v0.337"
    CARDS = (BAND, EXP)

    def stops(self):
        return [("one_holder", board, UseAttack(0, 1), G40), ("two_holders", two_holders, UseAttack(0, 1), G40)]

    def test_heads_survives_and_exp_all_is_not_used(self):
        state = board(tr(58))
        done = apply_command(state, UseAttack(0, 1))
        log = done.log[len(state.log):]
        rattata, machop = done.players[1].active, done.players[1].bench[0]
        self.assertIsNone(done.decision)
        self.assertEqual((rattata.damage, len(rattata.energy), E.attached_tools(done, rattata)), (20, 2, ()))
        self.assertEqual(len(E.attached_tools(done, machop)), 1)
        self.assertFalse([e for e in log if e["kind"] in ("knock_out", "exp_all", "exp_all_declined")])
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["pokemon_id"]), (1, rattata.pokemon_id))
        self.audited(done)

    def test_tails_offers_exp_all(self):
        state = board(tr(58), TL)
        asked = apply_command(state, UseAttack(0, 1))
        self.assertEqual((asked.decision.kind, asked.decision.player, asked.decision.options), (EXP_ALL_ENERGY, 1, tuple(state.players[1].active.energy)))
        self.audited(asked)
        machop = asked.players[1].bench[0].pokemon_id
        for choice in ((), asked.decision.options[:1]):
            with self.subTest(choice=choice):
                done = apply_command(asked, ResolveDecision(1, asked.decision.id, choice))
                self.assertEqual(tuple(done.find_pokemon(machop)[1].energy), choice)
                self.assertEqual(sum(e["kind"] == "knock_out" for e in done.log), 1)
                self.assertEqual(sum(e["kind"] == "focus_band" for e in done.log), 1)
                self.audited(done)

    def test_two_holders_choose_the_order_after_tails(self):
        asked = apply_command(board(tr(58), TL, holders=2), UseAttack(0, 1))
        self.assertEqual((asked.decision.kind, asked.decision.player), (EXP_ALL_ORDER, 1))
        self.audited(asked)
        self.assertIsNone(apply_command(board(tr(58), HD, holders=2), UseAttack(0, 1)).decision)

    def test_only_one_of_the_two_is_unchanged(self):
        """きあいのハチマキだけ・学習装置だけ・つけ替えるエネルギーがないときは、1 つ前の集合と同じログ。"""
        for options in ({"holders": 0}, {"band": False}, {"energy": ()}):
            for side in (HD, TL):
                with self.subTest(options=options, side=side):
                    logs = [[dict(e) for e in apply_command(board(tr(n), side, **options), UseAttack(0, 1)).log] for n in (57, 58)]
                    self.assertEqual(*logs)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: 5 番に、きあいのハチマキのついたコラッタが残りHPをなくし、控えのワンリキーに学習装置がついている。"""
        for side in (HD, TL):
            with self.subTest(side=side):
                g = Game((deck({H.HITMONCHAN: 4, FT: 20}), deck({H.RATTATA: 4, H.MACHOP: 4, BAND: 4, EXP: 4})),
                         ((H.HITMONCHAN, FT, FT, FT), (H.RATTATA, H.MACHOP, BAND, EXP, W)), conventions="CS-KYUURA-PLAY-TR58@1")
                g.place(0, H.HITMONCHAN).place(1, H.RATTATA, (H.MACHOP,)).start().attach(0, FT).end().attach(1, W)
                bench = g.state.players[1].bench[0].pokemon_id
                g.trainer(1, BAND).answer((g.active(1).pokemon_id,)).trainer(1, EXP).answer((bench,)).end().attach(0, FT).end(2).attach(0, FT)
                g.state = H.with_coin_results(g.state, side)
                g.do(UseAttack(0, 1))
                done = (g if side is HD else g.answer_all()).end().state
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(58)), UseAttack(0, 1))
        at = lambda log: position(log, convention=self.CONV)
        used = dict(kind="exp_all_declined", player=1, turn=done.log[-1]["turn"])
        for label, change in (("other_player", lambda log: log[at(log)].update(player=0)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("no_coin", lambda log: log.pop(at(log) + 1)), ("exp_all_after_heads", lambda log: log.insert(at(log) + 3, used)),
                              ("no_attack", lambda log: log.pop(position(log, kind="attack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
