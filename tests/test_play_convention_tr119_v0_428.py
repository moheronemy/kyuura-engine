"""v0.428（docs/play-convention-tr119-v0.428.md）: ［へんしん］のメタモンは、わるいオーダイルの姿にもなり、写した［いあつ］も、書いてあるとおりはたらく（TF1）プレイ用の続行規約
PC-COPIED-POWERS-SCARE-WORKS@1（開発用の集合 CS-KYUURA-PLAY-TR119@1。v0.403 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, EvolvePokemon, IllegalActionError, Retreat, UnsupportedError, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from kyuura_engine.continuous import scaring_powers
from tests import helpers as H
from tests import test_play_convention_tr102_v0_403 as T102
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TF1, DITTO, W, L = T102.TF1, H.DITTO, H.WATER, H.LIGHTNING
TOTODILE, CROCONAW, FERALIGATR, ELEKID = "PF1-007", "neo4-036", "neo4-039", "neo1-044"  # ワニノコ・わるいアリゲイツ・わるいオーダイル［いあつ］・エレキッド（ベイビィ。［じゃれつきパンチ］）
GATOR = {"card": FERALIGATR, "evolved_from": [TOTODILE, CROCONAW]}

WIND = ["PMCG1-065", "neo4-093"]  # やさしいカイリュー（neo4-094。［きせきのかぜ］）の下のカード


def evolving(key):
    """プレイヤー 0 のわるいアリゲイツが、相手のメタモンの前で、わるいオーダイルに進化できる番。おたがいのベンチにエレキッド。"""
    return under(H.build_test_state([{"active": {"card": CROCONAW, "evolved_from": [TOTODILE]}, "bench": [ELEKID], "hand": [FERALIGATR], "deck": [W] * 8},
                                     {"active": DITTO, "bench": [ELEKID], "deck": [W] * 8}], turn_number=9), key)


def evolve(state):
    return EvolvePokemon(0, H.uids(state, 0, "hand", FERALIGATR)[0], state.players[0].active.pokemon_id)


def arriving(key, **ditto):
    """プレイヤー 0 が、バトル場のコラッタを控えのわるいオーダイルと入れ替えられる番。相手のバトル場はメタモン。"""
    return under(H.build_test_state([{"active": H.RATTATA, "bench": [GATOR, ELEKID], "deck": [W] * 8}, {"active": {"card": DITTO, **ditto}, "bench": [ELEKID], "deck": [W] * 8}], turn_number=9), key)


def arrive(state):
    return Retreat(0, (), state.players[0].bench[0].card)


class CopiedScareTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 119, "0.428.0", "PC-COPIED-POWERS-SCARE-WORKS", (TF1,), T102.TwoDittosTest.CONV
    PATHS, DOC, SHEET = (*T102.TwoDittosTest.PATHS, "copied_scare"), "play-convention-tr119-v0.428", "play-stop-decision-sheet-v0.426.md"
    CARDS = (DITTO, FERALIGATR)

    def stops(self):
        return [("evolve", evolving, evolve(evolving(tr(119))), TF1), ("arrive", arriving, arrive(arriving(tr(119))), TF1)]

    def elekid(self, state, player):
        return next(p for p in state.players[player].in_play() if state.cards[p.card].card_id == ELEKID)

    def scared(self, state, player):
        return [pid for pid, _ in E.scared_by(state, player, self.elekid(state, player))]

    def test_both_powers_work(self):
        for build, command in ((evolving, evolve), (arriving, arrive)):
            with self.subTest(command=command.__name__):
                state = build(tr(119))
                done = apply_command(state, command(state))
                gator, ditto = done.players[0].active, done.players[1].active
                self.assertEqual((E.form_def(done, ditto).id, E.max_hp(done, ditto)), (FERALIGATR, E.max_hp(done, gator)))
                (record,) = records(done, self.CONV)
                self.assertEqual([record[k] for k in ("player", "pokemon_id", "target")], [1, ditto.pokemon_id, gator.pokemon_id])
                self.assertEqual((self.scared(done, 0), self.scared(done, 1)), ([ditto.pokemon_id], [gator.pokemon_id]))
                with self.assertRaises(IllegalActionError):
                    apply_command(done, UsePokemonPower(0, self.elekid(done, 0).pokemon_id, 0))
                self.audited(done)
                turn = apply_command(done, EndTurn(0))
                with self.assertRaises(IllegalActionError):
                    apply_command(turn, UsePokemonPower(1, self.elekid(turn, 1).pokemon_id, 0))
                self.assertEqual(len(records(turn, self.CONV)), 1)
                self.audited(turn)

    def test_a_sleeping_ditto_does_not_copy(self):
        """ねむりのメタモンは変身しないので、写した［いあつ］もない。"""
        away = arriving(tr(119), sleep=True)
        slept = apply_command(away, arrive(away))
        self.assertEqual((records(slept, self.CONV), self.scared(slept, 0), len(self.scared(slept, 1))), ([], [], 1))
        self.audited(slept)
        self.assertEqual(scaring_powers(evolving(tr(119)), 0), ())

    def test_miraculous_wind_still_stops(self):
        state = under(H.build_test_state([{"active": H.RATTATA, "bench": [{"card": "neo4-094", "evolved_from": WIND}]}, {"active": DITTO, "bench": [H.CHANSEY]}], turn_number=9), tr(119))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, arrive(state))
        self.assertEqual(caught.exception.code, TF1)

    def test_earlier_paths_are_the_same(self):
        for kw in ({}, {"comes": DITTO, "faces": T102.SUPER}):
            done = [T102.meet(tr(n), **kw) for n in (118, 119)]
            self.assertEqual(*[[{k: v for k, v in e.items() if k != "convention"} for e in d.log] for d in done])
            self.assertEqual(len(records(done[1], self.CONV)), 1)
            self.audited(done[1])

    def test_without_ditto_is_unchanged(self):
        logs = []
        for n in (118, 119):
            state = under(H.build_test_state([{"active": H.RATTATA, "bench": [GATOR]}, {"active": H.CHANSEY, "bench": [DITTO]}], turn_number=9), tr(n))
            logs.append([dict(e) for e in apply_command(state, arrive(state)).log])
        self.assertEqual(*logs)

    def game(self):
        """正式な対戦開始からの局: メタモンの前で、わるいアリゲイツがわるいオーダイルに進化する（対戦で止まった場面と同じ組）。"""
        g = Game((deck({TOTODILE: 4, CROCONAW: 4, FERALIGATR: 4}), deck({DITTO: 4, H.CHANSEY: 4})), ((TOTODILE, CROCONAW, FERALIGATR), (DITTO, H.CHANSEY)), conventions="CS-KYUURA-PLAY-TR119@1")
        g.place(0, TOTODILE).place(1, DITTO, (H.CHANSEY,)).start().end(2).evolve(0, CROCONAW).end(2).evolve(0, FERALIGATR)
        return g.end(2).state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game()
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=0)), ("same", lambda log: log[at(log)].update(target=log[at(log)]["pokemon_id"])), ("target", lambda log: log[at(log)].update(target=None)),
                              ("swapped", lambda log: log[at(log)].update(player=0, pokemon_id=log[at(log)]["target"], target=log[at(log)]["target"]))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
