"""v0.271（docs/play-convention-tr24-v0.271.md）: 弱点（抵抗力）のないポケモンの弱点（抵抗力）を「かえる」ワザ（PG1）のプレイ用の続行規約
PC-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED@1（開発用の集合 CS-KYUURA-PLAY-TR24@1）。

利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E9 の案 A: 弱点・抵抗力がなければ何もしない）。明示的に選んだ TR24 の集合だけで有効。
プレイ用の取り決めで、史実の裁定の確定ではない（PG1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR23）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR24: 弱点のない相手への「テクスチャー1」・抵抗力のないポケモンが相手のワザとして使う「テクスチャー2」（「変えてよい」ワザもふくむ）は、色を選ばず何もしない
- 弱点・抵抗力のあるポケモンの処理は、既定の集合と同じログ
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import ResolveDecision, UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import effects as E
from kyuura_engine import snapshot as S
from kyuura_engine.cards import EnergyType
from kyuura_engine.decisions import SELECT_COLOR
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_effective_pokemon_properties_v0_48 as S48
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr23_v0_270 as T23
from tests.helpers import apply_kernel, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR24, TR23 = ("CS-KYUURA-PLAY-TR24", 1), ("CS-KYUURA-PLAY-TR23", 1)
CONV_ID = "PC-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED"
PG1 = "UNRESOLVED_CHANGE_ABSENT_WEAKNESS_RESISTANCE"
STRICT_SETS = (C.DEFAULT_SET, TR23)
EXISTING_SET_DIGESTS = {**T23.EXISTING_SET_DIGESTS, TR23: "sha256:0199a6958c512eb90952b58d98c69c17e864f11802825e782903c01b3c34794d"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
W, P = S48.W, S48.P
TEXTURE_1, TEXTURE_2 = 0, 1  # ポリゴン（PMCG1-064）のワザの位置。ポリゴン（ES1-033）の「テクスチャー2」（変えてよい）も 1
FIELDS = ["player", "source", "target_owner", "pokemon_id", "element"]


# ---------------------------------------------------------------- 盤面


def no_weakness(key):
    """ポリゴンの「テクスチャー1」。相手の対戦ポケモン（ナツメのゴース）に弱点がない（既定の集合では宣言の前に PG1）。"""
    return under(S48.board(S48.mon(S48.PORYGON, (W,)), S48.mon(S48.SABRINAS_GASTLY, (P,))), key)


def with_weakness(key):
    """ポリゴンの「テクスチャー1」。相手の対戦ポケモン（コラッタ）に弱点がある（どの集合でも色を選ぶ）。"""
    return under(S48.board(S48.mon(S48.PORYGON, (W,)), S48.mon(S48.RATTATA)), key)


def copier(key, porygon):
    """抵抗力のないカスミのコダックが、「ちょうのうりょく」で相手のポリゴン ``porygon`` のワザを使う（コインは 3 枚とも「おもて」）。"""
    return with_coin_results(under(S48.board(S48.mon(S48.MISTYS_PSYDUCK, (P, P)), S48.mon(porygon, ())), key), *([S48.H] * 3))


def own_resistance(key):
    """ポリゴン自身（抵抗力 超）の「テクスチャー2」（どの集合でも色を選ぶ）。"""
    return under(S48.board(S48.mon(S48.PORYGON, (W, W)), S48.mon(S48.HITMONCHAN, (S48.F, S48.F, S48.F))), key)


def declare(state, index=TEXTURE_1, mode=None):
    return apply_kernel(state, UseAttack(0, index)) if mode is None else apply_kernel(state, UseAttack(0, index), preflight=mode)


def answer(state, *choices):
    return apply_kernel(state, ResolveDecision(state.decision.player, state.decision.id, tuple(choices)))


def record_of(done):
    (record,) = [e for e in done.log if e["kind"] == "convention_applied"]
    return record


def stops(test, state, command, mode=None):
    before = snap(state)
    with test.assertRaises(UnsupportedError) as raised:
        apply_kernel(state, command) if mode is None else apply_kernel(state, command, preflight=mode)
    test.assertEqual(raised.exception.code, PG1)
    test.assertEqual(snap(state), before)


class RegistrationTest(unittest.TestCase):
    def test_tr24_set_members_and_digests(self):
        spec = C.SETS[TR24]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr23 = C.SETS[TR23]
        self.assertEqual(len(tr23.members), 41)
        self.assertEqual(spec.members, tr23.members + ((CONV_ID, 1),))  # TR23@1 の 41 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR24])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (PG1,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-18", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if PG1 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr24(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(no_weakness(key), PG1), key)
        found = C.continuation_for(no_weakness(TR24), PG1)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), PG1, PG1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                for mode in PREFLIGHT_MODES:
                    stops(self, no_weakness(key), UseAttack(0, TEXTURE_1), mode)  # 宣言の前に止まる
                    stops(self, copier(key, S48.PORYGON), UseAttack(0, 0), mode)  # 選べるワザに「テクスチャー2」があるので、宣言の前に止まる
                picking = declare(copier(key, H.PORYGON_ES1), 0)
                asking = answer(picking, TEXTURE_2)
                self.assertEqual((asking.decision.kind, asking.decision.min_choices), (SELECT_COLOR, 0))
                self.assertEqual(asking.decision.context_value("unresolved_code"), PG1)
                stops(self, asking, ResolveDecision(0, asking.decision.id, (E.COLORS.index(EnergyType.FIRE),)))  # 「変えてよい」ワザは、色を選ぶと止まる


class NothingHappensTest(unittest.TestCase):
    def check(self, before, done, source, owner, pokemon, change):
        """何もせずワザが終わり、番が進む。色を選ぶ決定は出ない。"""
        kinds = new_kinds(before, done)
        self.assertEqual(kinds.count("convention_applied"), 1)
        self.assertEqual(kinds[kinds.index("convention_applied") + 1], "turn_end")
        for kind in ("persistent_effect_added", "persistent_effect_removed", "color_change_declined"):
            self.assertNotIn(kind, kinds)
        self.assertIsNone(done.decision)
        self.assertEqual(done.current_player, 1)
        holder = done.players[owner].active
        self.assertEqual(holder.pokemon_id, pokemon.pokemon_id)
        self.assertEqual(holder.persistent_effects, ())
        record = record_of(done)
        self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, PG1, PG1))
        self.assertEqual([record[f] for f in FIELDS], [0, source, owner, pokemon.pokemon_id, change])
        audited(self, done)

    def test_opponent_without_weakness(self):
        state = no_weakness(TR24)
        done = declare(state)
        self.assertEqual(new_kinds(state, done)[:2], ["attack", "convention_applied"])
        self.check(state, done, f"{S48.PORYGON}#{TEXTURE_1}", 1, state.players[1].active, "weakness")
        self.assertIsNone(E.weakness_of(done, done.players[1].active))  # 弱点を新しく持たせない

    def test_copied_texture_two_without_resistance(self):
        state = copier(TR24, S48.PORYGON)
        picking = declare(state, 0)
        self.assertEqual(picking.decision.kind, "select_attack")
        self.assertIsNone(picking.decision.context_value("unresolved_choices"))
        done = answer(picking, TEXTURE_2)
        self.check(picking, done, f"{S48.PORYGON}#{TEXTURE_2}", 0, state.players[0].active, "resistance")
        self.assertIsNone(E.resistance_of(done, done.players[0].active)[0])  # 抵抗力を新しく持たせない

    def test_copied_optional_texture_two_without_resistance(self):
        """「変えてよい」ワザも、色を選ぶ決定を出さない（選ぶと止めていた決定）。"""
        state = copier(TR24, H.PORYGON_ES1)
        picking = declare(state, 0)
        done = answer(picking, TEXTURE_2)
        self.check(picking, done, f"{H.PORYGON_ES1}#{TEXTURE_2}", 0, state.players[0].active, "resistance")

    def test_copied_texture_one_still_changes_a_weakness(self):
        """同じ場面でも、弱点のある相手への「テクスチャー1」は今までどおり（規約の記録はない）。"""
        picking = declare(copier(TR24, S48.PORYGON), 0)
        asking = answer(picking, TEXTURE_1)
        self.assertEqual(asking.decision.kind, SELECT_COLOR)
        done = answer(asking, E.COLORS.index(EnergyType.GRASS))
        self.assertEqual(E.weakness_of(done, done.players[1].active), EnergyType.GRASS)
        self.assertFalse([e for e in done.log if e["kind"] == "convention_applied"])
        audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        results = {snap(declare(no_weakness(TR24), mode=mode)) for mode in PREFLIGHT_MODES}
        self.assertEqual(len(results), 1)

    def test_present_weakness_and_resistance_are_the_same_as_the_default_set(self):
        for board, index, color in ((with_weakness, TEXTURE_1, EnergyType.WATER), (own_resistance, TEXTURE_2, EnergyType.FIGHTING)):
            with self.subTest(index=index):
                logs = []
                for key in (TR24, C.DEFAULT_SET):
                    asking = declare(board(key), index)
                    self.assertEqual(asking.decision.kind, SELECT_COLOR)
                    done = answer(asking, E.COLORS.index(color))
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(logs[0], logs[1])
                self.assertEqual([e["kind"] for e in logs[0]].count("persistent_effect_added"), 1)
                self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr24(self):
        game = A.HostedGame(no_weakness(TR24).clone())
        self.assertEqual(game.submit(UseAttack(0, TEXTURE_1), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(record_of(game.state)["element"], "weakness")
        game = A.HostedGame(no_weakness(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, TEXTURE_1), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        picking = declare(copier(TR24, S48.PORYGON), 0)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(picking)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR24))
        self.assertEqual(snap(answer(report.state, TEXTURE_2)), snap(answer(picking, TEXTURE_2)))


class AuditTest(unittest.TestCase):
    def done(self):
        return declare(no_weakness(TR24))

    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        done = self.done()
        self.assertEqual(s2a_problems(done), [])
        record = record_of(done)
        added = {"kind": "persistent_effect_added", "turn": record["turn"], "player": 1, "pokemon_id": record["pokemon_id"], "persistent_effect": "weakness_change",
                 "attack": record["source"]}
        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("bad_pokemon", lambda log, i: log[i].update(pokemon_id="3")), ("bad_player", lambda log, i: log[i].update(player=2)),
                              ("other_user", lambda log, i: log[i].update(player=1)), ("missing_owner", lambda log, i: log[i].pop("target_owner")),
                              ("own_weakness", lambda log, i: log[i].update(target_owner=0)),
                              ("opponent_resistance", lambda log, i: log[i].update(element="resistance")),
                              ("missing_element", lambda log, i: log[i].pop("element")), ("bad_element", lambda log, i: log[i].update(element="hp")),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source="PMCG1-064")),
                              ("twice", lambda log, i: log.insert(i, dict(log[i]))),
                              ("no_declaration", lambda log, i: log.pop(i - 1)),
                              ("effect_added_after", lambda log, i: log.insert(i + 1, dict(added)))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR23)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        records = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(records[0], records[1])
        self.assertEqual(records[0], records[2])
        self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr24-v0.271.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr24-v0.271.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR24[0], 1, C.PINNED_SET_DIGESTS[TR24], len(C.SETS[TR24].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["scene"] for s in data["scenes"]},
                         {"opponent_without_weakness", "copied_texture_two_without_resistance", "copied_optional_texture_two_without_resistance"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR24@1", PG1, data["convention"]["digest"], data["set"]["digest"], "2026-12-18", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.266.md"):
            self.assertIn("play-convention-tr24-v0.271.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
