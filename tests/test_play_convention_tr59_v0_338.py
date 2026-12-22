"""v0.338（docs/play-convention-tr59-v0.338.md）: 「ダメージシフト」で相手が効果を受けないとき、自分の側のダメージカウンターはとりのぞき、相手にはのせない（CX1）プレイ用の続行規約
PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1（開発用の集合 CS-KYUURA-PLAY-TR59@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H14 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UnsupportedError, UseAttack, apply_command
from kyuura_engine import conventions as C
from tests import helpers as H
from tests import test_heal_counter_status_v0_41 as T41
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

CX1, HD, TL = "UNRESOLVED_COUNTER_TRANSFER_PROTECTED", T41.H, T41.T
GOLDUCK, PSYDUCK, HAUNTER, GASTLY, P = T41.SABRINAS_GOLDUCK, T41.SABRINAS_PSYDUCK, T41.HAUNTER, T41.GASTLY, T41.P


def board(key, side=HD, *, opponent=None, damage=20):
    active = T41.mon(GOLDUCK, damage=damage)
    state = T41.board(active, T41.haunter() if opponent is None else opponent, bench=(T41.mon(H.RATTATA, (), damage=10), H.RATTATA))
    return under(H.with_coin_results(state, side), key)


def barrier(key):
    """プレイヤー 0 のミュウツーが「バリアー」を使った次の番の、プレイヤー 1 のナツメのゴルダック。"""
    return under(T41.barrier_board(T41.mon(GOLDUCK, damage=20)), key)


class CounterShiftTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 59, "0.338.0", "PC-COUNTER-SHIFT-OWN-SIDE-ONLY", (CX1,)
    PATHS, DOC = ("shift_to_opponent",), "play-convention-tr59-v0.338"
    CARDS = (GOLDUCK, HAUNTER)

    def stops(self):
        return [("transparency", board, UseAttack(0, 0), CX1), ("barrier", barrier, UseAttack(1, 0), CX1)]

    def test_transparency_heads_removes_only_the_own_side(self):
        state = board(tr(59))
        done = apply_command(state, UseAttack(0, 0))
        self.assertEqual([p.damage for p in done.players[0].in_play()], [10, 0, 0])
        self.assertEqual(done.players[1].active.damage, 0)
        self.assertFalse([e for e in done.log if e["kind"] == "place_damage_counters"])
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "source", "target_owner", "pokemon_id")], [0, f"{GOLDUCK}#0", 1, state.players[1].active.pokemon_id])
        self.audited(done)

    def test_transparency_tails_receives(self):
        done = apply_command(board(tr(59), TL), UseAttack(0, 0))
        self.assertEqual(([p.damage for p in done.players[0].in_play()], done.players[1].active.damage), ([10, 0, 0], 20))
        self.assertEqual(records(done, self.CONV), [])
        self.audited(done)

    def test_barrier_removes_only_the_own_side(self):
        state = barrier(tr(59))
        done = apply_command(state, UseAttack(1, 0))
        self.assertEqual((done.players[1].active.damage, done.players[0].active.damage), (10, 0))
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.audited(done)

    def test_unchanged_cases(self):
        """受ける相手・とりのぞくダメージカウンターがないときは、1 つ前の集合と同じログ。取り替えるワザ（チェンジダメージ）は、この集合でも止まる。"""
        for options in ({"opponent": T41.mon(H.HITMONCHAN, ())}, {"damage": 0, "opponent": T41.mon(H.CHANSEY, ())}):
            logs = [[dict(e) for e in apply_command(board(tr(n), **options), UseAttack(0, 0)).log] for n in (58, 59)]
            self.assertEqual(*logs)
        state = under(T41.board(T41.mon(T41.ROCKETS_MEWTWO, damage=30), T41.haunter()), tr(59))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, UseAttack(0, 0))
        self.assertEqual(caught.exception.code, CX1)
        self.assertIsNone(C.continuation_for_path(state, CX1, "swap"))

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: ゴースに受けたダメージのあるナツメのゴルダックが、ゴーストに「ダメージシフト」を使う。"""
        for side in (HD, TL):
            with self.subTest(side=side):
                done = self.game(side)
                self.assertEqual(len(records(done, self.CONV)), int(side is HD))
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def game(self, side):
        g = Game((deck({PSYDUCK: 4, GOLDUCK: 4, P: 12}), deck({GASTLY: 4, HAUNTER: 4, P: 12})), ((PSYDUCK, GOLDUCK, P, P), (GASTLY, HAUNTER, P)), conventions="CS-KYUURA-PLAY-TR59@1")
        g.place(0, PSYDUCK).place(1, GASTLY).start().attach(0, P).end().attach(1, P)
        g.state = H.with_coin_results(g.state, TL)
        g.do(UseAttack(1, 0))  # したでなめる: 10 ダメージ。「うら」なので「マヒ」にしない
        g.evolve(0, GOLDUCK).attach(0, P).end().evolve(1, HAUNTER).end()
        g.state = H.with_coin_results(g.state, side)
        return g.do(UseAttack(0, 0)).end().state

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(59)), UseAttack(0, 0))
        at = lambda log: position(log, convention=self.CONV)
        placed = dict(kind="place_damage_counters", player=1, pokemon_id=records(done, self.CONV)[0]["pokemon_id"], effect=f"{GOLDUCK}#0", turn=done.log[-1]["turn"])
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{GOLDUCK}#1")),
                              ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)), ("placed", lambda log: log.insert(at(log) + 1, placed)),
                              ("no_attack", lambda log: log.pop(position(log, kind="attack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
