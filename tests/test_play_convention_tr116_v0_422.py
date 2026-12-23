"""v0.422（docs/play-convention-tr116-v0.422.md）: 「チェンジダメージ」で相手が効果を受けないときは、取り替えず、どちらのダメージカウンターも変えない（CX1）プレイ用の続行規約
PC-COUNTER-SWAP-NOT-DONE@1（開発用の集合 CS-KYUURA-PLAY-TR116@1。v0.338 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O5 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack, apply_command
from tests import helpers as H
from tests import test_heal_counter_status_v0_41 as T41
from tests import test_play_convention_tr59_v0_338 as T59
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

CX1, HD, TL, MEWTWO, P = T59.CX1, T59.HD, T59.TL, T41.ROCKETS_MEWTWO, T59.P


def board(key, *sides, mine=40, theirs=20, opponent=None):
    """ダメージ ``mine`` のR団のミュウツーが、ダメージ ``theirs`` のゴースト（［とうめい］）に「チェンジダメージ」を使えるところ。コインはワザ・［とうめい］の順。"""
    state = T41.board(T41.mon(MEWTWO, damage=mine), T41.haunter() if opponent is None else opponent)
    state.players[1].active.damage = theirs
    return under(H.with_coin_results(state, *(sides or (HD, HD))), key)


def barrier(key):
    """プレイヤー 0 のミュウツーが「バリアー」を使った次の番の、プレイヤー 1 のR団のミュウツー。"""
    return under(H.with_coin_results(T41.barrier_board(T41.mon(MEWTWO, damage=30)), HD), key)


def damages(state):
    return [p.active.damage for p in state.players]


class CounterSwapTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 116, "0.422.0", "PC-COUNTER-SWAP-NOT-DONE", (CX1,), T59.CounterShiftTest.CONV
    PATHS, DOC, SHEET = (*T59.CounterShiftTest.PATHS, "swap_with_opponent"), "play-convention-tr116-v0.422", "play-stop-decision-sheet-v0.417.md"
    CARDS = (MEWTWO, T59.HAUNTER)

    def stops(self):
        return [("transparency", board, UseAttack(0, 0), CX1), ("barrier", barrier, UseAttack(1, 0), CX1)]

    def test_transparency(self):
        for sides, after, count in (((HD, HD), [40, 20], 1), ((HD, TL), [20, 40], 0), ((TL, HD), [40, 20], 0)):
            with self.subTest(sides=sides):
                state = board(tr(116), *sides)
                done = apply_command(state, UseAttack(0, 0))
                self.assertEqual((damages(done), len(records(done, self.CONV)), done.current_player), (after, count, 1))
                self.assertEqual(sum(e["kind"] == "swap_damage_counters" for e in done.log), int(sides == (HD, TL)))
                self.audited(done)
                if count:
                    (record,) = records(done, self.CONV)
                    self.assertEqual([record[k] for k in ("player", "source", "target_owner", "pokemon_id", "element")],
                                     [0, f"{MEWTWO}#0", 1, state.players[1].active.pokemon_id, "swap_with_opponent"])

    def test_barrier(self):
        done = apply_command(barrier(tr(116)), UseAttack(1, 0))
        self.assertEqual((damages(done), len(records(done, self.CONV))), ([0, 30], 1))
        self.audited(done)

    def test_unchanged_cases(self):
        """相手が効果を受ける・ダメージの数が同じときは、TR115 と同じログ。"""
        for options in ({"opponent": T41.mon(H.HITMONCHAN, ())}, {"mine": 20}):
            logs = [[dict(e) for e in apply_command(board(tr(n), **options), UseAttack(0, 0)).log] for n in (115, 116)]
            self.assertEqual(*logs)

    def test_damage_shift_is_the_same_as_before(self):
        for build, player in ((T59.board, 0), (lambda key: T59.board(key, TL), 0), (T59.barrier, 1)):
            done = [apply_command(build(tr(n)), UseAttack(player, 0)) for n in (115, 116)]
            self.assertEqual(*[[{k: v for k, v in e.items() if k != "convention"} for e in d.log] for d in done])
            self.audited(done[1])

    def game(self):
        """正式な対戦開始からの局: ゴースに受けたダメージのあるR団のミュウツーが、ゴーストに「チェンジダメージ」を使う。"""
        g = Game((deck({MEWTWO: 4, P: 12}), deck({T59.GASTLY: 4, T59.HAUNTER: 4, P: 12})), ((MEWTWO, P, P), (T59.GASTLY, T59.HAUNTER, P)), conventions="CS-KYUURA-PLAY-TR116@1")
        g.place(0, MEWTWO).place(1, T59.GASTLY).start().attach(0, P).end().attach(1, P)
        g.state = H.with_coin_results(g.state, TL)
        g.do(UseAttack(1, 0)).attach(0, P).end().evolve(1, T59.HAUNTER).end()
        while len(g.active(0).energy) < 3:
            g.attach(0, P).end(2)
        g.state = H.with_coin_results(g.state, HD, HD)
        return g.do(UseAttack(0, 0)).end().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual((len(records(done, self.CONV)), done.players[0].active.damage, done.players[1].active.damage), (1, 20, 0))  # したでなめる 10（弱点で 20）
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(116)), UseAttack(0, 0))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        swap = dict(kind="swap_damage_counters", player=0, pokemon_id=1, effect=f"{MEWTWO}#0", turn=done.log[-1]["turn"])
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{MEWTWO}#1")),
                              ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)), ("other_element", lambda log: log[at(log)].update(element="shift_to_opponent")),
                              ("no_element", lambda log: log[at(log)].pop("element")), ("swapped", lambda log: log.insert(at(log) + 1, swap)), ("no_attack", lambda log: log.pop(position(log, kind="attack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
