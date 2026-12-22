"""v0.369（docs/repeated-damage-trigger-v0.369.md）: 2 つのダメージを別々に受けたポケモンの同じ「ダメージを受けたとき」の効果（HR1 の続行規約。TR65 からの集合）は、1 回目が決定で止まっても、
2 回目もはたらく。v0.368 までは、決定のあとに 2 回目を失っていた（エンジンの誤り）。"""

from __future__ import annotations

import itertools
import unittest
from dataclasses import replace

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr36_v0_285 as T36
from tests import test_play_convention_tr65_v0_356 as T65
from tests import test_play_convention_tr77_v0_368 as T77
from tests.audit_games import Game, deck
from tests.convention_checks import records, snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL, MUK = T36.HD, T36.TL, T77.MUK
BOLT = UseAttack(0, 1)  # エレブーの「かみなりショック」（10 と、ひらいしんマーカーの 20）


def drained(key, *sides, energy=3):
    """ひらいしんマーカーのあるキョウのベトベトンに「かみなりショック」。"""
    state = H.build_test_state([{"active": {"card": T65.ELECTABUZZ, "energy": [T65.L] * energy}, "bench": [H.CHANSEY]},
                                {"active": {**MUK, "markers": [T65.ROD]}, "bench": [H.RATTATA]}], current_player=0, turn_number=7)
    return under(H.with_coin_results(state, *sides), key)


def split(key):
    """ひらいしんマーカーのあるドガース（［ぶんれつ］）。山札にドガース 2 枚。"""
    state = H.build_test_state([{"active": {"card": T65.ELECTABUZZ, "energy": [T65.L] * 2}, "bench": [H.CHANSEY]},
                                {"active": {"card": T36.KOFFING, "markers": [T65.ROD]}, "bench": [H.RATTATA], "deck": [T36.KOFFING, H.FIRE, T36.KOFFING, H.FIRE]}],
                               current_player=0, turn_number=7)
    return under(state, key)


def secreted(key, *sides, bench=2):
    """「どくをだす」を使った、ひらいしんマーカーのあるコクーンに「かみなりショック」。控えにキョウのベトベトン。"""
    state = H.build_test_state([{"active": {"card": T65.ELECTABUZZ, "energy": [T65.L] * 2}, "bench": [dict(MUK) for _ in range(bench)]},
                                {"active": {"card": T65.KAKUNA, "evolved_from": T65.WEEDLE, "energy": [H.GRASS] * 4, "markers": [T65.ROD]}, "bench": [H.RATTATA]}],
                               current_player=1, turn_number=6)
    return under(H.with_coin_results(apply_command(state, UseAttack(1, 0)), *sides), key)


def kinds(done, *wanted):
    return [e["kind"] for e in done.log if e["kind"] in wanted]


class RepeatedTriggerTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((check_invariants(state), s2a_problems(state), observation_problems(state)), ([], [], []))
        self.assertEqual(snap(S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state))).state), snap(state))

    def test_energy_drain_flips_twice_for_every_coin(self):
        for key in (tr(65), tr(76), tr(77)):
            for sides in itertools.product((HD, TL), repeat=2):
                with self.subTest(key=key[0], sides=sides):
                    done = T77.play(drained(key, *sides), command=BOLT)
                    self.assertEqual([side for _, side in T77.checks(done)], [side.value for side in sides])
                    self.assertEqual(len(done.players[0].active.energy), 3 - sum(side is HD for side in sides))
                    self.assertEqual(done.players[1].active.damage, 30)
                    self.audited(done)

    def test_the_second_is_carried_across_the_decision(self):
        state = drained(tr(77), HD, HD)
        final = snap(T77.play(state, command=BOLT))
        mid = apply_command(state, BOLT)
        frame = dict(mid.decision.context_value("frame"))
        self.assertEqual((frame["repeating"], [e[3] for e in frame["pending"]]), (1, [20]))
        self.audited(mid)
        while mid.decision is not None:
            mid = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(mid))).state
            mid = apply_command(mid, ResolveDecision(mid.decision.player, mid.decision.id, (mid.decision.options[0],)))
            self.audited(mid)
        self.assertEqual(snap(mid), final)

    def test_every_preflight_mode_gives_the_same_result(self):
        self.assertEqual(len({repr(snap(T77.play(drained(tr(77), HD, HD), command=BOLT, mode=mode))) for mode in PREFLIGHT_MODES}), 1)

    def test_split_is_asked_twice(self):
        done = T77.play(split(tr(77)), command=BOLT)
        self.assertEqual([len([p for p in done.players[1].bench if done.cards[p.card].card_id == T36.KOFFING]), len(kinds(done, "bench_from_deck"))], [2, 2])
        self.audited(done)

    def test_secreted_poison_works_twice(self):
        """控えのベトベトンが 1 匹でも 2 匹でも、「どくをだす」は 2 回はたらく。2 匹の順番は、返すダメージごとに持ち主が選ぶ（v0.368 の規約）。"""
        for bench, orders in ((1, 0), (2, 2)):
            with self.subTest(bench=bench):
                done = T77.play(secreted(tr(77), *[HD] * (2 * bench), bench=bench), command=BOLT)
                self.assertEqual((len(kinds(done, "secrete_poison")), len(T77.checks(done)), len(kinds(done, "energy_drain_discard"))), (2, 2 * bench, 2 * bench))
                self.assertEqual([p.damage for p in done.players[0].bench], [20] * bench)
                self.assertEqual(len(records(done, T77.ReturnedDamageOrderTest.CONV)), orders)
                self.assertEqual(len(done.players[1].active.energy), 4 - 2 * bench)
                self.audited(done)

    def test_two_holders_still_stop_without_the_order_convention(self):
        state = secreted(tr(76), HD, HD, HD, HD)
        before = snap(state)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, BOLT)
        self.assertEqual((caught.exception.code, snap(state)), (T36.C34, before))

    def test_strict_set_still_stops(self):
        for key in (C.DEFAULT_SET, tr(64)):
            with self.assertRaises(UnsupportedError) as caught:
                apply_command(drained(key, HD, HD), BOLT)
            self.assertEqual(caught.exception.code, T65.HR1)

    def test_waiting_state_is_checked(self):
        """途中の印だけ・記録のないポケモンの効果は、状態の確かめが見つける。"""
        mid = apply_command(drained(tr(77), HD, HD), BOLT)
        unrecorded = mid.clone()
        unrecorded.log = type(mid.log)(e for e in mid.log if e["kind"] != "convention_applied")
        self.assertNotEqual(check_invariants(unrecorded), [])
        bad = mid.clone()
        frame = tuple(item for item in bad.decision.context_value("frame") if item[0] != "pending")
        bad.decision = replace(bad.decision, context=tuple((k, frame if k == "frame" else v) for k, v in bad.decision.context))
        self.assertNotEqual(check_invariants(bad), [])

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局でも、2 回はたらき、監査が通る。"""
        L = T65.L
        g = Game((deck({T65.ELECTABUZZ: 4, L: 12}), deck({T36.KOFFING: 4})), ((T65.ELECTABUZZ, L, L), (T36.KOFFING,)), conventions="CS-KYUURA-PLAY-TR77@1")
        g.place(0, T65.ELECTABUZZ).place(1, T36.KOFFING).start().attach(0, L).do(UseAttack(0, 0)).answer_all().end().attach(0, L)
        done = g.do(BOLT).answer_all().state
        self.assertEqual(len(kinds(done, "bench_from_deck", "split_declined")), 2)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))


if __name__ == "__main__":
    unittest.main()
