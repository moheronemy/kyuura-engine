"""v0.313（docs/audit-texture-magic-v0.313.md）: ログの監査（``tests/log_audit.log_problems``）で、かっこいいポリゴン（PR1-023）の「テクスチャーマジック」（相手に弱点があれば、それを
好きな色に変えてよい。自分の抵抗力も、好きな色に変えてよい）の続く効果を、1 回のワザで 1 つまでではなく、相手の弱点 → 自分の抵抗力の 1 回ずつまでとして確かめる。

0.308.0 の全デッキの対戦（2,144 局）の監査で、「1 回のワザで persistent_effect_added が 2 回」が 3 件・3 局出た。どれも、両方を変えた「テクスチャーマジック」。エンジンの動作は変えない
（テストの側の直し）。

正式な対戦開始（``new_game``。集合 CS-KYUURA-PLAY-TR45@1）から: 1 番に無色2個エネルギー、3 番に「水」エネルギーをつけて「テクスチャーマジック」を使う（相手はワンリキー）。
"""

from __future__ import annotations

import functools
import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, PlaceStartingPokemon, ResolveDecision, UseAttack, apply_command, new_game
from tests import helpers as H
from tests.log_audit import log_problems, observation_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORYGON, DCE = "PR1-023", H.DOUBLE_COLORLESS_ENERGY
DECK0 = [PORYGON] * 4 + [DCE] * 4 + [H.WATER] * 52
DECK1 = [H.MACHOP] * 4 + [H.FIGHTING] * 56
NEEDLE = "1 回のテクスチャーマジックの効果"
WEAKNESS, RESISTANCE = ("weakness_change", 1), ("resistance_change", 0)


def opening(state):
    mine, theirs = ([state.cards[u].card_id for u in p.hand] for p in state.players)
    return state.mulligan_rounds == () and PORYGON in mine and DCE in mine and H.WATER in mine and H.MACHOP in theirs


@functools.lru_cache(maxsize=None)
def magic(weakness: bool = True, resistance: bool = True):
    """3 番の「テクスチャーマジック」のあと。``weakness``・``resistance`` は、相手の弱点・自分の抵抗力を変えるか。"""
    state = new_game(DECK0, DECK1, H.find_seed(DECK0, DECK1, opening, limit=40000), conventions="CS-KYUURA-PLAY-TR45@1")
    state = apply_command(state, PlaceStartingPokemon(0, H.uids(state, 0, "hand", PORYGON)[0], ()))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", H.MACHOP)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", DCE)[0], state.players[0].active.card))
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.WATER)[0], state.players[0].active.card))
    state = apply_command(state, UseAttack(0, 0))
    for change in (weakness, resistance):
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:1] if change else ()))
    return state


def added(state):
    return [(e["persistent_effect"], e["player"]) for e in state.log if e["kind"] == "persistent_effect_added"]


def rewritten(state, change):
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    change(log, [i for i, e in enumerate(log) if e["kind"] == "persistent_effect_added"])
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


class TextureMagicAuditTest(unittest.TestCase):
    CASES = {(True, True): [WEAKNESS, RESISTANCE], (True, False): [WEAKNESS], (False, True): [RESISTANCE], (False, False): []}

    def test_engine_adds_up_to_two_effects(self):
        """前提（エンジンの動作。v0.88 から変えていない）。"""
        for args, expected in self.CASES.items():
            with self.subTest(args=args):
                self.assertEqual(added(magic(*args)), expected)

    def test_audits_accept_each_case(self):
        for args in self.CASES:
            with self.subTest(args=args):
                done = magic(*args)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        def twice(log, at):
            log.insert(at[0], dict(log[at[0]]))

        def reversed_order(log, at):
            log[at[0]], log[at[1]] = log[at[1]], log[at[0]]

        def other_player(log, at):
            log[at[1]]["player"] = 1

        for change in (twice, reversed_order, other_player):
            with self.subTest(change=change.__name__):
                self.assertTrue([p for p in log_problems(rewritten(magic(), change)) if NEEDLE in p])

    def test_document(self):
        doc = (ROOT / "docs" / "audit-texture-magic-v0.313.md").read_text(encoding="utf-8")
        for word in (PORYGON, "テクスチャーマジック", "3 件", "2,144 局", "persistent_effect_added"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-texture-magic-v0.313.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
