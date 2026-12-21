"""v0.302（docs/audit-retreat-wild-growth-v0.302.md）: ログの監査（``tests/log_audit.log_problems``）で、にげるときにトラッシュしたエネルギーの個数を数えるとき、メガニウム
（neo1-014）の［おいしげる］（v0.85。自分の場の「草」ポケモンについている「草」エネルギーカードは、「草」2 個ぶんとしてはたらく）を数えに入れる。

0.296.0 の 297 局の全体のやり直しで、メガニウム（にげるエネルギー 3）が「炎」1 枚・「草」1 枚（「草」2 個）をトラッシュしてにげた番に、監査が「トラッシュした 2 個が、にげる
エネルギーの範囲 3〜3 にない」を 1 件出した（docs/play-stop-rerun-v0.296.md 3 章）。エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``）から: 1 番にモンジャラ（「草」。にげるエネルギー 2）に「草」エネルギーをつけ、ベンチのチコリータを 3 番にベイリーフ、5 番にメガニウムに
進化させ、5 番にモンジャラが「草」1 枚（2 個）をトラッシュしてにげる。
"""

from __future__ import annotations

import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, EvolvePokemon, PlaceStartingPokemon, Retreat, apply_command, new_game
from kyuura_engine.errors import IllegalActionError
from tests import helpers as H
from tests.log_audit import log_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TANGELA, CHIKORITA, BAYLEEF, MEGANIUM = "PMCG1-007", "neo1-002", "neo1-009", "neo1-014"
DECK0 = [TANGELA] * 4 + [CHIKORITA] * 4 + [BAYLEEF] * 4 + [MEGANIUM] * 4 + [H.GRASS] * 44
DECK1 = [H.RATTATA] * 4 + [H.WATER] * 56
NEEDLE = "にげるエネルギーの範囲"


def opening(state):
    hand = [state.cards[u].card_id for u in state.players[0].hand]
    return state.mulligan_rounds == () and all(card in hand for card in (TANGELA, CHIKORITA, BAYLEEF, MEGANIUM, H.GRASS))


def board(evolve_to_meganium=True):
    """5 番の、にげる前の状態（ベンチはベイリーフか、メガニウム）。"""
    state = new_game(DECK0, DECK1, H.find_seed(DECK0, DECK1, opening))
    state = apply_command(state, PlaceStartingPokemon(0, H.uids(state, 0, "hand", TANGELA)[0], (H.uids(state, 0, "hand", CHIKORITA)[0],)))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", H.RATTATA)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.GRASS)[0], state.players[0].active.card))
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    bench = state.players[0].bench[0].pokemon_id
    state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", BAYLEEF)[0], bench))
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    if evolve_to_meganium:
        state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", MEGANIUM)[0], bench))
    return state


def retreat(state):
    return apply_command(state, Retreat(0, tuple(state.players[0].active.energy), state.players[0].bench[0].card))


class RetreatWildGrowthAuditTest(unittest.TestCase):
    def test_engine_counts_the_grass_card_as_two(self):
        """前提（エンジンの動作。v0.85 から変えていない）: メガニウムがいれば「草」1 枚でにげるエネルギー 2 を払える。ベイリーフのままでは払えない。"""
        done = retreat(board())
        event = next(e for e in done.log if e["kind"] == "retreat")
        self.assertEqual((len(event["discarded"]), done.cards[done.players[0].active.card].card_id), (1, MEGANIUM))
        with self.assertRaises(IllegalActionError):
            retreat(board(evolve_to_meganium=False))

    def test_audit_accepts_the_retreat(self):
        self.assertEqual(log_problems(retreat(board())), [])

    def test_audit_finds_the_retreat_without_meganium(self):
        """メガニウムへの進化を「にげる」のあとに動かすと、にげるときのログから組み立てた場に［おいしげる］がなく、「草」1 枚は 1 個（にげるエネルギー 2 に足りない）。"""
        done = retreat(board())
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        evolve = next(i for i, e in enumerate(log) if e["kind"] == "evolve" and e.get("to_card_id") == MEGANIUM)
        moved = log.pop(evolve)
        at = next(i for i, e in enumerate(log) if e["kind"] == "retreat")
        log[at]["new_active"] = moved["from_card"]  # にげるときのベンチのいちばん上のカード（ベイリーフ）
        log.insert(at + 1, moved)
        bad.log = tuple(MappingProxyType(e) for e in log)
        self.assertTrue([p for p in log_problems(bad) if NEEDLE in p])

    def test_audit_reads_the_power(self):
        audit = (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8")
        self.assertIn("working_continuous(holder, E.DoubleTypeEnergyCards)}", audit)

    def test_document(self):
        doc = (ROOT / "docs" / "audit-retreat-wild-growth-v0.302.md").read_text(encoding="utf-8")
        for word in ("neo1-014", "おいしげる", "1 件", "play-stop-rerun-v0.296.md", "entry-powers-energy-lifecycle-v0.85.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-retreat-wild-growth-v0.302.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
