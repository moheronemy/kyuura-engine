"""v0.298（docs/audit-zero-bench-choice-v0.298.md）: ログの監査（``tests/log_audit.log_problems``）の、タケシのイワーク（GD1-010）の「ちていいどう」（相手の控えポケモンから
最大2匹を選び、それぞれに 20 ダメージ）の確かめで、続行規約 PC-UP-TO-ZERO-CHOICE@1（v0.258。TR11 からの集合）の 0 匹の記録があれば、ダメージを受けた控えが 0 匹でよい。

0.296.0 の 297 局の全体のやり直しで、0 匹を選んだ場面に、監査が「ダメージを受けたポケモン [] が、相手の控えの 1〜2 匹ではない」を 5 件・2 局出した
（docs/play-stop-rerun-v0.296.md 3 章）。エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``。集合 CS-KYUURA-PLAY-TR45@1）から: 5 番にタケシのイワークが「ちていいどう」を使い、相手の控え 1 匹のうち 0 匹・1 匹を選ぶ。控えのない局も。
"""

from __future__ import annotations

import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, PlaceStartingPokemon, ResolveDecision, UseAttack, apply_command, new_game
from tests import helpers as H
from tests.log_audit import log_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
ONIX = "GD1-010"
SET = "CS-KYUURA-PLAY-TR45@1"
DECK0 = [ONIX] * 4 + [H.FIGHTING] * 56
DECK1 = [H.DRATINI] * 4 + [H.WATER] * 56
CODE = "UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE"


def opening(state):
    mine = [state.cards[u].card_id for u in state.players[0].hand]
    theirs = [state.cards[u].card_id for u in state.players[1].hand]
    return state.mulligan_rounds == () and ONIX in mine and mine.count(H.FIGHTING) >= 3 and theirs.count(H.DRATINI) >= 2


def earth_move(bench=True):
    """5 番にタケシのイワークの「ちていいどう」を宣言した状態（控えがいれば、選ぶ決定を待っている）。"""
    state = new_game(DECK0, DECK1, H.find_seed(DECK0, DECK1, opening), conventions=SET)
    state = apply_command(state, PlaceStartingPokemon(0, H.uids(state, 0, "hand", ONIX)[0], ()))
    dratini = H.uids(state, 1, "hand", H.DRATINI)
    state = apply_command(state, PlaceStartingPokemon(1, dratini[0], tuple(dratini[1:2]) if bench else ()))
    state = H.finish_setup(state, janken_winner=0)
    for turn in range(3):
        state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.FIGHTING)[0], state.players[0].active.card))
        if turn < 2:
            state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    return apply_command(state, UseAttack(0, 1))


def choose(state, count):
    decision = state.decision
    return apply_command(state, ResolveDecision(0, decision.id, tuple(decision.options[:count])))


def zero_record(state):
    return [e for e in state.log if e["kind"] == "convention_applied" and e.get("code") == CODE]


def tampered(state, change):
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    change(log)
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


class EarthMoveAuditTest(unittest.TestCase):
    def test_zero_choice_is_recorded_and_accepted(self):
        done = choose(earth_move(), 0)
        self.assertEqual([(e["player"], e["available"]) for e in zero_record(done)], [(0, 1)])
        self.assertFalse([e for e in done.log if e["kind"] == "damage" and e["turn"] == 5])
        self.assertEqual(log_problems(done), [])
        self.assertEqual(s2a_problems(done), [])

    def test_one_target_and_no_bench_are_unchanged(self):
        one = choose(earth_move(), 1)
        self.assertEqual(len([e for e in one.log if e["kind"] == "damage" and e["turn"] == 5]), 1)
        self.assertEqual(zero_record(one), [])
        self.assertEqual(log_problems(one), [])
        none = earth_move(bench=False)
        self.assertIsNone(none.decision)
        self.assertEqual(zero_record(none), [])
        self.assertEqual(log_problems(none), [])

    def test_audit_detects_tampering(self):
        done = choose(earth_move(), 0)
        one = choose(earth_move(), 1)

        def drop(log):
            log[:] = [e for e in log if e.get("code") != CODE]

        def edit(**fields):
            return lambda log: next(e for e in log if e.get("code") == CODE).update(fields)

        def damage_after_zero(log):
            hit = next(dict(e) for e in one.log if e["kind"] == "damage" and e["turn"] == 5)
            index = next(i for i, e in enumerate(log) if e.get("code") == CODE)
            log.insert(index + 1, hit)

        for label, bad in (("record_dropped", tampered(done, drop)), ("wrong_available", tampered(done, edit(available=2))),
                           ("wrong_player", tampered(done, edit(player=1))), ("damage_after_zero", tampered(done, damage_after_zero))):
            with self.subTest(label=label):
                self.assertTrue([p for p in log_problems(bad) if ONIX in p], label)

    def test_audit_reads_the_record(self):
        audit = (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8")
        self.assertIn('x.get("convention") in ZERO_CHOICE_RULES and x.get("code") == "UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE"', audit)

    def test_document(self):
        doc = (ROOT / "docs" / "audit-zero-bench-choice-v0.298.md").read_text(encoding="utf-8")
        for word in ("PC-UP-TO-ZERO-CHOICE", "GD1-010", "5 件", "play-stop-rerun-v0.296.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-zero-bench-choice-v0.298.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
