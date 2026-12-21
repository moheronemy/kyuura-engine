"""v0.295（docs/play-convention-tr45-v0.295.md）: ［ときわたり］の「相手のワザのダメージで残りHPがなくなったとき、コインを投げる」は、残りHPがなくなった時点で投げる
（TW1）プレイ用の続行規約 PC-TIME-TRAVEL-COIN-AT-HP-ZERO@1（開発用の集合 CS-KYUURA-PLAY-TR45@1）。

利用者の決定（2026-12-21。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F2 の案 1 のうち、［ときわたり］の部分）。明示的に選んだ TR45 の集合だけで有効。プレイ用の
取り決めで、公式の裁定ではない（TW1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも v0.117 のテストの盤面: ダメージ 40 のセレビィ（HP 50）に、相手が 10 のワザを使う。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・経路の照会）
- 厳密側（既定の集合・TR43・TR44）は今のまま止まる（ゴースの「したでなめる」・ゼニガメの「あわ」・ポッポの「かぜおこし」）
- TR45: ［ときわたり］の「おもて」はその時点で山札にもどり、あとの効果（マヒのコイン・入れ替え）は与えない。「うら」は効果を与えずにきぜつ。きぜつの判定の窓で投げ直さない
- 境界: ダメージだけのワザ・ほかのきぜつの判定の効果と重なる場面（TW2。TR44 のハチマキの経路でも止める）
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
from kyuura_engine import effects as E
from kyuura_engine import snapshot as S
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import kernel as K
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr44_v0_294 as T44
from tests import test_retreat_return_active_powers_v0_117 as T117
from tests.helpers import apply_kernel, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR45, TR44, TR43 = ("CS-KYUURA-PLAY-TR45", 1), ("CS-KYUURA-PLAY-TR44", 1), ("CS-KYUURA-PLAY-TR43", 1)
CONV_ID = "PC-TIME-TRAVEL-COIN-AT-HP-ZERO"
TW1, TW2 = E.TIME_TRAVEL_TIMING_CODE, E.TIME_TRAVEL_OVERLAP_CODE
PATHS = ["attack_element_target"]
STRICT_SETS = (C.DEFAULT_SET, TR43, TR44)
EXISTING_SET_DIGESTS = {**T44.EXISTING_SET_DIGESTS, TR44: "sha256:7ebcfb66f7da04629f3954d0da75e08de60d4650a9d9196c3d9c8d2eda786080"}
under, snap, audited = T11.under, T11.snap, T11.audited
H, T = T117.HD, T117.TL
FIELDS = ["player", "pokemon_id"]
CELEBI = T117.CELEBI
LICK = ("PMCG3-029", (T117.PS,))  # ゴースの「したでなめる」（10・「おもて」ならマヒ。監査で出た場面と同じ形）
BUBBLE = ("PMCG1-023", (T117.W,))  # ゼニガメの「あわ」（10・「おもて」ならマヒ）
GUST = ("PMCG1-059", (T117.W, T117.W))  # ポッポの「かぜおこし」（10・相手の対戦ポケモンを入れ替える。相手が選ぶ）


def celebi_board(key, attacker, *, bench=(T117.H.RATTATA,), damage=40, **extra):
    card, energy = attacker
    return under(T117.board(T117.mon(card, energy), opponent=T117.mon(CELEBI, (T117.PS,), damage=damage, **extra), opponent_bench=bench), key)


def run(key, attacker, *sides, mode=None, **kw):
    st = with_coin_results(celebi_board(key, attacker, **kw), *sides)
    done = apply_command(st, UseAttack(0, 0)) if mode is None else apply_kernel(st, UseAttack(0, 0), preflight=mode)
    return st, done


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


def new_events(st, done):
    return [dict(e) for e in done.log[len(st.log):]]


class RegistrationTest(unittest.TestCase):
    def test_tr45_set_members_and_digests(self):
        spec = C.SETS[TR45]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        self.assertEqual(len(C.SETS[TR44].members), 63)
        self.assertEqual(spec.members, C.SETS[TR44].members + ((CONV_ID, 1),))
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR45])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (TW1,))
        self.assertEqual(convention.content["paths"], PATHS)
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-21", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if TW1 in c.scenes], [(CONV_ID, 1)])
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if TW2 in c.scenes], [])
        self.assertEqual([K.TIME_TRAVEL_ELEMENT_PATH], PATHS)

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_by_path_only_in_tr45(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for_path(celebi_board(key, LICK), TW1, PATHS[0]), key)
        found = C.continuation_for_path(celebi_board(TR45, LICK), TW1, PATHS[0])
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), TW1, TW1))
        for path in ("later_damage", "damage_source_effect", "counters"):
            self.assertIsNone(C.continuation_for_path(celebi_board(TR45, LICK), TW1, path), path)

    def test_only_the_element_site_passes_the_path(self):
        """TW1 で止める所のうち、ワザの要素の対象の所だけが経路を渡す（ほかは今までどおり止める）。"""
        kernel = (ROOT / "kyuura_engine" / "resolution" / "kernel.py").read_text(encoding="utf-8")
        programs = (ROOT / "kyuura_engine" / "resolution" / "programs.py").read_text(encoding="utf-8")
        self.assertIn('knockout_survival_timing(self.res, pokemon, f"HP 以上になったあとのワザ {self.key} の要素", TIME_TRAVEL_ELEMENT_PATH)', programs)
        self.assertEqual(programs.count("TIME_TRAVEL_ELEMENT_PATH"), 2)
        self.assertEqual(kernel.count("TIME_TRAVEL_ELEMENT_PATH"), 1)  # 定義だけ
        self.assertIn('time_travel_timing(res, pokemon, "HP 以上になったあとにさらにダメージを受ける")  # v0.117（TW1）', kernel)

    def test_engine_does_not_branch_on_the_convention_name_or_card(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            self.assertIsNone(re.search(rf"[\"']({CELEBI}|PMCG3-029|PMCG1-059)[\"']", path.read_text(encoding="utf-8")), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_stop_before_the_declaration(self):
        for key in STRICT_SETS:
            for attacker in (LICK, BUBBLE, GUST):
                for mode in (None,) + tuple(PREFLIGHT_MODES):
                    with self.subTest(key=key, attacker=attacker[0], mode=mode):
                        st = with_coin_results(celebi_board(key, attacker), H, H)
                        before = snap(st)
                        with self.assertRaises(UnsupportedError) as caught:
                            apply_command(st, UseAttack(0, 0)) if mode is None else apply_kernel(st, UseAttack(0, 0), preflight=mode)
                        self.assertEqual(caught.exception.code, TW1)
                        self.assertEqual(snap(st), before)


class AppliesTest(unittest.TestCase):
    def check_record(self, st, done, result):
        [record] = records(done)
        celebi = st.players[1].active
        self.assertEqual({k: record[k] for k in FIELDS}, {"player": 1, "pokemon_id": celebi.pokemon_id})
        ev = new_events(st, done)
        i = next(i for i, e in enumerate(ev) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        self.assertEqual([ev[i + 1]["kind"], ev[i + 1]["player"], ev[i + 1]["source"], ev[i + 1]["result"]], ["coin_flip", 1, "power", result])
        self.assertEqual((ev[i + 2]["kind"], ev[i + 2]["result"]), ("time_travel", result))
        self.assertEqual([e["kind"] for e in ev[:2]], ["attack", "damage"])  # 記録は、ダメージのあと・あとの要素の前
        self.assertEqual(sum(1 for e in ev if e["kind"] == "time_travel"), 1)  # きぜつの判定の窓で投げ直さない
        self.assertEqual(sum(1 for e in ev if e["kind"] == "coin_flip"), 1)  # マヒのコインは投げない（処理の対象がない）
        self.assertNotIn("special_condition", [e["kind"] for e in ev])
        audited(self, done)
        return ev

    def test_heads_returns_to_the_deck_at_once(self):
        for attacker in (LICK, BUBBLE):
            with self.subTest(attacker=attacker[0]):
                st, done = run(TR45, attacker, H)
                celebi = st.players[1].active
                ev = self.check_record(st, done, "heads")
                self.assertEqual([e["kind"] for e in ev[-3:]], ["time_travel", "return_in_play_to_deck", "shuffle"])
                self.assertNotIn("knock_out", [e["kind"] for e in ev])
                self.assertTrue({celebi.card, *celebi.energy} <= set(done.players[1].deck))
                self.assertEqual(len(done.players[0].prizes), 6)  # サイドは取られない
                self.assertEqual((done.decision.kind, done.decision.player), ("promote_active", 1))

    def test_tails_knocks_out_without_the_effect(self):
        for attacker in (LICK, BUBBLE):
            with self.subTest(attacker=attacker[0]):
                st, done = run(TR45, attacker, T)
                ev = self.check_record(st, done, "tails")
                self.assertEqual(sum(1 for e in ev if e["kind"] == "knock_out"), 1)
                self.assertEqual(done.decision.kind, "take_prize")

    def test_gust_skips_the_switch(self):
        """「かぜおこし」: 「おもて」で山札にもどったあと、入れ替えは飛ばす（対象がいない）。相手が新しいバトルポケモンを出す。控えがいなければ、その時点で終わる。"""
        st, done = run(TR45, GUST, H)
        ev = self.check_record(st, done, "heads")
        self.assertIn("forced_switch_skipped", [e["kind"] for e in ev])
        self.assertEqual((done.decision.kind, done.decision.player), ("promote_active", 1))
        st, done = run(TR45, GUST, T)
        ev = self.check_record(st, done, "tails")
        self.assertEqual([e["kind"] for e in ev][-2:], ["forced_switch_skipped", "knock_out"])
        st, done = run(TR45, GUST, H, bench=())
        ev = self.check_record(st, done, "heads")
        self.assertEqual(ev[-1]["kind"], "game_end")
        self.assertEqual(ev[-1]["winner"], 0)

    def test_every_preflight_mode_matches_the_direct_command(self):
        for attacker, sides in ((LICK, (H,)), (LICK, (T,)), (GUST, (H,)), (GUST, (T,))):
            _, direct = run(TR45, attacker, *sides)
            for mode in PREFLIGHT_MODES:
                with self.subTest(attacker=attacker[0], sides=sides, mode=mode):
                    self.assertEqual(snap(run(TR45, attacker, *sides, mode=mode)[1]), snap(direct))


class BoundaryTest(unittest.TestCase):
    def test_damage_only_attack_and_hp_left_are_unchanged(self):
        """ダメージだけのワザ（v0.117 のエビワラー）・残りHPが残る場面は、TR44 と同じログ（規約の記録なし。コインはきぜつの判定の窓）。"""
        for sides in ((H,), (T,)):
            logs = []
            for key in (TR45, TR44):
                state = under(T117.board(T117.mon(T117.H.HITMONCHAN, (T117.F, T117.F, T117.F)), opponent=T117.mon(CELEBI, (T117.PS,), damage=30)), key)
                logs.append([dict(e) for e in apply_command(with_coin_results(state, *sides), UseAttack(0, 1)).log])
            self.assertEqual(logs[0], logs[1])
            self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])
        logs = [[dict(e) for e in run(key, LICK, H, H, damage=0)[1].log] for key in (TR45, TR44)]
        self.assertEqual(logs[0], logs[1])

    def test_overlap_with_focus_band_still_stops(self):
        """きあいのハチマキもついたセレビィ: TR45 では、［ときわたり］のコインを投げる前に TW2 で止める（ハチマキのコインを先に投げる経路があっても、順番は決めていない）。
        ほかの集合は今までどおり（「したでなめる」は v0.203 のハチマキのコインのあと TW1、「かぜおこし」は厳密側で FB1・TR44 でハチマキのコインのあと TW1）。"""
        band = {"trainers": [("neo1-088", None)]}
        for attacker, expected in ((LICK, {TR45: TW2, TR44: TW1, TR43: TW1, C.DEFAULT_SET: TW1}),
                                   (GUST, {TR45: TW2, TR44: TW1, TR43: E.FOCUS_BAND_TIMING_CODE, C.DEFAULT_SET: E.FOCUS_BAND_TIMING_CODE})):
            for key, code in expected.items():
                with self.subTest(attacker=attacker[0], key=key):
                    st = with_coin_results(celebi_board(key, attacker, **band), H, H)
                    before = snap(st)
                    with self.assertRaises(UnsupportedError) as caught:
                        apply_command(st, UseAttack(0, 0))
                    self.assertEqual(caught.exception.code, code)
                    self.assertEqual(snap(st), before)


class VisibilityTest(unittest.TestCase):
    def test_record_is_public_and_the_same_for_everyone(self):
        done = run(TR45, LICK, H)[1]
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class SnapshotTest(unittest.TestCase):
    def test_restore_before_the_attack(self):
        st = celebi_board(TR45, LICK)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(st)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR45))
        for sides in ((H,), (T,)):
            self.assertEqual(snap(apply_command(with_coin_results(report.state.clone(), *sides), UseAttack(0, 0))),
                             snap(apply_command(with_coin_results(st.clone(), *sides), UseAttack(0, 0))))


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr45(self):
        game = A.HostedGame(with_coin_results(celebi_board(TR45, LICK), H))
        self.assertEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        game = A.HostedGame(with_coin_results(celebi_board(TR44, LICK), H))
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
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
        for label, done in (("heads", run(TR45, LICK, H)[1]), ("tails", run(TR45, LICK, T)[1]), ("gust", run(TR45, GUST, H)[1])):
            self.assertEqual(s2a_problems(done), [], label)
            for name, change in (("extra_field", lambda log, i: log[i].update(source="x#0")), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                                 ("bad_id", lambda log, i: log[i].update(pokemon_id="1")), ("bad_player", lambda log, i: log[i].update(player=2)),
                                 ("other_player", lambda log, i: log[i].update(player=1 - log[i]["player"])),
                                 ("other_pokemon", lambda log, i: log[i].update(pokemon_id=log[i]["pokemon_id"] + 1)),
                                 ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_FOCUS_BAND_TIMING", code="UNRESOLVED_FOCUS_BAND_TIMING")),
                                 ("wrong_version", lambda log, i: log[i].update(version=2)),
                                 ("moved_after", lambda log, i: log.insert(i + 1, log.pop(i))),
                                 ("twice", lambda log, i: log.insert(i, dict(log[i]))),
                                 ("no_coin", lambda log, i: log.pop(i + 1)),
                                 ("other_coin", lambda log, i: log[i + 1].update(source="attack")),
                                 ("result_differs", lambda log, i: log[i + 2].update(result="tails" if log[i + 2]["result"] == "heads" else "heads")),
                                 ("flipped_again", lambda log, i: log.append(dict(log[i + 2]))),
                                 ("before_the_attack", lambda log, i: log.insert(max(j for j in range(i) if log[j]["kind"] == "attack"), log.pop(i)))):
                with self.subTest(label=label, name=name):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = run(TR45, LICK, H)[1]
        done.conventions = C.registered_identity(TR44)
        self.assertNotEqual(s2a_problems(done), [])


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr45-v0.295.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr45-v0.295.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR45[0], 1, C.PINNED_SET_DIGESTS[TR45], len(C.SETS[TR45].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["paths"], convention.content["paths"])
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR45@1", TW1, data["convention"]["digest"], data["set"]["digest"], "2026-12-21", "公式の裁定でも"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr45-v0.295.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
