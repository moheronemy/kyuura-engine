"""v0.294（docs/play-convention-tr44-v0.294.md）: きあいのハチマキの「相手のワザによるダメージで、…残りHPがなくなったとき、コインを投げる」は、残りHPがなくなった時点で投げる
（FB1）プレイ用の続行規約 PC-FOCUS-BAND-COIN-AT-HP-ZERO@1（開発用の集合 CS-KYUURA-PLAY-TR44@1）。

利用者の決定（2026-12-21。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F2 の案 1 のうち、きあいのハチマキの部分。v0.203 の読み方を、同じワザのあとの処理の全体に
広げる）。明示的に選んだ TR44 の集合だけで有効。プレイ用の取り決めで、公式の裁定ではない（FB1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも v0.203 のテストの盤面: ダメージ 50 のミュウツー（HP 60）にきあいのハチマキ。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・経路ごとの照会）
- 厳密側（既定の集合と TR43）は今のまま止まる（ゴースの「あくむ」・ビードルの「どくばり」）
- TR44: ハチマキの「おもて」は残りHP 10 で同じワザのあとの効果（ねむり・どく）を受ける。「うら」は効果を受けずにきぜつ（あとの効果のコインも投げない）
- 境界: v0.203 のマヒのコインの場面は TR43 と同じログ（規約の記録なし）。ダメージカウンターの経路は TR44 でも止まる
- 先読みの方法・記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口・文書
"""

from __future__ import annotations

import json
import pathlib
import re
import unittest

from kyuura_engine import UnsupportedError, UseAttack, apply_command
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import kernel as K
from tests import test_focus_band_paralysis_coin_v0_203 as T203
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr43_v0_293 as T43
from tests.helpers import SQUIRTLE, WEEDLE, apply_kernel, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR44, TR43 = ("CS-KYUURA-PLAY-TR44", 1), ("CS-KYUURA-PLAY-TR43", 1)
CONV_ID = "PC-FOCUS-BAND-COIN-AT-HP-ZERO"
FB1 = "UNRESOLVED_FOCUS_BAND_TIMING"
PATHS = ["attack_element_target", "later_damage", "damage_source_effect"]
STRICT_SETS = (C.DEFAULT_SET, TR43)
EXISTING_SET_DIGESTS = {**T43.EXISTING_SET_DIGESTS, TR43: "sha256:d7832d25efa861184ae4ec97f3ec6b2ec01d42b9e5e5076a83a7e20e540c59c1"}
under, snap, audited = T11.under, T11.snap, T11.audited
H, T, P, G = T203.H, T203.T, T203.P, T203.G
FIELDS = ["player", "pokemon_id"]
GASTLY = "neo4-048"  # ゴース（ネオ4）の「あくむ」（10・相手を「ねむり」状態にする。監査で出た場面と同じ形）
NIGHTMARE = {"card": GASTLY, "energy": [P]}
POISON_STING = {"card": WEEDLE, "energy": [G]}  # ビードルの「どくばり」（10・「おもて」ならどく）
BUBBLE = {"card": SQUIRTLE, "energy": [T203.W]}  # ゼニガメの「あわ」（v0.203 の場面）


def mewtwo_board(key, attacker, **kw):
    return under(T203.board(attacker, **kw), key)


def run(key, attacker, *sides, mode=None, **kw):
    st = with_coin_results(mewtwo_board(key, attacker, **kw), *sides)
    done = apply_command(st, UseAttack(1, 0)) if mode is None else apply_kernel(st, UseAttack(1, 0), preflight=mode)
    return st, done


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


def new_events(st, done):
    return [dict(e) for e in done.log[len(st.log):]]


