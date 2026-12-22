"""v0.336（docs/play-convention-tr57-v0.336.md）: バトル場をはなれられないポケモンをもどす・入れ替えるかを決めるワザのコインは、説明どおり投げる。はなれない（AL2）プレイ用の続行規約
PC-LEAVE-LOCKED-COIN-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR57@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H12 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UnsupportedError, UseAttack, apply_command
from kyuura_engine import conventions as C
from tests import helpers as H
from tests import test_active_leave_locks_v0_93 as T93
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

AL2, HD, TL = T93.AL2, T93.HD, T93.TL
SMOG, KICK, CATERPIE, G, R = T93.KOFFING_SMOG, T93.PONYTA_KICK, T93.CATERPIE, T93.G, T93.R


def board(key, card=SMOG, side=HD, lock=True):
    spec = T93.m(card, (G, G, R, R))
    state = T93.caterpie_locked(active=spec) if lock else T93.board(spec, bench=(H.RATTATA,), opponent=T93.m(CATERPIE, (G, G)), opponent_bench=(H.RATTATA,))
    return under(H.with_coin_results(state, side), key)


def kick(key):
    return board(key, KICK)


class LeaveLockedCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 57, "0.336.0", "PC-LEAVE-LOCKED-COIN-FLIPPED", (AL2,)
    PATHS, DOC = ("element_coin",), "play-convention-tr57-v0.336"
    CARDS = (SMOG, KICK, CATERPIE)

    def stops(self):
        return [("smog", board, UseAttack(0, 1), AL2), ("kick", kick, UseAttack(0, 0), AL2)]

    def test_the_coin_is_flipped_and_the_pokemon_stays(self):
        for card, index in ((SMOG, 1), (KICK, 0)):
            for side in (HD, TL):
                with self.subTest(card=card, side=side):
                    state = board(tr(57), card, side)
                    active = state.players[0].active
                    done = apply_command(state, UseAttack(0, index))
                    log = done.log[len(state.log):]
                    self.assertIsNone(done.decision)
                    self.assertEqual((done.players[0].active.pokemon_id, done.players[0].active.energy), (active.pokemon_id, active.energy))
                    self.assertEqual(done.players[0].deck, state.players[0].deck)
                    self.assertEqual([e["result"] for e in log if e["kind"] == "coin_flip"], [side.value])
                    self.assertEqual(sum(e["kind"] == "damage" for e in log), 1)
                    self.assertEqual(sum(e["kind"] == "leave_prevented" for e in log), int(side is HD))
                    (record,) = records(done, self.CONV)
                    self.assertEqual([record[k] for k in ("player", "source", "target_owner", "pokemon_id")], [0, f"{card}#{index}", 0, active.pokemon_id])
                    self.audited(done)

    def test_without_the_lock_nothing_changes(self):
        for card, index in ((SMOG, 1), (KICK, 0)):
            logs = [[dict(e) for e in apply_command(board(tr(n), card, HD, lock=False), UseAttack(0, index)).log] for n in (56, 57)]
            self.assertEqual(*logs)

    def test_other_questions_still_stop(self):
        """ポケモンいれかえは、この集合でも使う前に止まる（ワザのコインの経路だけ）。"""
        state = under(T93.caterpie_locked(active=T93.m(SMOG, (G, G)), hand=(H.SWITCH,)), tr(57))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, T93._play_command(state, H.SWITCH))
        self.assertEqual(caught.exception.code, AL2)
        self.assertIsNone(C.continuation_for_path(state, AL2, "attack_coin"))
        self.assertIsNone(C.continuation_for_path(board(tr(56)), AL2, "element_coin"))

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: 2 番のキャタピーの「からまるいと」のあと、3 番にキョウのドガースが「くもがくれガス」を使う。"""
        for side in (HD, TL):
            with self.subTest(side=side):
                g = Game((deck({SMOG: 4, G: 10}), deck({CATERPIE: 4, G: 10})), ((SMOG, G, G), (CATERPIE, G)), conventions="CS-KYUURA-PLAY-TR57@1")
                g.place(0, SMOG).place(1, CATERPIE).start().attach(0, G).end().attach(1, G)
                g.state = H.with_coin_results(g.state, HD, side)
                g.do(UseAttack(1, 1)).attach(0, G)
                done = g.do(UseAttack(0, 1)).end().state
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(57)), UseAttack(0, 1))
        at = lambda log: position(log, convention=self.CONV)
        gone = dict(kind="return_in_play_to_deck", player=0, pokemon_id=records(done, self.CONV)[0]["pokemon_id"], turn=done.log[-1]["turn"])
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{SMOG}#0")),
                              ("no_coin", lambda log: log.pop(at(log) + 1)), ("returned", lambda log: log.insert(at(log) + 2, gone)),
                              ("no_attack", lambda log: log.pop(position(log, kind="attack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
