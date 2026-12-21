"""v0.289（docs/play-convention-tr39-v0.289.md）: こんらん状態のポケモンが、ワザを失敗させる効果（p.309 の手順 4）のコインでワザを失敗したら、こんらんのコイン（手順 5）は
投げない（AC6）プレイ用の続行規約 PC-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN@1（開発用の集合 CS-KYUURA-PLAY-TR39@1）。

利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F5 の案 A）。明示的に選んだ TR39 の集合だけで有効。プレイ用の取り決めで、公式の裁定ではない
（AC6 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。v0.36 のテストの盤面: プレイヤー 0 のタッツーの「えんまく」を受けた、こんらんのエビワラー。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR38）は今のまま、手順 4 のコインの前に止まる
- TR39: 手順 4 が「うら」ならワザは失敗し、こんらんのコインを投げない（記録 1 回）。「おもて」なら今までどおりこんらんのコインに進む（記録なし）
- 境界: 2 つ以上の手順 4 の効果（AC13）は止まるまま。こんらんでないポケモンは今までと同じログ
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest
from dataclasses import replace

from kyuura_engine import UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr34_v0_283 as T34
from tests import test_play_convention_tr38_v0_287 as T38
from tests.helpers import FIGHTING, H, HITMONCHAN, HORSEA, T, apply_kernel, with_coin_results
from tests.log_audit import s2a_problems
from tests.test_sand_attack_retreat_lock_v0_36 import given, mon

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR39, TR38 = ("CS-KYUURA-PLAY-TR39", 1), ("CS-KYUURA-PLAY-TR38", 1)
CONV_ID = "PC-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN"
AC6 = "UNRESOLVED_ATTACK_CHECK_CONFUSION"
STRICT_SETS = (C.DEFAULT_SET, TR38)
EXISTING_SET_DIGESTS = {**T38.EXISTING_SET_DIGESTS, TR38: "sha256:28800f5b6f92b1a4c1b208fe91741bbb4aae727a5e9b74bf96224914fc9c391a"}
under, snap, audited = T11.under, T11.snap, T11.audited
FIELDS = ["player", "source", "pokemon_id"]
SOURCE = f"{HITMONCHAN}#0"


def board(key, confused=True):
    """8 番（プレイヤー 1 の番）。プレイヤー 1 のエビワラー（こんらん）が、前の番にタッツーの「えんまく」を受けている。"""
    _, state = given((HORSEA, 0), mon(HITMONCHAN, (FIGHTING, FIGHTING), confusion=confused))
    return under(state, key)


def attack(state, *sides, mode=None):
    kw = {} if mode is None else {"preflight": mode}
    return apply_kernel(with_coin_results(state.clone(), *sides), UseAttack(1, 0), **kw)


def kinds(state, done):
    return [(e["kind"], e.get("convention") or e.get("source") or e.get("reason")) for e in done.log[len(state.log):]
            if e["kind"] in ("coin_flip", "attack_check", "attack_failed", "convention_applied", "confusion_check", "confusion_damage", "damage")]


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


class RegistrationTest(unittest.TestCase):
    def test_tr39_set_members_and_digests(self):
        spec = C.SETS[TR39]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        self.assertEqual(len(C.SETS[TR38].members), 57)
        self.assertEqual(spec.members, C.SETS[TR38].members + ((CONV_ID, 1),))
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR39])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (AC6,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-20", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if AC6 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr39(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(board(key), AC6), key)
        found = C.continuation_for(board(TR39), AC6)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), AC6, AC6))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_stop_before_the_coin(self):
        for key in STRICT_SETS:
            for mode in (None,) + tuple(PREFLIGHT_MODES):
                with self.subTest(key=key, mode=mode):
                    T34.stops(self, board(key), UseAttack(1, 0), AC6, mode)


class AppliesTest(unittest.TestCase):
    def test_tails_fails_without_the_confusion_coin(self):
        """手順 4 が「うら」: ワザは失敗し、こんらんのコインを投げない（自分へのダメージもない）。記録は attack_failed のすぐあとに 1 回。どの先読みの方法でも同じ。"""
        results = []
        for mode in (None,) + tuple(PREFLIGHT_MODES):
            state = board(TR39)
            done = attack(state, T, mode=mode)
            self.assertEqual(kinds(state, done), [("coin_flip", "attack_check"), ("attack_check", None), ("attack_failed", "attack_check"), ("convention_applied", CONV_ID)])
            [record] = records(done)
            self.assertEqual({k: record[k] for k in FIELDS}, {"player": 1, "source": SOURCE, "pokemon_id": state.players[1].active.pokemon_id})
            self.assertEqual(done.log[done.log.index(record) - 1]["kind"], "attack_failed")
            self.assertEqual(done.players[1].active.damage, state.players[1].active.damage)
            self.assertEqual(done.players[0].active.damage, state.players[0].active.damage)
            self.assertEqual(done.current_player, 0)  # ワザは使ったことになり、番は終わる
            audited(self, done)
            results.append(snap(done))
        self.assertEqual(len(set(results)), 1)

    def test_heads_goes_on_to_the_confusion_coin(self):
        """手順 4 が「おもて」: 今までどおり手順 5（こんらんのコイン）に進む。規約の記録はない。"""
        state = board(TR39)
        done = attack(state, H, H)
        self.assertEqual(kinds(state, done), [("coin_flip", "attack_check"), ("attack_check", None), ("coin_flip", "confusion"), ("confusion_check", None), ("damage", None)])
        self.assertEqual(records(done), [])
        audited(self, done)
        done = attack(state, H, T)
        self.assertEqual(kinds(state, done), [("coin_flip", "attack_check"), ("attack_check", None), ("coin_flip", "confusion"), ("confusion_check", None), ("confusion_damage", None)])
        self.assertEqual(done.players[1].active.damage, state.players[1].active.damage + 20)
        self.assertEqual(records(done), [])
        audited(self, done)


class BoundaryTest(unittest.TestCase):
    def test_not_confused_is_the_same_as_the_previous_set(self):
        for sides in ((T,), (H,)):
            logs = [[dict(e) for e in attack(board(key, confused=False), *sides).log] for key in (TR39, TR38, C.DEFAULT_SET)]
            self.assertEqual(logs[0], logs[1])
            self.assertEqual(logs[0], logs[2])
            self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])

    def test_two_attack_checks_still_stop(self):
        """2 つ以上の手順 4 の効果（AC13。期限のない「スミをかける」と「えんまく」など）は、こんらんでも止まるまま（こんらんの AC6 より先に聞く）。"""
        state = board(TR39)
        active = state.players[1].active
        [smoke] = active.persistent_effects
        active.persistent_effects = (smoke, replace(smoke, created_turn=smoke.created_turn - 2, lasting=True))
        T34.stops(self, state, UseAttack(1, 0), "UNRESOLVED_MULTIPLE_ATTACK_CHECKS")


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr39(self):
        game = A.HostedGame(with_coin_results(board(TR39).clone(), T))
        self.assertEqual(game.submit(UseAttack(1, 0), submitter=1).outcome, D.ACCEPTED)
        game = A.HostedGame(board(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(1, 0), submitter=1).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set(self):
        state = board(TR39)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR39))
        self.assertEqual(snap(attack(report.state, T)), snap(attack(state, T)))


class AuditTest(unittest.TestCase):
    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        done = attack(board(TR39), T)
        self.assertEqual(s2a_problems(done), [])
        confusion_coin = {"kind": "coin_flip", "turn": done.log[-1]["turn"], "player": 1, "source": "confusion", "result": "heads"}
        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_id", lambda log, i: log[i].pop("pokemon_id")),
                              ("bad_id", lambda log, i: log[i].update(pokemon_id="3")), ("bad_player", lambda log, i: log[i].update(player=2)),
                              ("other_player", lambda log, i: log[i].update(player=0)), ("other_source", lambda log, i: log[i].update(source=f"{HITMONCHAN}#1")),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_SHIFT_COLOR_DURATION", code="UNRESOLVED_SHIFT_COLOR_DURATION")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)),
                              ("no_failure_before", lambda log, i: log.pop(i - 1)),
                              ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                              ("confusion_coin_after", lambda log, i: log.insert(i + 1, dict(confusion_coin))),
                              ("twice", lambda log, i: log.insert(i, dict(log[i])))):
            with self.subTest(label=label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = attack(board(TR39), T)
        done.conventions = C.registered_identity(TR38)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = attack(board(TR39), T)
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr39-v0.289.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr39-v0.289.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR39[0], 1, C.PINNED_SET_DIGESTS[TR39], len(C.SETS[TR39].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR39@1", AC6, data["convention"]["digest"], data["set"]["digest"], "2026-12-20", "公式の裁定でも"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr39-v0.289.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