class RegistrationTest(unittest.TestCase):
    def test_tr44_set_members_and_digests(self):
        spec = C.SETS[TR44]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        self.assertEqual(len(C.SETS[TR43].members), 62)
        self.assertEqual(spec.members, C.SETS[TR43].members + ((CONV_ID, 1),))
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR44])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (FB1,))
        self.assertEqual(convention.content["paths"], PATHS)
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-21", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if FB1 in c.scenes], [(CONV_ID, 1)])
        self.assertEqual([K.FOCUS_BAND_ELEMENT_PATH, K.FOCUS_BAND_LATER_DAMAGE_PATH, K.FOCUS_BAND_DAMAGE_SOURCE_PATH], PATHS)

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_by_path_only_in_tr44(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            for path in PATHS:
                self.assertIsNone(C.continuation_for_path(mewtwo_board(key, NIGHTMARE), FB1, path), (key, path))
        for path in PATHS:
            found = C.continuation_for_path(mewtwo_board(TR44, NIGHTMARE), FB1, path)
            self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), FB1, FB1))
        self.assertIsNone(C.continuation_for_path(mewtwo_board(TR44, NIGHTMARE), FB1, "counters"))  # ダメージカウンターの経路は入れない

    def test_every_stop_site_passes_its_path_except_the_counters(self):
        """止める 4 か所のうち 3 か所が経路を渡し、ダメージカウンターの所（のせたあとに確かめる）は渡さない（今までどおり止める）。"""
        kernel = (ROOT / "kyuura_engine" / "resolution" / "kernel.py").read_text(encoding="utf-8")
        programs = (ROOT / "kyuura_engine" / "resolution" / "programs.py").read_text(encoding="utf-8")
        self.assertIn('"HP 以上になったあとにさらにダメージを受ける", FOCUS_BAND_LATER_DAMAGE_PATH)', kernel)
        self.assertIn('f"HP 以上になったあとの{what}", FOCUS_BAND_DAMAGE_SOURCE_PATH)', kernel)
        self.assertIn('f"HP 以上になったあとのワザ {self.key} の要素", FOCUS_BAND_ELEMENT_PATH)', programs)
        self.assertIn('focus_band_timing(run.res, pokemon, "HP 以上になったあとのダメージカウンター")  # v0.81（FB1）', programs)

    def test_engine_does_not_branch_on_the_convention_name_or_card(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            self.assertIsNone(re.search(rf"[\"']({GASTLY}|neo1-088)[\"']", path.read_text(encoding="utf-8")), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_stop_before_the_declaration(self):
        for key in STRICT_SETS:
            for attacker in (NIGHTMARE, POISON_STING):
                for mode in (None,) + tuple(PREFLIGHT_MODES):
                    with self.subTest(key=key, attacker=attacker["card"], mode=mode):
                        st = with_coin_results(mewtwo_board(key, attacker), H, H)
                        before = snap(st)
                        with self.assertRaises(UnsupportedError) as caught:
                            apply_command(st, UseAttack(1, 0)) if mode is None else apply_kernel(st, UseAttack(1, 0), preflight=mode)
                        self.assertEqual(caught.exception.code, FB1)
                        self.assertEqual(snap(st), before)


class AppliesTest(unittest.TestCase):
    def check_record(self, st, done, result):
        [record] = records(done)
        self.assertEqual({k: record[k] for k in FIELDS}, {"player": 0, "pokemon_id": st.players[0].active.pokemon_id})
        ev = new_events(st, done)
        i = next(i for i, e in enumerate(ev) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        self.assertEqual([ev[i + 1]["kind"], ev[i + 1]["source"], ev[i + 1]["result"]], ["coin_flip", "trainer", result])
        self.assertEqual((ev[i + 2]["kind"], ev[i + 2]["survived"]), ("focus_band", result == "heads"))
        self.assertEqual([e["kind"] for e in ev[:2]], ["attack", "damage"])  # 記録は、ダメージのあと・あとの効果の前
        self.assertEqual(sum(1 for e in ev if e["kind"] == "focus_band"), 1)  # きぜつの判定の窓で投げ直さない
        audited(self, done)
        return ev

    def test_heads_band_survives_and_falls_asleep(self):
        st, done = run(TR44, NIGHTMARE, H, T)  # ハチマキ「おもて」・番の終わりのねむりのコイン「うら」（ねむったまま）
        ev = self.check_record(st, done, "heads")
        mewtwo = done.players[0].active
        self.assertEqual(mewtwo.damage, 50)  # 残りHP 10
        self.assertTrue(mewtwo.conditions.asleep)
        self.assertNotIn("knock_out", [e["kind"] for e in ev])
        self.assertIn(T203.BAND, [done.cards[u].card_id for u in done.players[0].discard])

    def test_tails_band_knocks_out_without_the_effect(self):
        st, done = run(TR44, NIGHTMARE, T)
        ev = self.check_record(st, done, "tails")
        self.assertEqual(sum(1 for e in ev if e["kind"] == "knock_out"), 1)
        self.assertNotIn("special_condition", [e["kind"] for e in ev])

    def test_poison_sting_coin_follows_the_band_coin(self):
        """「どくばり」: ハチマキ「おもて」のあと、どくのコインを投げる。「うら」なら、どくのコインは投げない（処理の対象がない）。"""
        st, done = run(TR44, POISON_STING, H, H)
        ev = self.check_record(st, done, "heads")
        self.assertEqual([(e["source"], e["result"]) for e in ev if e["kind"] == "coin_flip"][:2], [("trainer", "heads"), ("attack", "heads")])
        self.assertIn("special_condition", [e["kind"] for e in ev])
        st, done = run(TR44, POISON_STING, T, H)
        ev = self.check_record(st, done, "tails")
        self.assertEqual([(e["source"], e["result"]) for e in ev if e["kind"] == "coin_flip"], [("trainer", "tails")])

    def test_every_preflight_mode_matches_the_direct_command(self):
        for attacker, sides in ((NIGHTMARE, (H, T)), (NIGHTMARE, (T,)), (POISON_STING, (H, H)), (POISON_STING, (T, H))):
            _, direct = run(TR44, attacker, *sides)
            for mode in PREFLIGHT_MODES:
                with self.subTest(attacker=attacker["card"], sides=sides, mode=mode):
                    self.assertEqual(snap(run(TR44, attacker, *sides, mode=mode)[1]), snap(direct))


class BoundaryTest(unittest.TestCase):
    def test_paralysis_coin_scene_is_unchanged(self):
        """v0.203 のマヒのコインの場面（ゼニガメの「あわ」）は、どの集合でも同じ処理（TR43 と同じログ。規約の記録なし）。"""
        for sides in ((H, H), (T, H)):
            logs = [[dict(e) for e in run(key, BUBBLE, *sides)[1].log] for key in (TR44, TR43)]
            self.assertEqual(logs[0], logs[1])
            self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])

    def test_without_band_or_with_hp_left_nothing_changes(self):
        for kw in ({"band": False}, {"damage": 30}):  # 「あくむ」は弱点で 20（ダメージ 30 なら残りHPが残る）
            logs = [[dict(e) for e in run(key, NIGHTMARE, H, **kw)[1].log] for key in (TR44, TR43)]
            self.assertEqual(logs[0], logs[1], kw)
            self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])


