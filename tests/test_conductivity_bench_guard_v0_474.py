"""v0.474（docs/conductivity-bench-guard-v0.474.md）: 控えのポケモンにエネルギーカードをつけて、相手のわるいデンリュウの［かんでん］のダメージを受けるとき、控えのタケシのサイドンの［ベンチガード］を使うかを聞く
（エンジンの未対応の直し。どの規約集合でも同じ動作）。"""

from __future__ import annotations

import unittest
from dataclasses import replace

from kyuura_engine import AttachEnergy, EvolvePokemon, Phase, ResolveDecision, UnsupportedError, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from kyuura_engine.decisions import BENCH_GUARD
from tests import helpers as H
from tests import test_bench_guard_entry_v0_371 as T371
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

W, L = H.WATER, H.LIGHTNING
RHYDON, pick, damages, since = T371.RHYDON, T371.pick, T371.damages, T371.since
MAREEP, DARK_FLAAFFY, DARK_AMPHAROS = "neo1-038", "neo4-044", "neo4-046"
AMPHAROS = {"card": DARK_AMPHAROS, "evolved_from": [MAREEP, DARK_FLAAFFY], "played_turn": 2, "evolved_turn": 6}
KABUTO = {"card": H.KABUTO, "evolved_from": H.MYSTERIOUS_FOSSIL, "played_turn": 1, "evolved_turn": 3}


def board(bench=(H.RATTATA, RHYDON), *, active=H.CHANSEY, key=C.DEFAULT_SET, hand=(W,), theirs=(AMPHAROS,)):
    state = H.build_test_state([{"active": active, "bench": list(bench), "hand": list(hand), "deck": [W] * 12}, {"active": H.CHANSEY, "bench": list(theirs), "deck": [W] * 12}], turn_number=7)
    return under(state, key)


def attach(state, target=None, card=W):
    target = state.players[0].bench[0] if target is None else target
    return apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", card)[0], target.card))


class ConductivityGuardTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((check_invariants(state), s2a_problems(state), observation_problems(state)), ([], [], []))
        self.assertEqual(snap(S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state))).state), snap(state))

    def asked(self, state, **options):
        mid = attach(state, **options)
        self.assertEqual((mid.decision.kind, mid.decision.player, mid.decision.min_choices), (BENCH_GUARD, 0, 0))
        self.audited(mid)
        return mid

    def test_use_or_not(self):
        for key in (C.DEFAULT_SET, tr(145)):
            for use, expected in ((False, [10, 0]), (True, [0, 10])):
                with self.subTest(key=key[0], use=use):
                    mid = self.asked(board(key=key))
                    self.assertEqual((mid.decision.options, mid.decision.max_choices), ((mid.players[0].bench[1].pokemon_id,), 1))
                    done = pick(mid, *(mid.decision.options if use else ()))
                    self.assertEqual((damages(done), len(done.players[0].bench[0].energy), done.phase, done.decision), (expected, 1, Phase.MAIN, None))
                    self.audited(done)

    def test_two_rhydon(self):
        """10 ダメージなので、かわりに受けるのは 1 匹だけ。サイドンにつけるなら、もう 1 匹のサイドンを使える。"""
        mid = self.asked(board((RHYDON, RHYDON)))
        self.assertEqual((mid.decision.options, mid.decision.max_choices), ((mid.players[0].bench[1].pokemon_id,), 1))
        self.assertEqual(damages(pick(mid, *mid.decision.options)), [0, 10])
        mid = self.asked(board((H.RATTATA, RHYDON, RHYDON)))
        self.assertEqual((len(mid.decision.options), mid.decision.max_choices), (2, 1))

    def test_nothing_is_asked(self):
        """対戦ポケモンにつける・使えるサイドンがいない・［かんでん］がないなら、聞かない。"""
        for name, state, target in (("active", board(), "active"), ("no_guard", board((H.RATTATA,)), None), ("own_only", board((RHYDON,)), None), ("no_power", board(theirs=(H.CHANSEY,)), None)):
            with self.subTest(name=name):
                done = attach(state, state.players[0].active if target else None)
                self.assertIsNone(done.decision)
                self.assertEqual(sum(damages(done)) + done.players[0].active.damage, 0 if name == "no_power" else 10)
                self.audited(done)

    def test_reduced_to_zero_is_not_asked(self):
        """［カブトアーマー］で 0 になるダメージには、［ベンチガード］を使えない。"""
        done = attach(board((KABUTO, RHYDON)))
        self.assertEqual((done.decision, damages(done)), (None, [0, 0]))
        self.audited(done)

    def test_guard_can_save_or_knock_out(self):
        weak = board(({"card": H.RATTATA, "damage": 20}, RHYDON))
        mid = self.asked(weak)
        self.assertEqual((damages(pick(mid, *mid.decision.options)), since(mid, pick(mid), "knock_out")), ([20, 10], ["knock_out"]))
        self.audited(pick(mid))
        tired = self.asked(board((H.RATTATA, {**RHYDON, "damage": 70})))
        done = pick(tired, *tired.decision.options)
        self.assertEqual(since(tired, done, "bench_guard", "knock_out"), ["bench_guard", "knock_out"])
        self.audited(done)

    def test_waiting_decision_is_checked(self):
        mid = attach(board())
        for label, change in (("options", {"options": (99,)}), ("max", {"max_choices": 2}), ("player", {"player": 1})):
            with self.subTest(label=label):
                bad = mid.clone()
                bad.decision = replace(bad.decision, **change)
                self.assertNotEqual(check_invariants(bad), [])

    def test_rainbow_energy_is_still_unsupported(self):
        """レインボーエネルギー自身の 10 ダメージは、今までどおりエンジンの未対応。"""
        with self.assertRaises(UnsupportedError) as caught:
            attach(board(hand=(H.RAINBOW_ENERGY,)), card=H.RAINBOW_ENERGY)
        self.assertEqual(caught.exception.code, "UNSUPPORTED_BENCH_GUARD_OUTSIDE_ATTACK")

    def game(self, use):
        """正式な対戦開始からの局: 相手のわるいデンリュウと、自分の控えのサイドンがそろった番に、控えのコラッタにエネルギーをつける。"""
        g = Game((deck({H.CHANSEY: 4, H.BROCKS_RHYHORN: 4, H.BROCKS_RHYDON: 4, H.RATTATA: 4}), deck({MAREEP: 4, DARK_FLAAFFY: 4, DARK_AMPHAROS: 4})),
                 ((H.CHANSEY, H.BROCKS_RHYHORN, H.BROCKS_RHYDON, H.RATTATA), (MAREEP, DARK_FLAAFFY, DARK_AMPHAROS)), conventions="CS-KYUURA-PLAY-TR145@1")
        g.place(0, H.CHANSEY, (H.RATTATA, H.BROCKS_RHYHORN)).place(1, MAREEP).start().end(2)
        g.do(EvolvePokemon(0, g.uid(0, H.BROCKS_RHYDON), g.state.players[0].bench[1].pokemon_id)).end().evolve(1, DARK_FLAAFFY).end(2).evolve(1, DARK_AMPHAROS).end()
        g.do(AttachEnergy(0, g.uid(0, W), g.state.players[0].bench[0].card))
        return g.answer(g.state.decision.options if use else ()).end().state

    def test_log_audit_from_the_start(self):
        for use, expected in ((True, [0, 10]), (False, [10, 0])):
            with self.subTest(use=use):
                done = self.game(use)
                self.assertEqual(damages(done), expected)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        done = self.game(True)
        at = lambda log, kind: position(log, kind=kind)
        for label, change in (("amount", lambda log: log[at(log, "conductivity")].update(amount=10, total_damage=10)), ("no_guard", lambda log: log.pop(at(log, "bench_guard"))),
                              ("other_guard", lambda log: log[at(log, "conductivity")].update(bench_guard=((99, 10),))),
                              ("not_written", lambda log: log[at(log, "conductivity")].pop("bench_guard"))):
            with self.subTest(label=label):
                self.assertTrue(log_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
