"""v0.314（docs/audit-entry-bench-full-v0.314.md）: ログの監査（``tests/log_audit.log_problems``）で、わるいカイリュー（PMCG4-053）の［てしたをよぶ］（場に出た時に 1 度だけ、自分の
山札からポケモンカード(進化カード以外)を最大 2 枚、自分のベンチに出す）は、続行規約 PC-POWER-ZERO-CARDS@1（v0.259。TR12 からの集合）のある対戦でベンチに空きがなければ、使う機会がない。

0.308.0 の全デッキの対戦（2,144 局）の監査で、「場に出たときの特殊能力 … を使うかの答えが … の前にない」が 5 件・1 局出た。どれも、ベンチが 5 匹のとき。エンジンの動作は変えない
（テストの側の直し）。

正式な対戦開始（``new_game``。集合 CS-KYUURA-PLAY-TR45@1）から: ミニリュウをバトル場に出し、3 番・5 番に進化させる。ベンチが 5 匹の局と 4 匹の局を作る。
"""

from __future__ import annotations

import functools
import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import EndTurn, EvolvePokemon, PlaceStartingPokemon, PlayBasicToBench, ResolveDecision, apply_command, new_game
from tests import helpers as H
from tests.log_audit import log_problems, observation_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
DRATINI, DRAGONAIR, DRAGONITE = "PMCG4-051", "PMCG4-052", "PMCG4-053"
BASICS = (DRATINI, H.RATTATA, H.MACHOP, H.CHANSEY, H.PIKACHU, H.HITMONCHAN)
DECK0 = [c for c in (*BASICS, DRAGONAIR, DRAGONITE) for _ in range(4)] + [H.WATER] * 28
DECK1 = [H.CHANSEY] * 4 + [H.WATER] * 56
NEEDLE = "場に出たときの特殊能力 PMCG4-053@power0 を使うかの答えが"


@functools.lru_cache(maxsize=None)
def seed():
    def opening(state):
        hand = [state.cards[u].card_id for u in state.players[0].hand]
        return (state.mulligan_rounds == () and sum(c in BASICS for c in hand) == 5 and DRATINI in hand and DRAGONAIR in hand and DRAGONITE in hand
                and H.CHANSEY in [state.cards[u].card_id for u in state.players[1].hand] and lucky(state))
    return H.find_seed(DECK0, DECK1, opening, limit=200000)


def lucky(state):
    """1 番に引くカードがたねポケモン（ベンチに出して 5 匹にする）。"""
    try:
        return any(state.cards[u].card_id in BASICS for u in start(state).players[0].hand)
    except StopIteration:
        return False


def start(state):
    mine = H.basics_in_hand(state, 0)
    active = next(u for u in mine if state.cards[u].card_id == DRATINI)
    state = apply_command(state, PlaceStartingPokemon(0, active, tuple(u for u in mine if u != active)))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", H.CHANSEY)[0], ()))
    return H.finish_setup(state, janken_winner=0)


@functools.lru_cache(maxsize=None)
def entered(full: bool):
    """5 番にわるいカイリューに進化させたところ。``full`` なら、先にたねポケモンを出してベンチを 5 匹にする。"""
    state = start(new_game(DECK0, DECK1, seed(), conventions="CS-KYUURA-PLAY-TR45@1"))
    pid = state.players[0].active.pokemon_id
    if full:
        state = apply_command(state, PlayBasicToBench(0, next(u for u in state.players[0].hand if state.cards[u].card_id in BASICS)))
    for card in (DRAGONAIR, DRAGONITE):
        state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
        state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", card)[0], pid))
    return state


def ended(state):
    if state.decision is not None:
        state = apply_command(state, ResolveDecision(0, state.decision.id, ()))
    return apply_command(state, EndTurn(0))


class EntryBenchFullAuditTest(unittest.TestCase):
    def test_engine_offers_only_with_space(self):
        """前提（エンジンの動作。v0.259 から変えていない）。"""
        full, space = entered(True), entered(False)
        self.assertEqual((len(full.players[0].bench), full.decision), (5, None))
        self.assertEqual((len(space.players[0].bench), space.decision.kind), (4, "entry_power"))

    def test_audits_accept_both(self):
        for full in (True, False):
            with self.subTest(full=full):
                done = ended(entered(full))
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_still_detects_a_missing_answer(self):
        """ベンチに空きがあるのに答えのログがなければ、今までどおり見つける。"""
        done = ended(entered(False))
        bad = done.clone()
        bad.log = tuple(MappingProxyType(dict(e)) for e in done.log if e["kind"] != "entry_power_declined")
        self.assertLess(len(bad.log), len(done.log))
        self.assertTrue([p for p in log_problems(bad) if NEEDLE in p])

    def test_document(self):
        doc = (ROOT / "docs" / "audit-entry-bench-full-v0.314.md").read_text(encoding="utf-8")
        for word in (DRAGONITE, "PC-POWER-ZERO-CARDS", "5 件", "2,144 局", "play-convention-tr12-v0.259.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-entry-bench-full-v0.314.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
