"""v0.286（docs/play-convention-tr37-v0.286.md）: ［へんしょく］で変えた色がいつまで続くか（VS1）のプレイ用の続行規約 PC-SHIFT-COLOR-KEEPS@1
（開発用の集合 CS-KYUURA-PLAY-TR37@1）。

利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F3 の案 A: ［へんしょく］で変えた色は、場をはなれる・進化する・もう一度変えるまで続く
（ベンチにもどったあと・力が消えているあいだも））。明示的に選んだ TR37 の集合だけで有効。プレイ用の取り決めで、公式の裁定ではない（VS1 の停止コードは厳密側・既存の集合で
active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR36）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR37: 監査の対局で出た場面（前の番に超にしたモルフォンの「りんぷん」）・ベンチにもどったあと・ねむりのあいだ。変えた色を 1 つの読み方にする
- 境界: 変えた記録がない・使った番のうちは、1 つ前の集合と同じログ。進化すれば記録は消える（印刷の色）
- 記録は書かない（観測の determined が真）。状態の確かめ・ログの監査・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest
from dataclasses import replace

from kyuura_engine import Retreat, UseAttack, UsePokemonPower, check_invariants
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.cards import EnergyType
from kyuura_engine.effects import type_readings, type_shift_determined
from kyuura_engine.observation import observe
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.state import Asleep
from tests import test_effective_pokemon_properties_v0_48 as V
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr34_v0_283 as T34
from tests import test_play_convention_tr36_v0_285 as T36
from tests.helpers import apply_kernel

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR37, TR36 = ("CS-KYUURA-PLAY-TR37", 1), ("CS-KYUURA-PLAY-TR36", 1)
CONV_ID = "PC-SHIFT-COLOR-KEEPS"
VS1 = "UNRESOLVED_SHIFT_COLOR_DURATION"
STRICT_SETS = (C.DEFAULT_SET, TR36)
EXISTING_SET_DIGESTS = {**T36.EXISTING_SET_DIGESTS, TR36: "sha256:b3762b3d53af01d34f3d64d8f9f5ef1882a87e2339881de2c85c993a1c140369"}
under, snap, audited = T11.under, T11.snap, T11.audited
PSY, GRASS = EnergyType.PSYCHIC, EnergyType.GRASS


def shifted(key, *, opponent=None, bench=(V.SABRINAS_GASTLY,)):
    """7 番。プレイヤー 0 のモルフォンが［へんしょく］で超になる（相手のバトル場はエビワラー。弱点 超）。"""
    state = under(V.board(V.mon(V.VENOMOTH, (V.G, V.G)), opponent or V.mon(V.HITMONCHAN, (V.F, V.F, V.F)), bench=bench), key)
    pending = apply_kernel(state, UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
    return V.answer(pending, (V.color(PSY),))


def next_turn(key, **kw):
    """監査の対局の場面: 前の自分の番に超にしたモルフォンが、次の自分の番に「りんぷん」を使う。"""
    return V.end_turn(V.end_turn(shifted(key, **kw)))


def benched(key):
    """使った番のうちに、にげてベンチにもどったモルフォン。"""
    state = under(V.board(V.mon(V.VENOMOTH, (V.G, V.G)), bench=(V.RATTATA, V.SABRINAS_GASTLY)), key)
    venomoth = state.players[0].active.pokemon_id
    state = V.answer(apply_kernel(state, UsePokemonPower(0, venomoth, 0)), (V.color(PSY),))
    state = apply_kernel(state, Retreat(0, (), state.players[0].bench[0].card))
    return state, state.find_pokemon(venomoth)[1]


def asleep(key):
    """前の番に超にしたモルフォンが、ねむり（この力は消える）。"""
    state = next_turn(key).clone()
    active = state.players[0].active
    active.conditions = replace(active.conditions, exclusive=Asleep())
    return state


class RegistrationTest(unittest.TestCase):
    def test_tr37_set_members_and_digests(self):
        spec = C.SETS[TR37]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        self.assertEqual(len(C.SETS[TR36].members), 55)
        self.assertEqual(spec.members, C.SETS[TR36].members + ((CONV_ID, 1),))
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR37])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (VS1,))
        self.assertEqual(convention.content["record"], [])
        self.assertIn("2026-12-20", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if VS1 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr37(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(next_turn(key), VS1), key)
        found = C.continuation_for(next_turn(TR37), VS1)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), VS1, VS1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_in_every_mode(self):
        for key in STRICT_SETS:
            state = next_turn(key)
            self.assertEqual(type_readings(state, state.players[0].active), (PSY, GRASS))
            for mode in (None,) + tuple(PREFLIGHT_MODES):
                with self.subTest(key=key, mode=mode):
                    T34.stops(self, state, UseAttack(0, 0), VS1, mode)

    def test_strict_sets_keep_two_readings_on_the_bench_and_asleep(self):
        for key in STRICT_SETS:
            _, moved = benched(key)
            state, _ = benched(key)
            self.assertEqual(type_readings(state, moved), (PSY, GRASS), key)
            sleeping = asleep(key)
            self.assertEqual(type_readings(sleeping, sleeping.players[0].active), (PSY, GRASS), key)


class AppliesTest(unittest.TestCase):
    def test_scale_dust_next_turn_uses_the_shifted_color(self):
        """監査の対局の場面: 前の番に超にしたモルフォンの「りんぷん」10 は、弱点 超のエビワラーに 20。どの先読みの方法でも同じ。"""
        results = []
        for mode in PREFLIGHT_MODES:
            state = next_turn(TR37)
            self.assertEqual(type_readings(state, state.players[0].active), (PSY,))
            done = V.attack(state, 0, V.T, mode=mode)
            self.assertEqual(V.damage_amounts(done, len(state.log)), [20], mode)
            audited(self, done)
            results.append(snap(done))
        self.assertEqual(len(set(results)), 1)

    def test_bench_and_asleep_keep_the_shifted_color(self):
        state, moved = benched(TR37)
        self.assertTrue(moved.type_shift.returned_to_bench)
        self.assertEqual(type_readings(state, moved), (PSY,))
        shown = next(p for p in observe(state, 0)["players"][0]["bench"] if p["pokemon_id"] == moved.pokemon_id)
        self.assertEqual((shown["pokemon_type"], shown["pokemon_type_readings"], shown["type_shift"]["determined"]), ("psychic", ["psychic"], True))
        audited(self, state)
        sleeping = asleep(TR37)
        self.assertEqual(type_readings(sleeping, sleeping.players[0].active), (PSY,))
        self.assertTrue(type_shift_determined(sleeping, sleeping.players[0].active))
        self.assertEqual(check_invariants(sleeping), [])

    def test_using_the_power_again_replaces_the_color(self):
        state = next_turn(TR37)
        venomoth = state.players[0].active.pokemon_id
        again = V.answer(apply_kernel(state, UsePokemonPower(0, venomoth, 0)), (V.color(EnergyType.FIGHTING),))
        self.assertEqual(type_readings(again, again.players[0].active), (EnergyType.FIGHTING,))
        shift = [e for e in again.log if e["kind"] == "type_shift"][-1]
        self.assertEqual((shift["previous_color"], shift["color"]), ("psychic", "fighting"))


class BoundaryTest(unittest.TestCase):
    def test_same_turn_and_no_record_are_the_same_as_the_previous_set(self):
        for label, build in (("same_turn", shifted), ("no_record", lambda key: under(V.board(V.mon(V.VENOMOTH, (V.G, V.G))), key))):
            logs = []
            for key in (TR37, TR36):
                done = V.attack(build(key), 0, V.T)
                logs.append([dict(e) for e in done.log])
            self.assertEqual(logs[0], logs[1], label)

    def test_no_convention_record_is_written(self):
        done = V.attack(next_turn(TR37), 0, V.T)
        self.assertFalse([e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr37(self):
        game = A.HostedGame(next_turn(TR37).clone())
        self.assertEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        game = A.HostedGame(next_turn(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_reading(self):
        state = next_turn(TR37)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR37))
        self.assertEqual(type_readings(report.state, report.state.players[0].active), (PSY,))
        self.assertEqual(snap(V.attack(report.state, 0, V.T)), snap(V.attack(state, 0, V.T)))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr37-v0.286.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr37-v0.286.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR37[0], 1, C.PINNED_SET_DIGESTS[TR37], len(C.SETS[TR37].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR37@1", VS1, data["convention"]["digest"], data["set"]["digest"], "2026-12-20", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr37-v0.286.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
