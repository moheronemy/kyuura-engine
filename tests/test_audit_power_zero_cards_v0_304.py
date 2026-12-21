"""v0.304（docs/audit-power-zero-cards-v0.304.md）: ログの監査（``tests/log_audit.log_problems``）で、続行規約 PC-POWER-ZERO-CARDS@1（v0.259。TR12 からの集合）の記録
（特殊能力で選ぶカードが 0 枚になり、0 枚で続けた）を、特殊能力の宣言のすぐあとの処理の最初のログと、特殊能力のコインのすぐあとの結果として受け入れる。

0.296.0 の 297 局の全体のやり直しで、監査が「特殊能力の宣言のすぐあとに、その処理 … がない」を 38 件、「特殊能力のコイン（PF1-006@power0）のすぐあとに、その結果 … がない」を
1 件出した（docs/play-stop-rerun-v0.296.md 3 章）。どれも、すぐあとにこの規約の記録がある場面。エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``。集合 CS-KYUURA-PLAY-TR45@1）から:
- エリカのマダツボミ（PMCG5-010）の［ようぶんきゅうしゅう］: 1 番に、ベンチのマダツボミの「草」エネルギーカードを選べるのに 0 枚を答える（宣言のすぐあとに記録）
- バクフーン（PF1-006）の［ファイヤーブースト］: 5 番に手札から進化させて使い、「おもて」で山札の「炎」エネルギーカードを 0 枚選ぶ（コインのすぐあとに記録）
"""

from __future__ import annotations

import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, EvolvePokemon, PlaceStartingPokemon, ResolveDecision, UsePokemonPower, apply_command, new_game
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.log_audit import log_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR45 = "CS-KYUURA-PLAY-TR45@1"
CONV = "PC-POWER-ZERO-CARDS"
BELLSPROUT, CYNDAQUIL, QUILAVA, TYPHLOSION = "PMCG5-010", "PF1-004", "PF1-005", "PF1-006"
DECLARED, COIN = "特殊能力の宣言", "特殊能力のコイン"


def absorb():
    """1 番に［ようぶんきゅうしゅう］で 0 枚を答えたあと。"""
    deck0, deck1 = [BELLSPROUT] * 4 + [H.GRASS] * 56, [H.RATTATA] * 4 + [H.WATER] * 56

    def opening(state):
        hand = [state.cards[u].card_id for u in state.players[0].hand]
        return state.mulligan_rounds == () and hand.count(BELLSPROUT) >= 2 and H.GRASS in hand

    state = new_game(deck0, deck1, H.find_seed(deck0, deck1, opening), conventions=TR45)
    mine = H.uids(state, 0, "hand", BELLSPROUT)
    state = apply_command(state, PlaceStartingPokemon(0, mine[0], (mine[1],)))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", H.RATTATA)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.GRASS)[0], state.players[0].bench[0].card))
    state = apply_command(state, UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
    return apply_command(state, ResolveDecision(0, state.decision.id, ()))


def boost():
    """5 番に［ファイヤーブースト］の「おもて」で 0 枚を答えたあと。"""
    deck0, deck1 = [CYNDAQUIL] * 4 + [QUILAVA] * 4 + [TYPHLOSION] * 4 + [H.FIRE] * 48, [H.RATTATA] * 4 + [H.WATER] * 56

    def opening(state):
        hand = [state.cards[u].card_id for u in state.players[0].hand]
        return state.mulligan_rounds == () and all(card in hand for card in (CYNDAQUIL, QUILAVA, TYPHLOSION))

    state = new_game(deck0, deck1, H.find_seed(deck0, deck1, opening), conventions=TR45)
    state = apply_command(state, PlaceStartingPokemon(0, H.uids(state, 0, "hand", CYNDAQUIL)[0], ()))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", H.RATTATA)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    pid = state.players[0].active.pokemon_id
    state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", QUILAVA)[0], pid))
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    state = apply_command(H.with_coin_results(state, CoinSide.HEADS), EvolvePokemon(0, H.uids(state, 0, "hand", TYPHLOSION)[0], pid))
    state = apply_command(state, ResolveDecision(0, state.decision.id, (pid,)))  # 場に出たときの特殊能力を使う
    return apply_command(state, ResolveDecision(0, state.decision.id, ()))


def kinds_after(state, kind):
    i = next(i for i, e in enumerate(state.log) if e["kind"] == kind)
    return [(e["kind"], e.get("convention")) for e in state.log[i:i + 3]]


def rewritten(state, change):
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    change(log, next(i for i, e in enumerate(log) if e.get("convention") == CONV))
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


class PowerZeroCardsAuditTest(unittest.TestCase):
    def test_engine_writes_the_record_right_after(self):
        """前提（エンジンの動作。v0.259 から変えていない）。"""
        self.assertEqual(kinds_after(absorb(), "pokemon_power")[:2], [("pokemon_power", None), ("convention_applied", CONV)])
        self.assertEqual(kinds_after(boost(), "coin_flip"), [("coin_flip", None), ("convention_applied", CONV), ("shuffle", None)])

    def test_audit_accepts_the_record(self):
        for label, state in (("absorb", absorb()), ("boost", boost())):
            with self.subTest(label=label):
                self.assertEqual(log_problems(state), [])
                self.assertEqual(s2a_problems(state), [])

    def test_audit_detects_a_record_of_another_pokemon_or_player(self):
        for label, build, needle in (("absorb", absorb, DECLARED), ("boost", boost, COIN)):
            state = build()
            for field, value in (("pokemon_id", 99), ("player", 1)):
                with self.subTest(label=label, field=field):
                    bad = rewritten(state, lambda log, i: log[i].update({field: value}))
                    self.assertTrue([p for p in log_problems(bad) if needle in p], (label, field))

    def test_audit_detects_a_missing_record(self):
        """［ようぶんきゅうしゅう］の記録を消すと、宣言のすぐあとに処理がない。［ファイヤーブースト］は、v0.85 から「おもて」のすぐあとに山札を切る（つけずに切る）ログも
        結果として受け入れるので、記録を消してもこの確かめでは見つからない（文書 3 章。この版では変えない）。"""
        bad = rewritten(absorb(), lambda log, i: log.pop(i))
        self.assertTrue([p for p in log_problems(bad) if DECLARED in p])

    def test_audit_reads_the_record(self):
        audit = (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8")
        self.assertIn('e["kind"] == "convention_applied" and e.get("convention") in TR12_RULES and e.get("player") == player and e.get("pokemon_id") == pid', audit)
        self.assertEqual(audit.count("if _power_zero_record("), 2)

    def test_document(self):
        doc = (ROOT / "docs" / "audit-power-zero-cards-v0.304.md").read_text(encoding="utf-8")
        for word in (CONV, "38 件", "PF1-006", "play-stop-rerun-v0.296.md", "play-convention-tr12-v0.259.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-power-zero-cards-v0.304.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
