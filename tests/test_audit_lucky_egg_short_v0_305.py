"""v0.305（docs/audit-lucky-egg-short-v0.305.md）: ログの監査（``tests/log_audit.log_problems``）の「ラッキーたまご」（PMCG6-075。「うら」なら、自分の手札からカードを 2 枚選び、
山札にもどして、よく切る）の確かめで、続行規約 PC-STATED-CARDS-SHORT@1（v0.257。TR10 からの集合）の記録がすぐ前にあれば、もどす枚数は手札のあるだけでよい。

0.296.0 の 297 局の全体のやり直しで、手札が 1 枚のときの「うら」に、監査が「ラッキーたまごで山札にもどしたカードが 1 枚（説明は 2 枚）」を 11 件・5 局出した
（docs/play-stop-rerun-v0.296.md 3 章）。どれも、すぐ前にこの規約の記録がある場面。エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``）から: 最初の手札のたねポケモン 6 枚をすべて場に出し、1 番に手札の「水」エネルギーをつけて手札を 1 枚にし、「ラッキーたまご」で「うら」を出す。
"""

from __future__ import annotations

import functools
import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, PlaceStartingPokemon, ResolveDecision, UseAttack, apply_command, new_game
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import UnsupportedError
from tests import helpers as H
from tests.log_audit import log_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
LUCKY = "PMCG6-075"
BASICS = (LUCKY, H.RATTATA, H.MACHOP, H.DRATINI)
DECK0 = [card for card in BASICS for _ in range(4)] + [H.WATER] * 44
DECK1 = [H.RATTATA] * 4 + [H.WATER] * 56
TR45 = "CS-KYUURA-PLAY-TR45@1"
CONV = "PC-STATED-CARDS-SHORT"
NEEDLE = "ラッキーたまごで山札にもどしたカード"


def opening(state):
    hand = [state.cards[u].card_id for u in state.players[0].hand]
    return state.mulligan_rounds == () and sum(hand.count(card) for card in BASICS) == 6 and LUCKY in hand


@functools.lru_cache(maxsize=None)
def seed():
    return H.find_seed(DECK0, DECK1, opening, limit=40000)


def tails(conventions=TR45):
    """1 番に、手札 1 枚で「ラッキーたまご」の「うら」を出したところ（決定を待っている）。"""
    state = new_game(DECK0, DECK1, seed(), **({"conventions": conventions} if conventions else {}))
    basics = H.basics_in_hand(state, 0)
    active = next(u for u in basics if state.cards[u].card_id == LUCKY)
    state = apply_command(state, PlaceStartingPokemon(0, active, tuple(u for u in basics if u != active)))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", H.RATTATA)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.WATER)[0], state.players[0].active.card))
    return apply_command(H.with_coin_results(state, CoinSide.TAILS), UseAttack(0, 0))


def returned():
    state = tails()
    return apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))


def rewritten(state, change):
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    change(log, next(i for i, e in enumerate(log) if e.get("convention") == CONV))
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


class LuckyEggShortAuditTest(unittest.TestCase):
    def test_engine_returns_what_there_is(self):
        """前提（エンジンの動作。v0.257 から変えていない）: TR45 では規約の記録のあと手札の 1 枚をもどす。既定の集合では止める。"""
        done = returned()
        record = next(e for e in done.log if e.get("convention") == CONV)
        self.assertEqual((record["required"], record["available"], record["processed"], record["source"]), (2, 1, 1, f"{LUCKY}#0"))
        index = done.log.index(record)
        self.assertEqual((done.log[index + 1]["kind"], len(done.log[index + 1]["cards"])), ("hand_to_deck", 1))
        with self.assertRaises(UnsupportedError):
            tails(conventions=None)

    def test_audit_accepts_the_short_return(self):
        done = returned()
        self.assertEqual(log_problems(done), [])
        self.assertEqual(s2a_problems(done), [])

    def test_audit_detects_tampering(self):
        def drop(log, i):
            log.pop(i)

        def edit(**fields):
            return lambda log, i: log[i].update(fields)

        for label, change in (("record_dropped", drop), ("other_source", edit(source="PMCG6-075#1")), ("other_required", edit(required=3)),
                              ("other_player", edit(player=1, target_owner=1)), ("other_available", edit(available=2, processed=2))):
            with self.subTest(label=label):
                self.assertTrue([p for p in log_problems(rewritten(returned(), change)) if NEEDLE in p], label)

    def test_audit_reads_the_record(self):
        audit = (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8")
        self.assertIn('if len(e["cards"]) != effect.count and not short:', audit)

    def test_document(self):
        doc = (ROOT / "docs" / "audit-lucky-egg-short-v0.305.md").read_text(encoding="utf-8")
        for word in (CONV, "PMCG6-075", "11 件", "play-stop-rerun-v0.296.md", "play-convention-tr10-v0.257.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-lucky-egg-short-v0.305.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
