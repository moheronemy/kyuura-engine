"""v0.287（docs/play-convention-tr38-v0.287.md）: 「いしなだれ」で、目安のダメージを受けた相手の対戦ポケモンを選べるか（SLD1）のプレイ用の続行規約
PC-CHOSEN-ACTIVE-EXTRA-DAMAGE@1（開発用の集合 CS-KYUURA-PLAY-TR38@1）。

利用者の決定（2026-12-21。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F4 の案 A: 相手の対戦ポケモンも選べる。別の 10 ダメージとして受ける）。明示的に選んだ TR38 の
集合だけで有効。プレイ用の取り決めで、公式の裁定ではない（SLD1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR37）は今のまま止まる（控えがいなければ宣言の前・控えがいれば対戦ポケモンを選ぶと）
- TR38: 監査の対局で出た場面（相手に控えがいない）と、控えがいて対戦ポケモンを選ぶ場面。目安の 10 のあと、別の 10（弱点・抵抗力に関係なく）
- 境界: 控えを選べば、1 つ前の集合と同じログ（記録なし）
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・状態の確かめ・保存と復元・対戦の入口・合法手の入力
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import ResolveDecision, UseAttack, check_invariants
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import legal_actions as L
from kyuura_engine import snapshot as S
from kyuura_engine.decisions import SELECT_POKEMON
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr34_v0_283 as T34
from tests import test_play_convention_tr37_v0_286 as T37
from tests.helpers import apply_kernel, build_test_state
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR38, TR37 = ("CS-KYUURA-PLAY-TR38", 1), ("CS-KYUURA-PLAY-TR37", 1)
CONV_ID = "PC-CHOSEN-ACTIVE-EXTRA-DAMAGE"
SLD1 = "UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE"
STRICT_SETS = (C.DEFAULT_SET, TR37)
EXISTING_SET_DIGESTS = {**T37.EXISTING_SET_DIGESTS, TR37: "sha256:68a77b4382abde998765fe704f7011c3f6165ce622a40760dd988a2529da335f"}
under, snap, audited = T11.under, T11.snap, T11.audited
FIELDS = ["player", "source", "pokemon_id"]
GEODUDE = "NIP1X-004"  # イシツブテ（いしなだれ（闘）10。相手のポケモンを1匹選び、そのポケモンにも、「弱点・抵抗力」に関係なく、10ダメージ）


def board(key, bench=(), active=H.MACHOP):
    """5 番。プレイヤー 0 のイシツブテ（闘エネルギー 2 枚）が「いしなだれ」を使う。プレイヤー 1 のバトル場は ``active``、ベンチは ``bench``。"""
    state = build_test_state([
        {"active": {"card": GEODUDE, "energy": [H.FIGHTING] * 2}, "bench": [H.MACHOP], "deck": [H.FIRE] * 5, "prizes": 3},
        {"active": active, "bench": list(bench), "deck": [H.FIRE] * 5, "prizes": 3},
    ], current_player=0, turn_number=5)
    return under(state, key)


def pick(state, target=None, mode=None):
    """ワザを使い、選ぶ決定に ``target``（なければ相手の対戦ポケモン）で答える。"""
    kw = {} if mode is None else {"preflight": mode}
    pending = apply_kernel(state, UseAttack(0, 0), **kw)
    d = pending.decision
    choice = pending.players[1].active.pokemon_id if target is None else target
    return apply_kernel(pending, ResolveDecision(d.player, d.id, (choice,)), **kw)


def damages(state, done):
    return [(e.get("pokemon_id"), e["amount"]) for e in done.log[len(state.log):] if e["kind"] == "damage"]


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


class RegistrationTest(unittest.TestCase):
    def test_tr38_set_members_and_digests(self):
        spec = C.SETS[TR38]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        self.assertEqual(len(C.SETS[TR37].members), 56)
        self.assertEqual(spec.members, C.SETS[TR37].members + ((CONV_ID, 1),))
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR38])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (SLD1,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-21", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if SLD1 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr38(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(board(key), SLD1), key)
        found = C.continuation_for(board(TR38), SLD1)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), SLD1, SLD1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_no_bench_stops_before_the_declaration(self):
        for key in STRICT_SETS:
            for mode in (None,) + tuple(PREFLIGHT_MODES):
                with self.subTest(key=key, mode=mode):
                    T34.stops(self, board(key), UseAttack(0, 0), SLD1, mode)

    def test_with_bench_choosing_the_active_stops(self):
        for key in STRICT_SETS:
            pending = apply_kernel(board(key, [H.MACHOP]), UseAttack(0, 0))
            d = pending.decision
            self.assertEqual(d.kind, SELECT_POKEMON)
            T34.stops(self, pending, ResolveDecision(d.player, d.id, (pending.players[1].active.pokemon_id,)), SLD1)


class AppliesTest(unittest.TestCase):
    def test_no_bench_the_active_takes_another_ten(self):
        """監査の対局の場面（相手に控えがいない）: 選べるのは相手の対戦ポケモンだけ。目安の 10 のあと、別の 10（合わせて 20）。どの先読みの方法でも同じ。"""
        results = []
        for mode in PREFLIGHT_MODES:
            state = board(TR38)
            pending = apply_kernel(state, UseAttack(0, 0), preflight=mode)
            self.assertEqual((pending.decision.kind, tuple(pending.decision.options)), (SELECT_POKEMON, (state.players[1].active.pokemon_id,)))
            done = pick(state, mode=mode)
            self.assertEqual(damages(state, done), [(None, 10), (None, 10)])
            self.assertEqual(done.players[1].active.damage, 20)
            [record] = records(done)
            self.assertEqual({k: record[k] for k in FIELDS}, {"player": 0, "source": f"{GEODUDE}#0", "pokemon_id": state.players[1].active.pokemon_id})
            audited(self, done)
            results.append(snap(done))
        self.assertEqual(len(set(results)), 1)

    def test_with_bench_the_active_can_be_chosen(self):
        state = board(TR38, [H.MACHOP])
        done = pick(state)
        self.assertEqual(damages(state, done), [(None, 10), (None, 10)])
        self.assertEqual(len(records(done)), 1)
        audited(self, done)

    def test_the_extra_damage_ignores_weakness(self):
        """弱点 闘のプリン: 目安の 10 は弱点で 20、別の 10 は「弱点・抵抗力」に関係なく 10（合わせて 30）。"""
        state = board(TR38, active=H.JIGGLYPUFF)
        done = pick(state)
        self.assertEqual(damages(state, done), [(None, 20), (None, 10)])
        self.assertEqual(done.players[1].active.damage, 30)
        audited(self, done)


class BoundaryTest(unittest.TestCase):
    def test_choosing_the_bench_is_the_same_as_the_previous_set(self):
        logs = []
        for key in (TR38, TR37, C.DEFAULT_SET):
            state = board(key, [H.MACHOP])
            done = pick(state, state.players[1].bench[0].pokemon_id)
            logs.append([dict(e) for e in done.log])
        self.assertEqual(logs[0], logs[1])
        self.assertEqual(logs[0], logs[2])
        self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])


class IntegrityTest(unittest.TestCase):
    def test_waiting_decision_is_valid_and_stops_without_the_convention(self):
        mid = apply_kernel(board(TR38, [H.MACHOP]), UseAttack(0, 0))
        self.assertEqual(check_invariants(mid), [])
        # 集合だけを替えた状態で相手の対戦ポケモンを選ぶと、選ぶ確かめと同じ SLD1 で止まる（状態は変わらない）
        strict = mid.clone()
        strict.conventions = C.registered_identity(TR37)
        d = strict.decision
        T34.stops(self, strict, ResolveDecision(d.player, d.id, (strict.players[1].active.pokemon_id,)), SLD1)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr38(self):
        game = A.HostedGame(board(TR38).clone())
        self.assertEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        game = A.HostedGame(board(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_waiting_decision(self):
        mid = apply_kernel(board(TR38), UseAttack(0, 0))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(mid)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR38))
        self.assertEqual(snap(report.state), snap(mid))
        d = mid.decision
        self.assertEqual(snap(apply_kernel(report.state, ResolveDecision(d.player, d.id, d.options[:1]))), snap(apply_kernel(mid, ResolveDecision(d.player, d.id, d.options[:1]))))

    def test_legal_actions_offer_the_active(self):
        mid = apply_kernel(board(TR38, [H.MACHOP]), UseAttack(0, 0))
        session = L.ActionHost.from_state(mid).session(0)
        listed = session.candidates()
        [candidate] = listed["candidates"]
        inputs = session.inputs(listed["game"], listed["revision"], candidate["id"])
        [stage] = inputs["stages"]
        self.assertEqual(stage["decision_kind"], SELECT_POKEMON)
        self.assertEqual(len(stage["options"]), 2)


class AuditTest(unittest.TestCase):
    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        done = pick(board(TR38))
        self.assertEqual(s2a_problems(done), [])
        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_id", lambda log, i: log[i].pop("pokemon_id")),
                              ("bad_id", lambda log, i: log[i].update(pokemon_id="3")), ("bad_player", lambda log, i: log[i].update(player=2)),
                              ("other_player", lambda log, i: log[i].update(player=1)), ("other_source", lambda log, i: log[i].update(source=f"{GEODUDE}#1")),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_SHIFT_COLOR_DURATION", code="UNRESOLVED_SHIFT_COLOR_DURATION")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)),
                              ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                              ("no_damage_after", lambda log, i: [log.pop(j) for j in reversed(range(i + 1, len(log))) if log[j]["kind"] == "damage"]),
                              ("twice", lambda log, i: log.insert(i, dict(log[i])))):
            with self.subTest(label=label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = pick(board(TR38))
        done.conventions = C.registered_identity(TR37)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = pick(board(TR38))
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr38-v0.287.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr38-v0.287.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR38[0], 1, C.PINNED_SET_DIGESTS[TR38], len(C.SETS[TR38].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR38@1", SLD1, data["convention"]["digest"], data["set"]["digest"], "2026-12-21", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr38-v0.287.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
