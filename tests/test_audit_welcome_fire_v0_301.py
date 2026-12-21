"""v0.301（docs/audit-welcome-fire-v0.301.md）: ログの監査（``tests/log_audit.log_problems``）の、トラッシュからベンチに出した出来事（``bench_from_discard``）と、出せるカードが
なかった出来事（``bench_from_discard_none``）の確かめに、やさしいキュウコン（neo4-018）の「むかえび」（v0.84。自分のトラッシュから「ベイビィポケモン」または「たねポケモン」を
1 枚選び出し、ベンチに出す）を足す。

0.296.0 の 297 局の全体のやり直しで、「むかえび」でトラッシュのたねポケモンをベンチに出した 2 つの番に、監査が「持ち主のトラッシュのたねポケモン・その効果の処理と合わない」を
2 件・1 局出した（docs/play-stop-rerun-v0.296.md 3 章）。エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``）から: 1 番にパソコン通信で手札のピチュー（ベイビィ）とコラッタ（たね）をトラッシュし、3 番にロコンをやさしいキュウコンに進化させて「むかえび」を使う。
トラッシュにポケモンのない局（パソコン通信を使わない）も。
"""

from __future__ import annotations

import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, EvolvePokemon, PlaceStartingPokemon, PlayTrainer, ResolveDecision, UseAttack, apply_command, new_game
from tests import helpers as H
from tests.log_audit import log_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
VULPIX, NINETALES, PICHU, SEARCH = H.VULPIX_NEO4, "neo4-018", "NIP2X-002", H.COMPUTER_SEARCH
DECK0 = [VULPIX] * 4 + [NINETALES] * 4 + [PICHU] * 4 + [H.RATTATA] * 4 + [SEARCH] * 4 + [H.FIRE] * 40
DECK1 = [H.RATTATA] * 4 + [H.WATER] * 56


def opening(state):
    hand = [state.cards[u].card_id for u in state.players[0].hand]
    return state.mulligan_rounds == () and all(card in hand for card in (VULPIX, NINETALES, SEARCH, PICHU, H.RATTATA, H.FIRE))


def welcome_fire(discard_first=True):
    """3 番に「むかえび」を宣言した状態。``discard_first`` なら、1 番にピチューとコラッタをトラッシュしてある。"""
    state = new_game(DECK0, DECK1, H.find_seed(DECK0, DECK1, opening))
    state = apply_command(state, PlaceStartingPokemon(0, H.uids(state, 0, "hand", VULPIX)[0], ()))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", H.RATTATA)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    if discard_first:
        state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", SEARCH)[0]))
        state = apply_command(state, ResolveDecision(0, state.decision.id, (H.uids(state, 0, "hand", PICHU)[0], H.uids(state, 0, "hand", H.RATTATA)[0])))
        state = apply_command(state, ResolveDecision(0, state.decision.id, (state.decision.options[0],)))
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.FIRE)[0], state.players[0].active.card))
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", NINETALES)[0], state.players[0].active.pokemon_id))
    return apply_command(state, UseAttack(0, 0))


def pick(state, card_id):
    uid = next(u for u in state.decision.options if state.cards[u].card_id == card_id)
    return apply_command(state, ResolveDecision(0, state.decision.id, (uid,)))


def rewritten(state, kind, change):
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    change(log, next(i for i, e in enumerate(log) if e["kind"] == kind))
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


class WelcomeFireAuditTest(unittest.TestCase):
    def test_baby_or_basic_from_own_discard_is_accepted(self):
        for card in (PICHU, H.RATTATA):
            with self.subTest(card=card):
                done = pick(welcome_fire(), card)
                event = next(e for e in done.log if e["kind"] == "bench_from_discard")
                self.assertEqual((done.cards[event["card"]].card_id, event["player"], event["by_player"], event["effect"], "counters" in event),
                                 (card, 0, 0, f"{NINETALES}#0", False))
                self.assertEqual(log_problems(done), [])

    def test_no_card_is_accepted(self):
        done = welcome_fire(discard_first=False)
        self.assertIsNone(done.decision)
        self.assertEqual([e["kind"] for e in done.log if e["kind"].startswith("bench_from_discard")], ["bench_from_discard_none"])
        self.assertEqual(log_problems(done), [])

    def test_audit_detects_tampering(self):
        done = pick(welcome_fire(), H.RATTATA)

        def counters(log, i):
            log[i].update(counters=1, damage=10)  # カウンターをのせて出した形（元気のかけら・よびもどすの出来事の項目）

        def other_player(log, i):
            log[i]["player"] = 1

        def none_with_baby(log, i):
            e = log[i]
            log[i] = {"kind": "bench_from_discard_none", "turn": e["turn"], "player": 0, "pokemon": e["pokemon"], "pokemon_id": e["pokemon_id"], "effect": e["effect"]}

        for label, change, kind in (("counters", counters, "bench_from_discard"), ("other_player", other_player, "bench_from_discard"),
                                    ("none_with_baby_and_basic", none_with_baby, "bench_from_discard")):
            with self.subTest(label=label):
                self.assertTrue([p for p in log_problems(rewritten(done, kind, change)) if "bench_from_discard" in p or "トラッシュからベンチ" in p], label)

    def test_none_is_found_when_only_a_baby_is_in_the_discard(self):
        """コラッタを出した局のログを、出せるカードがなかった（``bench_from_discard_none``）と書きかえる。トラッシュにはピチュー（ベイビィ）が残っているので、直した監査が見つける（直す前の監査は、たねポケモンだけを見ていた）。"""
        done = pick(welcome_fire(), PICHU)  # ピチューを出したので、トラッシュにはコラッタ（たね）が残る
        self.assertEqual(log_problems(done), [])
        baby_left = pick(welcome_fire(), H.RATTATA)  # コラッタを出し、トラッシュにはピチュー（ベイビィ）だけが残る

        def none(log, i):
            e = log[i]
            log[i] = {"kind": "bench_from_discard_none", "turn": e["turn"], "player": 0, "pokemon": e["pokemon"], "pokemon_id": e["pokemon_id"], "effect": e["effect"]}
            log[:] = [x for x in log if not (x["turn"] == e["turn"] and x is not log[i] and x.get("pokemon_id") == e.get("to_pokemon_id"))]

        problems = log_problems(rewritten(baby_left, "bench_from_discard", none))
        self.assertTrue([p for p in problems if "bench_from_discard_none" in p], problems)

    def test_audit_knows_the_attack(self):
        audit = (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8")
        self.assertIn("isinstance(effect, BenchBabyOrBasicFromOwnDiscardAttack) and e[\"by_player\"] == attack_window[\"player\"]", audit)

    def test_document(self):
        doc = (ROOT / "docs" / "audit-welcome-fire-v0.301.md").read_text(encoding="utf-8")
        for word in ("neo4-018", "むかえび", "2 件", "play-stop-rerun-v0.296.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-welcome-fire-v0.301.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
