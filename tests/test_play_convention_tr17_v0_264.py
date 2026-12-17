"""v0.264（docs/play-convention-tr17-v0.264.md）: ポリゴンの「ハイパーテクスチャー」で、色マーカーののっていないポケモンを選んだとき（HX1）のプレイ用の続行規約
PC-HYPER-TEXTURE-UNMARKED@1（開発用の集合 CS-KYUURA-PLAY-TR17@1）。

利用者の決定（2026-12-17。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D7 の案 A: 色マーカーがのっていなければ何もしない）。明示的に選んだ TR17 の集合だけで有効。
プレイ用の取り決めで、史実の裁定の確定ではない（HX1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR16）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR17: のっていないポケモンを選べ、選ぶと何もしない（バトル場・控え・相手のワザとして使うとき）。のっているポケモンを選ぶ処理は、既定の集合と同じログ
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
from kyuura_engine.decisions import SELECT_POKEMON
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.state import MARKER_COLOR
from tests import helpers as H
from tests import test_marker_check_field_reset_v0_91 as S91
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr16_v0_263 as T16
from tests.helpers import apply_kernel
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR17, TR16 = ("CS-KYUURA-PLAY-TR17", 1), ("CS-KYUURA-PLAY-TR16", 1)
CONV_ID = "PC-HYPER-TEXTURE-UNMARKED"
HX1 = "UNRESOLVED_HYPER_TEXTURE_UNMARKED_TARGET"
COPIED = "UNRESOLVED_COPIED_ATTACK"
STRICT_SETS = (C.DEFAULT_SET, TR16)
EXISTING_SET_DIGESTS = {**T16.EXISTING_SET_DIGESTS, TR16: "sha256:7786e7bcb21c17a703c077d006a896f6c2f5bbf0c82ae6125b2efe775486c751"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
W = S91.W
HYPER_TEXTURE = 1  # ポリゴン（PRN-023）のワザの位置
METRONOME = 1  # ピッピの「ゆびをふる」


# ---------------------------------------------------------------- 盤面


def unmarked(key):
    """相手のどのポケモンにも色マーカーがのっていない（既定の集合では宣言の前に HX1）。"""
    return under(S91.board(S91.mon(S91.POLYGON, (W, W)), opponent=S91.mon(H.CHANSEY), opponent_bench=(H.RATTATA,)), key)


def mixed(key):
    """相手の対戦ポケモンにだけ色マーカーがのっている（既定の集合では、控えを選ぶと HX1）。"""
    return under(S91.board(S91.mon(S91.POLYGON, (W, W)), opponent=S91.mon(H.CHANSEY, markers=[(MARKER_COLOR, EnergyType.FIRE)]), opponent_bench=(H.RATTATA,)), key)


def copied(key):
    """ピッピが「ゆびをふる」で相手のポリゴンの「ハイパーテクスチャー」を使う（相手のどのポケモンにも色マーカーがのっていない。既定の集合では選ぶと HC9）。"""
    return under(S91.board(S91.mon(H.CLEFAIRY, (W, W, W)), opponent=S91.mon(S91.POLYGON, (W, W)), opponent_bench=(H.RATTATA,)), key)


def declare(state, index=HYPER_TEXTURE, mode=None):
    return apply_kernel(state, UseAttack(0, index)) if mode is None else apply_kernel(state, UseAttack(0, index), preflight=mode)


def answer(state, *choices):
    return apply_kernel(state, ResolveDecision(state.decision.player, state.decision.id, tuple(choices)))


def spot(state, where):
    return state.players[1].active if where == "active" else state.players[1].bench[0]


def record_of(done):
    (record,) = [e for e in done.log if e["kind"] == "convention_applied"]
    return record


class RegistrationTest(unittest.TestCase):
    def test_tr17_set_members_and_digests(self):
        spec = C.SETS[TR17]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr16 = C.SETS[TR16]
        self.assertEqual(len(tr16.members), 35)
        self.assertEqual(spec.members, tr16.members + ((CONV_ID, 1),))  # TR16@1 の 35 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR17])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (HX1,))
        self.assertEqual(convention.content["record"], ["player", "source", "target_owner", "pokemon_id"])
        self.assertIn("2026-12-17", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if HX1 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr17(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(unmarked(key), HX1), key)
        found = C.continuation_for(unmarked(TR17), HX1)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), HX1, HX1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                state = unmarked(key)
                before = snap(state)
                for mode in PREFLIGHT_MODES:
                    with self.assertRaises(UnsupportedError) as raised:
                        declare(state, mode=mode)
                    self.assertEqual(raised.exception.code, HX1)  # どれものっていなければ宣言の前に止まる
                self.assertEqual(snap(state), before)
                asking = declare(mixed(key))
                bench = spot(asking, "bench").pokemon_id
                self.assertEqual(asking.decision.context_value("unresolved_choices"), (bench,))
                before = snap(asking)
                with self.assertRaises(UnsupportedError) as raised:
                    answer(asking, bench)
                self.assertEqual(raised.exception.code, HX1)
                self.assertEqual(snap(asking), before)
                picking = declare(copied(key), METRONOME)
                self.assertEqual(picking.decision.context_value("unresolved_code"), COPIED)
                with self.assertRaises(UnsupportedError) as raised:
                    answer(picking, picking.decision.options[-1])
                self.assertEqual(raised.exception.code, COPIED)


class NothingHappensTest(unittest.TestCase):
    def check(self, asking, where, source):
        """``asking``（ポケモンを選ぶ決定）で、のっていないポケモンを選ぶ: 何もせずワザが終わり、番が進む。"""
        self.assertEqual(asking.decision.kind, SELECT_POKEMON)
        self.assertIsNone(asking.decision.context_value("unresolved_choices"))
        target = spot(asking, where)
        self.assertIn(target.pokemon_id, asking.decision.options)
        done = answer(asking, target.pokemon_id)
        kinds = new_kinds(asking, done)
        self.assertEqual(kinds[:2], ["convention_applied", "turn_end"])
        for kind in ("marker_removed", "marker_added", "attack_color_chosen", "attack_color_none", "damage"):
            self.assertNotIn(kind, kinds)
        self.assertIsNone(done.decision)
        self.assertEqual(done.current_player, 1)
        self.assertEqual([p.markers for p in done.players[1].in_play()], [p.markers for p in asking.players[1].in_play()])
        record = record_of(done)
        self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, HX1, HX1))
        self.assertEqual((record["player"], record["source"], record["target_owner"], record["pokemon_id"]), (0, source, 1, target.pokemon_id))
        audited(self, done)
        return done

    def test_unmarked_active_and_bench(self):
        for where in ("active", "bench"):
            with self.subTest(where=where):
                state = unmarked(TR17)
                asking = declare(state)
                self.assertEqual(new_kinds(state, asking), ["attack"])
                audited(self, asking)
                self.check(asking, where, f"{S91.POLYGON}#{HYPER_TEXTURE}")

    def test_unmarked_bench_next_to_a_marked_active(self):
        done = self.check(declare(mixed(TR17)), "bench", f"{S91.POLYGON}#{HYPER_TEXTURE}")
        self.assertEqual(S91.marks(done.players[1].active), [(MARKER_COLOR, EnergyType.FIRE)])  # のっているポケモンの色マーカーはそのまま

    def test_used_as_the_opponents_attack(self):
        picking = declare(copied(TR17), METRONOME)
        self.assertIsNone(picking.decision.context_value("unresolved_choices"))
        asking = answer(picking, picking.decision.options[-1])
        self.check(asking, "bench", f"{S91.POLYGON}#{HYPER_TEXTURE}")

    def test_every_preflight_mode_gives_the_same_result(self):
        results = set()
        for mode in PREFLIGHT_MODES:
            asking = declare(unmarked(TR17), mode=mode)
            results.add(snap(apply_kernel(asking, ResolveDecision(0, asking.decision.id, (spot(asking, "active").pokemon_id,)), preflight=mode)))
        self.assertEqual(len(results), 1)

    def test_marked_target_is_the_same_as_the_default_set(self):
        """色マーカーののっているポケモンを選ぶ処理は変えない（取りのぞく → 色を選ぶ → のせる。規約の記録はない。既定の集合と同じログ）。"""
        logs = []
        for key in (TR17, C.DEFAULT_SET):
            asking = declare(mixed(key))
            coloring = answer(asking, spot(asking, "active").pokemon_id)
            done = answer(coloring, E.COLORS.index(EnergyType.METAL))
            self.assertEqual(S91.marks(done.players[1].active), [(MARKER_COLOR, EnergyType.METAL)])
            logs.append([dict(e) for e in done.log])
        self.assertEqual(logs[0], logs[1])
        self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr17(self):
        game = A.HostedGame(unmarked(TR17).clone())
        self.assertEqual(game.submit(UseAttack(0, HYPER_TEXTURE), submitter=0).outcome, D.ACCEPTED)
        decision = game.state.decision
        self.assertEqual(game.submit(ResolveDecision(0, decision.id, (decision.options[0],)), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(record_of(game.state)["pokemon_id"], decision.options[0])
        game = A.HostedGame(unmarked(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, HYPER_TEXTURE), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        asking = declare(unmarked(TR17))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(asking)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR17))
        target = spot(asking, "active").pokemon_id
        self.assertEqual(snap(answer(report.state, target)), snap(answer(asking, target)))


class AuditTest(unittest.TestCase):
    def done(self):
        asking = declare(unmarked(TR17))
        return answer(asking, spot(asking, "active").pokemon_id)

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
        source, pid, turn = record_of(done)["source"], record_of(done)["pokemon_id"], record_of(done)["turn"]
        placed = {"kind": "marker_added", "turn": turn, "player": 1, "pokemon_id": pid, "marker": MARKER_COLOR, "effect": source}
        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("bad_pokemon", lambda log, i: log[i].update(pokemon_id="3")), ("bad_player", lambda log, i: log[i].update(player=2)),
                              ("other_user", lambda log, i: log[i].update(player=1)), ("missing_owner", lambda log, i: log[i].pop("target_owner")),
                              ("bad_owner", lambda log, i: log[i].update(target_owner=2)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source="PRN-023")),
                              ("twice", lambda log, i: log.insert(i, dict(log[i]))),
                              ("no_declaration", lambda log, i: log.pop(i - 1)),
                              ("marker_placed_after", lambda log, i: log.insert(i + 1, dict(placed))),
                              ("marker_removed_after", lambda log, i: log.insert(i + 1, dict(placed, kind="marker_removed"))),
                              ("color_chosen_after", lambda log, i: log.insert(i + 1, {"kind": "attack_color_chosen", "turn": turn, "player": 0, "effect": source}))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR16)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        records = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(records[0], records[1])
        self.assertEqual(records[0], records[2])
        self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "source", "target_owner", "pokemon_id"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr17-v0.264.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr17-v0.264.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR17[0], 1, C.PINNED_SET_DIGESTS[TR17], len(C.SETS[TR17].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["scene"] for s in data["scenes"]}, {"unmarked_active", "unmarked_bench", "unmarked_bench_next_to_marked_active", "used_as_opponents_attack"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR17@1", HX1, data["convention"]["digest"], data["set"]["digest"], "2026-12-17", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.254.md"):
            self.assertIn("play-convention-tr17-v0.264.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
