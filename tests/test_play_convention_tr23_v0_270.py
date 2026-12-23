"""v0.270（docs/play-convention-tr23-v0.270.md）: 「とうめい」で受けないと決まったあとの、効果を決めるコイン（T19b）のプレイ用の続行規約
PC-EVADED-EFFECT-COIN-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR23@1）。

利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: コインは説明どおり投げ、結果は使わない）。明示的に選んだ TR23 の集合だけで
有効。プレイ用の取り決めで、史実の裁定の確定ではない（T19b の停止コードは厳密側・既存の集合で active のまま）。

1 つの場面に 2 つの規約は置けないので、TR23 では、v0.197 の規約 PC-T19B-NULLIFIED-STATUS-COIN@1（特殊状態の要素のコインの経路）を、その経路と新しい 2 つの経路
（「にげる」の禁止だけを決めるこの要素のコイン・特殊状態の要素 1 つだけを決めるワザ全体のコイン）を持つこの規約に入れかえている。

確かめの種類を分ける（どれも構築盤面。守りは「とうめい」のゴースト。コインの台本の 1 枚目は「とうめい」のコイン）:

- 登録（集合・照合値・既存の集合が同じ・照会・経路ごとの照会）
- 厳密側（既定の集合と TR22）は、新しい 2 つの経路で今のまま止まる（状態・ログ・乱数は変わらない）
- TR23: 新しい 2 つの経路で、ワザのコインを説明どおり投げ、効果は無効のまま。v0.197 の経路は、規約の名前のほかは TR22 と同じログ
- 当てない箇所（特殊状態の要素 2 つを決めるコイン・エネルギーのトラッシュを決めるコイン）は TR23 でも止まる。「とうめい」のない相手では、規約の記録がなく、既定の集合と同じログ
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import EngineError, IllegalActionError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as HP
from tests import test_play_convention_tr7_v0_197 as T7
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr22_v0_269 as T22
from tests.helpers import apply_kernel
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR23, TR22 = ("CS-KYUURA-PLAY-TR23", 1), ("CS-KYUURA-PLAY-TR22", 1)
CONV_ID, OLD_ID = "PC-EVADED-EFFECT-COIN-FLIPPED", "PC-T19B-NULLIFIED-STATUS-COIN"
CODE = "UNRESOLVED_EVADED_EFFECT_COIN"
STRICT_SETS = (C.DEFAULT_SET, TR22)
EXISTING_SET_DIGESTS = {**T22.EXISTING_SET_DIGESTS, TR22: "sha256:074a2c808e5dca31f54ed5a55a659824e5d7ed9942c16c59de9ded082ec50663"}
snap, audited = T11.snap, T11.audited
H, T = CoinSide.HEADS, CoinSide.TAILS

# 場面 → (ワザを使うポケモン, ワザの位置, 無効になる効果の要素, ワザのコインの枚数)
ACID = ({"card": "PMCG2-016", "energy": [HP.GRASS, HP.GRASS], "evolved_from": ["PMCG2-005", "PMCG2-011"]}, 1, "retreat_lock", 1)  # ウツボットの「ようかいえき」
SONIC = ({"card": "PMCG6-022", "energy": [HP.PSYCHIC], "evolved_from": "PMCG6-006"}, 1, "confusion", 2)  # ナツメのモルフォンの「げんかくおんぱ」
SCENES = {"retreat_lock_element_coin": ACID, "whole_attack_status_coin": SONIC}
OLD_PATH = (T7.ALAKAZAM, 0, "confusion", 1)  # フーディンの「ねんりき」（v0.197 の経路）
OUT_OF_SCOPE = {"poison_or_confuse": ({"card": HP.KOFFING, "energy": [HP.GRASS, HP.GRASS]}, 0),  # ドガースの「あくしゅう」（「おもて」でどく・「うら」でこんらん）
                "discard_energy_on_heads": ({"card": "ES3-026", "energy": [HP.PSYCHIC] * 3}, 1)}


def board(spec, key, sides, defender=None):
    return T7.board(spec[0], defender=defender, key=key, sides=sides)


def use(spec, state, mode=None):
    return apply_kernel(state, UseAttack(0, spec[1])) if mode is None else apply_kernel(state, UseAttack(0, spec[1]), preflight=mode)


def code_of(test, call):
    with test.assertRaises((EngineError, IllegalActionError)) as raised:
        call()
    return raised.exception.code


def events(before, after):
    return [dict(e) for e in after.log[len(before.log):]]


def kinds(ev, *names):
    return [e for e in ev if e["kind"] in names]


def scripts(count):
    """ワザのコイン ``count`` 枚のすべての並び。"""
    out = [()]
    for _ in range(count):
        out = [s + (side,) for s in out for side in (H, T)]
    return out


class RegistrationTest(unittest.TestCase):
    def test_tr23_set_members_and_digests(self):
        spec = C.SETS[TR23]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr22 = C.SETS[TR22]
        self.assertEqual(len(tr22.members), 41)
        # TR22@1 の 41 規約のうち、v0.197 の規約を新しい規約に入れかえた 41 規約
        self.assertEqual(spec.members, tuple(m for m in tr22.members if m != (OLD_ID, 1)) + ((CONV_ID, 1),))
        self.assertIn((OLD_ID, 1), tr22.members)
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR23])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (CODE,))
        self.assertEqual(convention.conflicts, ((OLD_ID, 1),))
        self.assertEqual(convention.content["record"], C.CONVENTIONS[(OLD_ID, 1)].content["record"])  # v0.197 の規約と同じ項目
        self.assertEqual(convention.content["paths"], sorted(SCENES))
        self.assertIn("2026-12-18", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if CODE in c.scenes], [(OLD_ID, 1), (CONV_ID, 1), ("PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED", 1), ("PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES", 1), ("PC-EVADED-EFFECT-COIN-FLIPPED-CARDS", 1), ("PC-EVADED-EFFECT-COIN-FLIPPED-OPPONENT", 1)])  # v0.334: TR55 で入れかえる規約

    def test_two_conventions_of_the_scene_cannot_share_a_set(self):
        both = C.ConventionSet("CS-TEST-BOTH", 1, C.USAGE_DEVELOPMENT, C.SETS[TR22].members + ((CONV_ID, 1),))
        self.assertNotEqual(C.validate(both), [])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookups(self):
        strict = board(ACID, C.DEFAULT_SET, (H, H))
        self.assertIsNone(C.continuation_for(strict, CODE))
        old, new = board(ACID, TR22, (H, H)), board(ACID, TR23, (H, H))
        self.assertEqual(C.continuation_for(old, CODE).convention, (OLD_ID, 1))
        self.assertEqual(C.continuation_for(new, CODE).convention, (CONV_ID, 1))
        for path in SCENES:
            self.assertIsNone(C.continuation_for_path(strict, CODE, path), path)
            self.assertIsNone(C.continuation_for_path(old, CODE, path), path)  # 経路を書いていない v0.197 の規約は、経路の照会では選ばない
            found = C.continuation_for_path(new, CODE, path)
            self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), CODE, CODE))
        self.assertIsNone(C.continuation_for_path(new, CODE, "switch_element_coin"))
        self.assertIsNone(C.continuation_for_path(new, "UNRESOLVED_PREVENTED_EFFECT_COIN", "retreat_lock_element_coin"))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_before_the_declaration(self):
        for key in STRICT_SETS:
            for scene, spec in SCENES.items():
                for first in (H, T):  # 「とうめい」のコインが「うら」の台本でも、先読みが「おもて」の枝で止める
                    with self.subTest(key=key, scene=scene, first=first):
                        state = board(spec, key, (first,) + (H,) * spec[3])
                        before = snap(state)
                        for mode in PREFLIGHT_MODES:
                            self.assertEqual(code_of(self, lambda: use(spec, state, mode=mode)), CODE)
                        self.assertEqual(snap(state), before)


class FlippedTest(unittest.TestCase):
    def test_attack_coins_are_flipped_as_written_and_the_effect_stays_nullified(self):
        for scene, spec in SCENES.items():
            for script in scripts(spec[3]):
                with self.subTest(scene=scene, script=script):
                    state = board(spec, TR23, (H,) + script)
                    guard = state.players[1].active
                    done = use(spec, state)
                    ev = events(state, done)
                    (record,) = kinds(ev, "convention_applied")
                    self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, CODE, CODE))
                    self.assertEqual((record["player"], record["target_owner"], record["pokemon_id"], record["element"]), (0, 1, guard.pokemon_id, spec[2]))
                    flips = kinds(ev, "coin_flip")
                    self.assertEqual([(e["player"], e["source"], e["result"]) for e in flips],
                                     [(1, "power", "heads")] + [(0, "attack", side.value) for side in script])  # 説明どおりの枚数
                    at = next(i for i, e in enumerate(ev) if e["kind"] == "convention_applied")
                    self.assertEqual([e["kind"] for e in ev[at + 1:at + 1 + spec[3]]], ["coin_flip"] * spec[3])  # 記録のすぐあとにコイン
                    given = H in script  # どちらのワザも、1 枚でも「おもて」なら効果を与える面
                    self.assertEqual([e["element"] for e in kinds(ev, "attack_evaded")], ["damage"] + ([spec[2]] if given else []))
                    self.assertEqual(kinds(ev, "damage", "special_condition", "persistent_effect_added"), [])
                    after = done.players[1].active  # 守られたポケモンは変わらない
                    self.assertEqual((after.pokemon_id, after.damage, after.conditions, after.persistent_effects),
                                     (guard.pokemon_id, guard.damage, guard.conditions, guard.persistent_effects))
                    self.assertEqual((done.current_player, done.decision), (1, None))
                    audited(self, done)

    def test_evade_coin_tails_is_the_unchanged_attack(self):
        """「とうめい」のコインが「うら」なら、ワザは今までどおり（規約の記録なし。ダメージを受け、ワザのコインで効果が決まる）。"""
        for scene, spec in SCENES.items():
            with self.subTest(scene=scene):
                state = board(spec, TR23, (T,) + (H,) * spec[3])
                done = use(spec, state)
                ev = events(state, done)
                self.assertEqual(kinds(ev, "convention_applied"), [])
                self.assertEqual(len(kinds(ev, "damage")), 1)
                self.assertEqual(len(kinds(ev, "special_condition", "persistent_effect_added")), 1)
                audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        for scene, spec in SCENES.items():
            for script in scripts(spec[3]):
                with self.subTest(scene=scene, script=script):
                    self.assertEqual(len({snap(use(spec, board(spec, TR23, (H,) + script), mode=mode)) for mode in PREFLIGHT_MODES}), 1)

    def test_old_path_is_the_same_as_tr22_except_the_convention_name(self):
        for second in (H, T):
            with self.subTest(second=second):
                logs = []
                for key, name in ((TR22, OLD_ID), (TR23, CONV_ID)):
                    state = board(OLD_PATH, key, (H, second))
                    done = use(OLD_PATH, state)
                    ev = events(state, done)
                    (record,) = kinds(ev, "convention_applied")
                    self.assertEqual((record["convention"], record["element"]), (name, "confusion"))
                    audited(self, done)
                    logs.append([{**e, "convention": None} if e["kind"] == "convention_applied" else e for e in ev])
                self.assertEqual(logs[0], logs[1])


class BoundaryTest(unittest.TestCase):
    def test_other_sites_still_stop(self):
        """特殊状態の要素 2 つを決めるコイン・エネルギーのトラッシュを決めるコインは、この規約を当てない。TR23 でも今までどおり止まる。"""
        for name, spec in OUT_OF_SCOPE.items():
            with self.subTest(name=name):
                state = board(spec, TR23, (H, H))
                before = snap(state)
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(code_of(self, lambda: use(spec, state, mode=mode)), CODE)
                self.assertEqual(snap(state), before)

    def test_same_log_as_the_default_set_without_the_stop(self):
        """「とうめい」のない相手では、規約の記録がなく、既定の集合と同じログ。"""
        for scene, spec in SCENES.items():
            for script in scripts(spec[3]):
                with self.subTest(scene=scene, script=script):
                    logs = []
                    for key in (TR23, C.DEFAULT_SET):
                        state = board(spec, key, script + (T,), defender={"card": HP.GROWLITHE, "energy": [HP.FIRE]})
                        done = use(spec, state)
                        self.assertEqual(kinds(events(state, done), "convention_applied"), [])
                        logs.append([dict(e) for e in done.log])
                    self.assertEqual(logs[0], logs[1])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr23(self):
        game = A.HostedGame(board(ACID, TR23, (H, H)).clone())
        self.assertEqual(game.submit(UseAttack(0, 1), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual([e["element"] for e in game.state.log if e["kind"] == "convention_applied"], ["retreat_lock"])
        game = A.HostedGame(board(ACID, TR22, (H, H)).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 1), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        state = board(SONIC, TR23, (H, H, T))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR23))
        self.assertEqual(snap(use(SONIC, report.state)), snap(use(SONIC, state)))


class AuditTest(unittest.TestCase):
    def done(self, spec=SONIC, script=(H, T)):
        return use(spec, board(spec, TR23, (H,) + script))

    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for spec in (ACID, SONIC, OLD_PATH):
            for script in scripts(spec[3]):
                self.assertEqual(s2a_problems(self.done(spec, script)), [])
        done = self.done()
        pid = next(e for e in done.log if e["kind"] == "convention_applied")["pokemon_id"]

        def confused(log, i):
            log.insert(i + 3, {"kind": "special_condition", "turn": log[i]["turn"], "player": 1, "pokemon_id": pid, "condition": "confusion"})

        def no_evade(log, i):
            for j in reversed(range(i)):
                if log[j]["kind"] == "attack_evaded":
                    log.pop(j)

        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("other_pokemon", lambda log, i: log[i].update(pokemon_id=pid + 1)), ("bad_player", lambda log, i: log[i].update(player=1)),
                              ("same_side", lambda log, i: log[i].update(target_owner=0)), ("bad_element", lambda log, i: log[i].update(element="damage")),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)),
                              ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                              ("evade_tails", lambda log, i: next(x for x in log[:i] if x["kind"] == "evade_check").update(result="tails")),
                              ("no_evaded_record", no_evade),
                              ("no_coin", lambda log, i: [log.pop(i + 1), log.pop(i + 1)]), ("other_coin", lambda log, i: log[i + 1].update(player=1)),
                              ("other_attack_coin", lambda log, i: log[i + 1].update(effect="PMCG6-022#0")),
                              ("effect_applied", confused)):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_sets_without_the_convention_do_not_accept_the_record(self):
        for key in (TR22, C.DEFAULT_SET):
            done = self.done()
            done.conventions = C.registered_identity(key)
            self.assertNotEqual(s2a_problems(done), [], key)

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "target_owner", "pokemon_id", "element"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr23-v0.270.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr23-v0.270.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR23[0], 1, C.PINNED_SET_DIGESTS[TR23], len(C.SETS[TR23].members)))
        self.assertEqual(data["set"]["replaced"], [f"{OLD_ID}@1"])
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertEqual(data["convention"]["paths"], convention.content["paths"])
        self.assertEqual(data["decision"]["date"], "2026-12-18")
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["scene"] for s in data["scenes"]}, set(SCENES) | set(OUT_OF_SCOPE) | {"status_element_coin", "no_evasion"})
        for word in (CONV_ID + "@1", OLD_ID + "@1", "CS-KYUURA-PLAY-TR23@1", CODE, data["convention"]["digest"], data["set"]["digest"], "2026-12-18", "公式の裁定でも",
                     "実装の読み方", "入れかえ"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.266.md"):
            self.assertIn("play-convention-tr23-v0.270.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
