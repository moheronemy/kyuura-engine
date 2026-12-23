"""v0.433（docs/play-convention-tr124-v0.433.md）: オニスズメの「オウムがえし」で、受けた「くいつく」の効果も、1 度だけ与える（OM1）プレイ用の続行規約
PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1（開発用の集合 CS-KYUURA-PLAY-TR124@1。v0.421 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P7 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, IllegalActionError, PlayTrainer, ResolveDecision, Retreat, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_active_leave_locks_v0_93 as T93
from tests import test_play_convention_tr31_v0_278 as T31
from tests import test_play_convention_tr52_v0_331 as T52
from tests import test_play_convention_tr76_v0_367 as T76
from tests import test_play_convention_tr115_v0_421 as T115
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

OM1, G, W, HD, locks = T31.OM1, H.GRASS, H.WATER, T115.HD, T115.locks


def received(key, card=T93.CROCONAW, energy=(W, W, W), index=1, hand=()):
    """プレイヤー 1 のアリゲイツの「くいつく」を受けたオニスズメ（ダメージは、残りHP が残るように小さくする）の番。"""
    state = H.build_test_state([{"active": {"card": H.SPEAROW, "energy": [G, G, G]}, "bench": [H.RATTATA], "deck": [W] * 10},
                                {"active": {**T93.m(card), "energy": list(energy)}, "bench": [H.RATTATA], "hand": list(hand), "deck": [W] * 10}], turn_number=8, current_player=1)
    return T31.healed(apply_command(T31.under(H.with_coin_results(state, HD), key), UseAttack(1, index)))


class ReflectSourceLockTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 124, "0.433.0", "PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK", (OM1,), T115.ReflectLeaveLockTest.CONV
    PATHS, DOC, SHEET = (*T115.ReflectLeaveLockTest.PATHS, "leave_lock_source_active"), "play-convention-tr124-v0.433", "play-stop-decision-sheet-v0.426.md"
    CARDS = (H.SPEAROW, T93.CROCONAW)

    def stops(self):
        return [("jaw_clamp", received, T31.USE, OM1)]

    def test_the_source_is_the_reflecting_pokemon(self):
        state = received(tr(124))
        done = apply_command(state, T31.USE)
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["element"], record["source"]), (0, "leave_lock", T31.ATTACK))
        (given,) = locks(done)
        turn = state.turn_number
        self.assertEqual((given.source_player, given.source_pokemon, given.active_turn, given.end_turn, given.while_source_active, given.knockout_exception),
                         (0, state.players[0].active.pokemon_id, turn + 1, turn + 1, True, True))
        self.assertEqual(len(T76.damages(done, state)), 1)
        self.audited(done)
        target = done.players[1].active
        with self.assertRaises(IllegalActionError):
            apply_command(done, Retreat(1, tuple(target.energy[:2]), done.players[1].bench[0].card))
        later = apply_command(done, EndTurn(1))
        self.assertEqual(locks(later), [])
        self.audited(later)

    def test_it_does_not_work_after_the_source_leaves(self):
        done = apply_command(received(tr(124), hand=(H.GUST,)), T31.USE)
        gone = apply_command(done, PlayTrainer(1, H.uids(done, 1, "hand", H.GUST)[0]))
        if gone.decision is not None:
            gone = apply_command(gone, ResolveDecision(1, gone.decision.id, gone.decision.options[:1]))
        self.assertEqual(gone.players[0].bench[0].pokemon_id, done.players[0].active.pokemon_id)
        away = apply_command(gone, Retreat(1, tuple(gone.players[1].active.energy[:2]), gone.players[1].bench[0].card))
        self.assertNotEqual(away.players[1].active.pokemon_id, done.players[1].active.pokemon_id)
        self.audited(away)

    def test_other_cases_still_stop(self):
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(received(tr(124), T93.DARK_ARIADOS, (G, G, G)), T31.USE)
        self.assertEqual(caught.exception.code, OM1)

    def test_earlier_effects_are_the_same_as_before(self):
        for opponent in (T31.SING, T31.POISON_STING, T52.AURORA, T52.SMOKE, T76.SCREECH, T115.STRING, T115.BIND):
            with self.subTest(card=opponent[0]):
                logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(H.with_coin_results(T31.received(tr(n), opponent, HD), HD), T31.USE).log] for n in (123, 124)]
                self.assertEqual(*logs)
                self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: v0.421 と同じ「からまるいと」の場面。"""
        g = Game((deck({H.SPEAROW: 4, G: 8}), deck({T93.CATERPIE: 4, G: 8})), ((H.SPEAROW, G, G, G), (T93.CATERPIE, G)), conventions="CS-KYUURA-PLAY-TR124@1")
        g.place(0, H.SPEAROW).place(1, T93.CATERPIE).start().attach(0, G).end().attach(1, G).end().attach(0, G).end(2).attach(0, G).end()
        g.state = H.with_coin_results(g.state, HD)
        done = g.do(UseAttack(1, 1)).do(UseAttack(0, 1)).state
        self.assertEqual([r["element"] for r in records(done, self.CONV)], ["leave_lock"])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(received(tr(124)), T31.USE)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_element", lambda log: log[at(log)].update(element="poison")), ("other_player", lambda log: log[at(log)].update(player=1)), ("dropped", lambda log: log.pop(at(log))),
                              ("not_received", lambda log: log[position(log, kind="reflect_received")].update(effects=()))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
