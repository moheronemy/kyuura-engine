"""v0.300（docs/audit-prevented-guide-damage-v0.300.md）: ログの監査（``tests/log_audit.log_problems`` の ``v113_problems``）の、デンリュウ（neo3-028）の「ゆうでん」の確かめで、
目安のダメージの処理を、相手のバトルポケモンへのダメージ（``damage``）だけでなく、それを防いだ・受けなかった出来事（``damage_prevented``・ダメージの ``attack_evaded``）でも数える。

0.296.0 の 297 局の全体のやり直しで、相手のポケモンがワザのダメージを受けない効果を持っていた 2 つの番に、監査が「目安のダメージがコインの前にない」を 2 件・1 局出した
（docs/play-stop-rerun-v0.296.md 3 章）。エンジンの動作は変えない（テストの側の直し）。

対戦は v0.113 のテストの局（tools/existing_effect_games.py の L113 対 D113・乱数 103。「ゆうでん」を 4 回使う）。防がれた場面は、その局のログの「ゆうでん」のダメージを、同じ位置の
防いだ出来事に書きかえて作る（監査は、ログの出来事の種類と順で確かめる）。
"""

from __future__ import annotations

import pathlib
import unittest
from types import MappingProxyType

from tests.log_audit import log_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
NEEDLE = "目安のダメージがコインの前にない"
_GAME = None


def game():
    global _GAME
    if _GAME is None:
        from tools import existing_effect_games as games

        _GAME = games.play(("L113", "D113"), 103, keep_state=True)["state"]
    return _GAME


def guide_index(state):
    """最初の「ゆうでん」の目安のダメージの、ログの位置。"""
    attack = next(i for i, e in enumerate(state.log) if e["kind"] == "attack" and e.get("attack") == "ゆうでん")
    assert state.log[attack + 1]["kind"] == "damage"
    return attack + 1


def rewritten(state, change):
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    change(log, guide_index(state))
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


def prevented(log, i):
    e = log[i]
    log[i] = {"kind": "damage_prevented", "turn": e["turn"], "player": e["player"], "pokemon": e["pokemon"], "pokemon_id": e.get("pokemon_id"),
              "target": "opponent_active", "effect": "neo3-028#0", "persistent_effect": "prevent_attack_damage", "source_card": e["pokemon"]}


def evaded(log, i):
    e = log[i]
    log[i] = {"kind": "attack_evaded", "turn": e["turn"], "player": e["player"], "pokemon": e["pokemon"], "pokemon_id": e.get("pokemon_id"),
              "effect": "neo3-028#0", "element": "damage"}


def guide_problems(state):
    return [p for p in log_problems(state) if NEEDLE in p]


class GuideDamageAuditTest(unittest.TestCase):
    def test_the_game_passes(self):
        self.assertEqual(log_problems(game()), [])

    def test_prevented_or_evaded_guide_damage_is_accepted(self):
        for label, change in (("damage_prevented", prevented), ("attack_evaded", evaded)):
            with self.subTest(label=label):
                self.assertEqual(guide_problems(rewritten(game(), change)), [])

    def test_missing_or_late_guide_damage_is_found(self):
        def drop(log, i):
            del log[i]

        def after_coins(log, i):
            prevented(log, i)
            log.insert(i + 3, log.pop(i))  # コイン 2 枚のあと

        def twice(log, i):
            prevented(log, i)
            log.insert(i + 1, dict(log[i]))

        for label, change in (("dropped", drop), ("prevented_after_coins", after_coins), ("prevented_twice", twice)):
            with self.subTest(label=label):
                self.assertTrue(guide_problems(rewritten(game(), change)), label)

    def test_audit_counts_the_prevented_element(self):
        audit = (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8")
        self.assertNotIn('if not opponent or first_coin is not None and damages[0][0] > first_coin:', audit)
        self.assertIn('k == "damage_prevented" or (k == "attack_evaded" and x.get("element") == "damage")', audit)

    def test_document(self):
        doc = (ROOT / "docs" / "audit-prevented-guide-damage-v0.300.md").read_text(encoding="utf-8")
        for word in ("damage_prevented", "neo3-028", "2 件", "play-stop-rerun-v0.296.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-prevented-guide-damage-v0.300.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
