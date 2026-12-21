"""v0.312（docs/audit-aroma-zero-v0.312.md）: フシギソウ（SI-008）の「ふしぎなかおり」（お互いのプレイヤーは、それぞれコインを投げる。「おもて」を出したプレイヤーは、自分の場の
ポケモンにのっているダメージカウンターを、最大 3 つとりのぞく）で、続行規約 PC-UP-TO-ZERO-CHOICE@1（v0.258。TR11 からの集合）により 0 個を選んだ場面を、監査で受け入れる。

0.308.0 の全デッキの対戦（2,144 局）の監査で、ログの監査が「とりのぞけるのに 1 つもとりのぞいていない」を 6 件・5 局、規約の記録の監査が「0 を選んだ規約の記録 … が、決定の形・
あとの処理と合わない」を 1 件出した（使ったプレイヤーの 0 個の記録のすぐあとが、相手プレイヤーのとりのぞき）。エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``。集合 CS-KYUURA-PLAY-TR45@1）から: 2 番にワンリキーの攻撃、3 番に「はっぱカッター」でおたがいにダメージをのせ、5 番に「ふしぎなかおり」で 2 人とも「おもて」。
"""

from __future__ import annotations

import functools
import itertools
import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, EvolvePokemon, PlaceStartingPokemon, ResolveDecision, UseAttack, apply_command, new_game
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.log_audit import _heal_allocations, log_problems, observation_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
BULBASAUR, IVYSAUR = "PMCG1-001", "SI-008"
DECK0 = [BULBASAUR] * 4 + [IVYSAUR] * 4 + [H.GRASS] * 52
DECK1 = [H.MACHOP] * 4 + [H.FIGHTING] * 56
CONV = "PC-UP-TO-ZERO-CHOICE"
NONE, RECORD, S2A = "1 つもとりのぞいていない", "0 個を選んだ規約の記録", "0 を選んだ規約の記録"


def opening(state):
    mine, theirs = ([state.cards[u].card_id for u in p.hand] for p in state.players)
    return state.mulligan_rounds == () and BULBASAUR in mine and IVYSAUR in mine and mine.count(H.GRASS) >= 2 and H.MACHOP in theirs and H.FIGHTING in theirs


def attach(state, player, card):
    return apply_command(state, AttachEnergy(player, H.uids(state, player, "hand", card)[0], state.players[player].active.card))


@functools.lru_cache(maxsize=None)
def aroma(zero: tuple[int, ...]):
    """5 番の「ふしぎなかおり」（2 人とも「おもて」）のあと。``zero`` のプレイヤーは 0 個、ほかは 1 個以上をとりのぞく。"""
    state = new_game(DECK0, DECK1, H.find_seed(DECK0, DECK1, opening, limit=40000), conventions="CS-KYUURA-PLAY-TR45@1")
    state = apply_command(state, PlaceStartingPokemon(0, H.uids(state, 0, "hand", BULBASAUR)[0], ()))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", H.MACHOP)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    state = apply_command(attach(state, 0, H.GRASS), EndTurn(0))
    state = apply_command(attach(state, 1, H.FIGHTING), UseAttack(1, 0))
    state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", IVYSAUR)[0], state.players[0].active.pokemon_id))
    state = apply_command(attach(state, 0, H.GRASS), UseAttack(0, 1))
    state = apply_command(state, EndTurn(1))
    state = apply_command(H.with_coin_results(state, CoinSide.HEADS, CoinSide.HEADS), UseAttack(0, 0))
    while state.decision is not None and state.turn_number == 5:
        d = state.decision
        table = d.context_value("table")
        row = next(i for i, counts in enumerate(table) if (sum(counts) == 0) == (d.player in zero))
        state = apply_command(state, ResolveDecision(d.player, d.id, (row,)))
    return state


def rewritten(state, change):
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    change(log, next(i for i, e in enumerate(log) if e.get("convention") == CONV))
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


class AromaZeroAuditTest(unittest.TestCase):
    def test_engine_writes_the_record(self):
        """前提（エンジンの動作。v0.258 から変えていない）: 使ったプレイヤーが 0 個なら、記録のすぐあとが相手プレイヤーのとりのぞき。"""
        log = aroma((0,)).log
        i = next(i for i, e in enumerate(log) if e.get("convention") == CONV)
        self.assertEqual((log[i]["player"], log[i]["available"]), (0, 2))
        self.assertEqual((log[i + 1]["kind"], log[i + 1]["player"], log[i + 1]["attacker"]), ("attack_heal", 1, 0))

    def test_audits_accept_zero(self):
        for zero in ((), (0,), (1,), (0, 1)):
            with self.subTest(zero=zero):
                done = aroma(zero)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_log_audit_detects_tampering(self):
        for label, change, needle in (("dropped", lambda log, i: log.pop(i), NONE), ("other_available", lambda log, i: log[i].update(available=3), RECORD),
                                      ("twice", lambda log, i: log.insert(i, dict(log[i])), RECORD), ("other_player", lambda log, i: log[i].update(player=1), RECORD)):
            with self.subTest(label=label):
                self.assertTrue([p for p in log_problems(rewritten(aroma((0,)), change)) if needle in p])

    def test_convention_audit_detects_the_same_players_heal(self):
        """記録のすぐあとが、記録と同じプレイヤーのとりのぞきなら、今までどおり見つける。"""
        def same_player(log, i):
            log[i + 1].update(player=0)
            log[i + 1].pop("attacker")

        self.assertTrue([p for p in s2a_problems(rewritten(aroma((0,)), same_player)) if S2A in p])

    def test_number_of_allocations(self):
        for caps in ([], [0], [2], [3], [5], [1, 1], [4, 2], [1, 2, 3], [9, 9, 9, 9, 9, 9]):
            for total in (1, 3):
                expected = sum(0 < sum(row) <= total for row in itertools.product(*(range(min(cap, total) + 1) for cap in caps)))
                self.assertEqual(_heal_allocations(caps, total), expected, (caps, total))

    def test_document(self):
        doc = (ROOT / "docs" / "audit-aroma-zero-v0.312.md").read_text(encoding="utf-8")
        for word in (IVYSAUR, CONV, "6 件", "2,144 局", "play-convention-tr11-v0.258.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-aroma-zero-v0.312.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
