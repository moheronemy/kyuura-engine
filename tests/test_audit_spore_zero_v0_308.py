"""v0.308（docs/audit-spore-zero-v0.308.md）: ログの監査（``tests/log_audit.log_problems``）の、ワタッコ（neo3-007）の「しんかのほうし」の山札を切るログの確かめで、
続行規約 PC-UP-TO-ZERO-CHOICE@1（v0.258。TR11 からの集合。「しんかのほうし」は「進化させずに、山札を切る」）の記録を読む。

0.296.0 の 297 局の全体のやり直しで、監査が「しんかのほうしの山札を切ったログ ['shuffle'] が、山札を見たあと・すべての進化のあとの 1 回ではない」を 1 件出した
（docs/play-stop-rerun-v0.296.md 3 章）。選べるポケモンがいるのに 0 匹を選び、規約の記録のあとに山札を切った場面。エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``。集合 CS-KYUURA-PLAY-TR45@1）から: ハネッコ（neo1-005）をバトル場とベンチに出し、バトル場を 3 番にポポッコ、5 番にワタッコに進化させ、
「しんかのほうし」でベンチのハネッコを選べるのに 0 匹を答える。
"""

from __future__ import annotations

import functools
import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, EvolvePokemon, PlaceStartingPokemon, ResolveDecision, UseAttack, apply_command, new_game
from kyuura_engine.errors import UnsupportedError
from tests import helpers as H
from tests.log_audit import log_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR45 = "CS-KYUURA-PLAY-TR45@1"
CONV = "PC-UP-TO-ZERO-CHOICE"
HOPPIP, SKIPLOOM, JUMPLUFF = "neo1-005", "neo3-003", "neo3-007"
DECK0 = [HOPPIP] * 4 + [SKIPLOOM] * 4 + [JUMPLUFF] * 4 + [H.GRASS] * 48
DECK1 = [H.CHANSEY] * 4 + [H.WATER] * 56
NEEDLE = "しんかのほうしの山札を切ったログ"


def opening(state):
    hand = [state.cards[u].card_id for u in state.players[0].hand]
    return state.mulligan_rounds == () and hand.count(HOPPIP) >= 2 and SKIPLOOM in hand and JUMPLUFF in hand and H.GRASS in hand


@functools.lru_cache(maxsize=None)
def seed():
    return H.find_seed(DECK0, DECK1, opening, limit=40000)


def spore(conventions=TR45):
    """5 番に「しんかのほうし」を宣言したところ（選ぶ決定を待っている）。"""
    state = new_game(DECK0, DECK1, seed(), **({"conventions": conventions} if conventions else {}))
    hoppips = H.uids(state, 0, "hand", HOPPIP)
    state = apply_command(state, PlaceStartingPokemon(0, hoppips[0], (hoppips[1],)))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", H.CHANSEY)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    pid = state.players[0].active.pokemon_id
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.GRASS)[0], state.players[0].active.card))
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", SKIPLOOM)[0], pid))
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", JUMPLUFF)[0], pid))
    return apply_command(state, UseAttack(0, 0))


def chose_none(conventions=TR45):
    state = spore(conventions)
    return apply_command(state, ResolveDecision(0, state.decision.id, ()))


def rewritten(state, change):
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    change(log, next(i for i, e in enumerate(log) if e.get("convention") == CONV))
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


class SporeZeroAuditTest(unittest.TestCase):
    def test_engine_shuffles_after_the_record(self):
        """前提（エンジンの動作。v0.258 から変えていない）: TR45 では記録のあと、進化させずに山札を切る。既定の集合では止める。"""
        state = spore()
        self.assertEqual(len(state.decision.options), 1)  # ベンチのハネッコを選べる
        done = chose_none()
        i = next(i for i, e in enumerate(done.log) if e.get("convention") == CONV)
        self.assertEqual(done.log[i]["available"], 1)
        self.assertEqual((done.log[i + 1]["kind"], done.log[i + 1]["effect"]), ("shuffle", f"{JUMPLUFF}#0"))
        self.assertFalse([e for e in done.log if e["kind"] == "evolve" and e.get("effect")])
        with self.assertRaises(UnsupportedError):
            chose_none(conventions=None)

    def test_audit_accepts_the_record(self):
        done = chose_none()
        self.assertEqual(log_problems(done), [])
        self.assertEqual(s2a_problems(done), [])

    def test_audit_detects_tampering(self):
        def after(log, i):
            log.insert(i + 1, log.pop(i))  # 記録を山札を切るログのあとに動かす

        for label, change in (("record_dropped", lambda log, i: log.pop(i)), ("record_after_shuffle", after),
                              ("other_player", lambda log, i: log[i].update(player=1)), ("other_available", lambda log, i: log[i].update(available=2)),
                              ("twice", lambda log, i: log.insert(i, dict(log[i])))):
            with self.subTest(label=label):
                self.assertTrue([p for p in log_problems(rewritten(chose_none(), change)) if NEEDLE in p], label)

    def test_audit_reads_the_record(self):
        audit = (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8")
        self.assertIn("(not targets and shuffles and not zero_ok)", audit)

    def test_document(self):
        doc = (ROOT / "docs" / "audit-spore-zero-v0.308.md").read_text(encoding="utf-8")
        for word in (CONV, JUMPLUFF, "1 件", "play-stop-rerun-v0.296.md", "play-convention-tr11-v0.258.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-spore-zero-v0.308.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
