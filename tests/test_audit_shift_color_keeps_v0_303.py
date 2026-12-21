"""v0.303（docs/audit-shift-color-keeps-v0.303.md）: ログの監査（``tests/log_audit.log_problems``）の色の組み立て（``type_readings_now``）で、続行規約
PC-SHIFT-COLOR-KEEPS@1（v0.286。TR37 からの集合）を読む。規約があれば、いちばん上のカードが使ったときと同じ［へんしょく］の記録の色は、使った番のあとも 1 つの読み方。

0.296.0 の 297 局の全体のやり直しで、［へんしょく］を使った番のあとの相手の番に、監査が「場のポケモンの色の読み方 (闘,) が、ログから組み立てた (闘, 草) と違う」を 1 件出した
（docs/play-stop-rerun-v0.296.md 3 章）。v0.286 は観測の監査（``_effective_from_state``）だけに規約を入れ、ログの監査の色の組み立ては規約のないときの読み方のままだった。
エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``）から: 3 番にコンパンをモルフォン（PMCG2-015。「草」）に進化させ、［へんしょく］で「闘」に変えて番を終える。4 番（相手の番）の状態を、集合
CS-KYUURA-PLAY-TR45@1（規約あり）と既定の集合（規約なし）で確かめる。
"""

from __future__ import annotations

import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import EndTurn, EnergyType, EvolvePokemon, PlaceStartingPokemon, ResolveDecision, UsePokemonPower, apply_command, new_game
from kyuura_engine.effects import type_readings
from tests import helpers as H
from tests.log_audit import log_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
VENONAT, VENOMOTH = "PMCG2-004", "PMCG2-015"
DECK0 = [VENONAT] * 4 + [VENOMOTH] * 4 + [H.GRASS] * 52
DECK1 = [H.MACHOP] * 4 + [H.FIGHTING] * 56
TR45 = "CS-KYUURA-PLAY-TR45@1"
NEEDLE = "の色の読み方"


def opening(state):
    mine = [state.cards[u].card_id for u in state.players[0].hand]
    return state.mulligan_rounds == () and VENONAT in mine and VENOMOTH in mine and H.MACHOP in [state.cards[u].card_id for u in state.players[1].hand]


def after_shift(conventions=None):
    """4 番（相手の番）のはじめ。モルフォンは 3 番に［へんしょく］で「闘」に変えてある。"""
    state = new_game(DECK0, DECK1, H.find_seed(DECK0, DECK1, opening), **({"conventions": conventions} if conventions else {}))
    state = apply_command(state, PlaceStartingPokemon(0, H.uids(state, 0, "hand", VENONAT)[0], ()))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", H.MACHOP)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    pid = state.players[0].active.pokemon_id
    state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", VENOMOTH)[0], pid))
    state = apply_command(state, UsePokemonPower(0, pid, 0))
    state = next(done for done in (apply_command(state, ResolveDecision(0, state.decision.id, (option,))) for option in state.decision.options)
                 if done.log[-1].get("color") == "fighting")
    return apply_command(state, EndTurn(0))


class ShiftColorKeepsAuditTest(unittest.TestCase):
    def test_engine_readings(self):
        """前提（エンジンの動作。v0.286 から変えていない）: 規約があれば「闘」だけ、既定の集合では「闘」と「草」の 2 つ。"""
        kept, default = after_shift(TR45), after_shift()
        self.assertEqual(kept.turn_number, 4)
        self.assertEqual(type_readings(kept, kept.players[0].active), (EnergyType.FIGHTING,))
        self.assertEqual(type_readings(default, default.players[0].active), (EnergyType.FIGHTING, EnergyType.GRASS))

    def test_audit_accepts_both_sets(self):
        for label, conventions in (("tr45", TR45), ("default", None)):
            with self.subTest(label=label):
                self.assertEqual(log_problems(after_shift(conventions)), [])

    def test_record_of_another_top_card_does_not_keep(self):
        """［へんしょく］の宣言と記録を、進化の前に動かす（ログから組み立てた、使ったときのいちばん上のカードがコンパンになり、今のモルフォンと違う）。監査の読み方は 2 つになり、
        エンジンの今の状態（1 つ）と食い違う。"""
        kept = after_shift(TR45)
        bad = kept.clone()
        log = [dict(e) for e in bad.log]
        moved = [e for e in log if e["kind"] in ("pokemon_power", "type_shift")]
        log = [e for e in log if e["kind"] not in ("pokemon_power", "type_shift")]
        at = next(i for i, e in enumerate(log) if e["kind"] == "evolve")
        log[at:at] = moved
        bad.log = tuple(MappingProxyType(e) for e in log)
        self.assertTrue([p for p in log_problems(bad) if NEEDLE in p])

    def test_audit_reads_the_set(self):
        audit = (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8")
        self.assertIn('determined = determined or (shift["source_card"] == top[pid] and shift_keeps)', audit)

    def test_document(self):
        doc = (ROOT / "docs" / "audit-shift-color-keeps-v0.303.md").read_text(encoding="utf-8")
        for word in ("PC-SHIFT-COLOR-KEEPS", "PMCG2-015", "1 件", "play-stop-rerun-v0.296.md", "play-convention-tr37-v0.286.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-shift-color-keeps-v0.303.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