class VisibilityTest(unittest.TestCase):
    def test_record_is_public_and_the_same_for_everyone(self):
        done = run(TR44, NIGHTMARE, H, T)[1]
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class SnapshotTest(unittest.TestCase):
    def test_restore_before_the_attack(self):
        st = mewtwo_board(TR44, NIGHTMARE)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(st)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR44))
        self.assertEqual(snap(apply_command(with_coin_results(report.state.clone(), H, T), UseAttack(1, 0))),
                         snap(apply_command(with_coin_results(st.clone(), H, T), UseAttack(1, 0))))


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr44(self):
        game = A.HostedGame(with_coin_results(mewtwo_board(TR44, NIGHTMARE), H, T))
        self.assertEqual(game.submit(UseAttack(1, 0), submitter=1).outcome, D.ACCEPTED)
        game = A.HostedGame(with_coin_results(mewtwo_board(C.DEFAULT_SET, NIGHTMARE), H, T))
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(1, 0), submitter=1).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)


class AuditTest(unittest.TestCase):
    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for label, done in (("heads", run(TR44, NIGHTMARE, H, T)[1]), ("tails", run(TR44, NIGHTMARE, T)[1]), ("sting", run(TR44, POISON_STING, H, H)[1])):
            self.assertEqual(s2a_problems(done), [], label)
            for name, change in (("extra_field", lambda log, i: log[i].update(source="x#0")), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                                 ("bad_id", lambda log, i: log[i].update(pokemon_id="1")), ("bad_player", lambda log, i: log[i].update(player=2)),
                                 ("other_player", lambda log, i: log[i].update(player=1 - log[i]["player"])),
                                 ("other_pokemon", lambda log, i: log[i].update(pokemon_id=log[i]["pokemon_id"] + 1)),
                                 ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_SHIFT_COLOR_DURATION", code="UNRESOLVED_SHIFT_COLOR_DURATION")),
                                 ("wrong_version", lambda log, i: log[i].update(version=2)),
                                 ("moved_after", lambda log, i: log.insert(i + 1, log.pop(i))),
                                 ("twice", lambda log, i: log.insert(i, dict(log[i]))),
                                 ("no_coin", lambda log, i: log.pop(i + 1)),
                                 ("other_coin", lambda log, i: log[i + 1].update(source="attack")),
                                 ("band_result_differs", lambda log, i: log[i + 2].update(survived=not log[i + 2]["survived"])),
                                 ("before_the_attack", lambda log, i: log.insert(max(j for j in range(i) if log[j]["kind"] == "attack"), log.pop(i)))):
                with self.subTest(label=label, name=name):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = run(TR44, NIGHTMARE, H, T)[1]
        done.conventions = C.registered_identity(TR43)
        self.assertNotEqual(s2a_problems(done), [])


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr44-v0.294.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr44-v0.294.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR44[0], 1, C.PINNED_SET_DIGESTS[TR44], len(C.SETS[TR44].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["paths"], convention.content["paths"])
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR44@1", FB1, data["convention"]["digest"], data["set"]["digest"], "2026-12-21", "公式の裁定でも"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr44-v0.294.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
