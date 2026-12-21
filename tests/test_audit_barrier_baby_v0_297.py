"""v0.297（docs/audit-barrier-baby-v0.297.md）: ログの監査（``tests/log_audit.log_problems``）の［ふしぎなバリアー］（エリカのミニリュウ。「たねポケモン」から受ける 20 以上の
ダメージは 10）の確かめで、「たねポケモン」をエンジンと同じく説明の版で読む（v0.114。ネオより前の説明では、場のベイビィポケモンもたねポケモン。ベイビィから進化した
たねポケモンは進化ポケモン。GR-2000-P325-PRE-NEO-BABY・GR-2000-P315-EVOLVED-BABY）。

0.296.0 の 297 局の全体のやり直しで、ピチュー（NIP2X-002）の「はたく」をエリカのミニリュウが受ける場面に、監査が「当てはまる効果がないのに記録がある」を 17 件出した
（docs/play-stop-rerun-v0.296.md 3 章）。エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``）から: 1 番にピチューの「はたく」（ベイビィ。［ふしぎなバリアー］の記録がある）、3 番にピチューから進化したピカチュウの「かじる」（進化ポケモン。記録がない）。
"""

from __future__ import annotations

import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, EvolvePokemon, PlaceStartingPokemon, UseAttack, apply_command, new_game
from kyuura_engine import effects as E
from tests import helpers as H
from tests.log_audit import log_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
PICHU, PIKACHU, DRATINI = "NIP2X-002", "PMCG1-035", "PMCG5-063"
DECK0 = [PICHU] * 4 + [PIKACHU] * 4 + [H.LIGHTNING] * 52
DECK1 = [DRATINI] * 4 + [H.WATER] * 56
BARRIER = "8 エリカのミニリュウ［ふしぎなバリアー］"


def opening(state):
    mine = [state.cards[u].card_id for u in state.players[0].hand]
    theirs = [state.cards[u].card_id for u in state.players[1].hand]
    return state.mulligan_rounds == () and PICHU in mine and PIKACHU in mine and H.LIGHTNING in mine and DRATINI in theirs


def game():
    """1 番にピチューの「はたく」、3 番にピカチュウ（ピチューから進化）の「かじる」を、エリカのミニリュウが受ける。"""
    state = new_game(DECK0, DECK1, H.find_seed(DECK0, DECK1, opening))
    state = apply_command(state, PlaceStartingPokemon(0, H.uids(state, 0, "hand", PICHU)[0], ()))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", DRATINI)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.LIGHTNING)[0], state.players[0].active.card))
    baby = apply_command(state, UseAttack(0, 0))
    state = apply_command(baby, EndTurn(1))
    state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", PIKACHU)[0], state.players[0].active.pokemon_id))
    return baby, apply_command(state, UseAttack(0, 0))


def damages(state):
    return [e for e in state.log if e["kind"] == "damage"]


def tampered(state, turn, change):
    bad = state.clone()
    bad.log = tuple(MappingProxyType(change(dict(e))) if e["kind"] == "damage" and e["turn"] == turn else e for e in bad.log)
    return bad


class BarrierAuditTest(unittest.TestCase):
    def test_engine_reads_the_baby_as_basic_and_the_evolved_baby_as_evolution(self):
        """前提（エンジンの動作。v0.114 から変えていない）: ベイビィのピチューの「はたく」には記録があり、進化したピカチュウの「かじる」にはない。"""
        _, done = game()
        first, third = damages(done)
        self.assertEqual((first["turn"], third["turn"]), (1, 3))
        self.assertIn(BARRIER, [step[0] for step in first["steps"]])
        self.assertNotIn(BARRIER, [step[0] for step in third["steps"]])
        self.assertEqual(E.text_era(DRATINI), E.TEXT_PRE_NEO)

    def test_audit_accepts_both(self):
        baby, done = game()
        self.assertEqual(log_problems(baby), [])
        self.assertEqual(log_problems(done), [])

    def test_audit_detects_a_missing_or_extra_barrier_record(self):
        _, done = game()

        def drop(e):
            return {**e, "steps": tuple(s for s in e["steps"] if s[0] != BARRIER), "damage_set_if_at_least": ()}

        def add(e):
            return {**e, "steps": (*e["steps"], (BARRIER, e["amount"])), "damage_set_if_at_least": ((8, e["pokemon"], 20, 10),)}

        for label, bad in (("baby_without_record", tampered(done, 1, drop)), ("evolved_with_record", tampered(done, 3, add))):
            with self.subTest(label=label):
                self.assertTrue([p for p in log_problems(bad) if "ふしぎなバリアー" in p or "当てはまる効果" in p], label)

    def test_audit_uses_the_text_reading(self):
        audit = (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8")
        self.assertNotIn("isinstance(effect, CapDamageFromBasic) and pid == receiver_pid and form_def(attacker_pid).is_basic_pokemon", audit)
        self.assertIn("basic_in_text(attacker_pid, E.text_era(form_def(receiver_pid).id))", audit)

    def test_document(self):
        doc = (ROOT / "docs" / "audit-barrier-baby-v0.297.md").read_text(encoding="utf-8")
        for word in ("GR-2000-P325-PRE-NEO-BABY", "GR-2000-P315-EVOLVED-BABY", "17", "play-stop-rerun-v0.296.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-barrier-baby-v0.297.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
