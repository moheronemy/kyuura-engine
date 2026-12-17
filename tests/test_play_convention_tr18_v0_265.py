"""v0.265（docs/play-convention-tr18-v0.265.md）: ルージュラの「ヨガのポーズ」の「相手のポケモンにのっているダメージカウンター」（CD4）のプレイ用の続行規約
PC-OPPONENT-POKEMON-COUNTERS-ACTIVE@1（開発用の集合 CS-KYUURA-PLAY-TR18@1）。

利用者の決定（2026-12-17。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D10 の案 A: 相手の対戦ポケモンのダメージカウンターだけを数える）。明示的に選んだ TR18 の
集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（CD4 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR17）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR18: 相手の控えポケモンにダメージカウンターがのっていても止めず、相手の対戦ポケモンのぶんだけで数える（こんらん・相手のワザとして使うとき・ダメージを受けない相手）。
  控えにのっていないとき・「相手にのっている」と書くワザは、既定の集合と同じログ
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
from kyuura_engine import snapshot as S
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_bench_search_counter_drain_v0_32 as B
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr17_v0_264 as T17
from tests.helpers import apply_kernel
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR18, TR17 = ("CS-KYUURA-PLAY-TR18", 1), ("CS-KYUURA-PLAY-TR17", 1)
CONV_ID = "PC-OPPONENT-POKEMON-COUNTERS-ACTIVE"
CD4 = "UNRESOLVED_OPPONENT_POKEMON_COUNTERS"
STRICT_SETS = (C.DEFAULT_SET, TR17)
EXISTING_SET_DIGESTS = {**T17.EXISTING_SET_DIGESTS, TR17: "sha256:66da414f41e70122c0ba89ac7b59417109d1e435b5b117dbfbce3b0cfe76afc2"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
P, F = B.PSYCHIC, B.FIGHTING
MEDITATE = 1  # ルージュラ（PMCG1-048）の「ヨガのポーズ」（20+）
METRONOME = 1  # ピッピの「ゆびをふる」
MR_MIME = "PMCG2-027"  # バリヤード（ポケモンジャングル）の「ヨガのポーズ」（位置 0。10+。「相手にのっている」）
SOURCE = f"{B.JYNX}#{MEDITATE}"


# ---------------------------------------------------------------- 盤面


def board(key, active_damage=30, bench_damage=10, defender=H.CHANSEY, attacker=None, **extra):
    """ルージュラが「ヨガのポーズ」を使える。相手の対戦ポケモンと控えポケモンにダメージカウンターがのっている（既定の集合では宣言の前に CD4）。"""
    attacker = B.mon(B.JYNX, (P, P, P), **extra) if attacker is None else attacker
    return under(B.board(attacker, B.mon(defender, (F,), damage=active_damage), opponent_bench=(B.RATTATA, B.mon(B.RATTATA, damage=bench_damage))), key)


def copied(key):
    """ピッピが「ゆびをふる」で相手のルージュラの「ヨガのポーズ」を使う（相手の対戦ポケモンはルージュラ）。"""
    return under(B.board(B.mon(H.CLEFAIRY, (B.WATER,) * 3), B.mon(B.JYNX, (P,), damage=30), opponent_bench=(B.mon(B.RATTATA, damage=10),)), key)


def declare(state, index=MEDITATE, mode=None):
    return apply_kernel(state, UseAttack(0, index)) if mode is None else apply_kernel(state, UseAttack(0, index), preflight=mode)


def records(state):
    return [e for e in state.log if e["kind"] == "convention_applied"]


def damages(before, after):
    return [e for e in after.log[len(before.log):] if e["kind"] == "damage"]


class RegistrationTest(unittest.TestCase):
    def test_tr18_set_members_and_digests(self):
        spec = C.SETS[TR18]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr17 = C.SETS[TR17]
        self.assertEqual(len(tr17.members), 36)
        self.assertEqual(spec.members, tr17.members + ((CONV_ID, 1),))  # TR17@1 の 36 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR18])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (CD4,))
        self.assertEqual(convention.content["record"], ["player", "source", "pokemon_id", "amount"])
        self.assertIn("2026-12-17", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if CD4 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr18(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(board(key), CD4), key)
        found = C.continuation_for(board(TR18), CD4)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), CD4, CD4))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop(self):
        for key in STRICT_SETS:
            for confused in (False, True):
                with self.subTest(key=key, confused=confused):
                    state = board(key, **({"confusion": True} if confused else {}))
                    before = snap(state)
                    for mode in PREFLIGHT_MODES:
                        with self.assertRaises(UnsupportedError) as raised:
                            declare(state, mode=mode)
                        self.assertEqual(raised.exception.code, CD4)  # こんらんのコインの前に止まる
                    self.assertEqual(snap(state), before)
            with self.subTest(key=key, copied=True):
                state = copied(key)
                before = snap(state)
                with self.assertRaises(UnsupportedError) as raised:
                    declare(state, METRONOME)
                self.assertEqual(raised.exception.code, CD4)
                self.assertEqual(snap(state), before)


class ActiveOnlyTest(unittest.TestCase):
    def check(self, state, done, active_counters, base, source=SOURCE):
        (record,) = records(done)
        self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, CD4, CD4))
        self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["amount"]),
                         (0, source, state.players[1].active.pokemon_id, active_counters))
        (dealt,) = damages(state, done)
        self.assertEqual(dealt["steps"][0][1], base)
        audited(self, done)
        return dealt

    def test_counts_only_the_defending_pokemon(self):
        """基本となるダメージは 20 + 相手の対戦ポケモンのダメージカウンター × 10。相手の控えポケモンのダメージカウンターの数によらない。"""
        for active_damage, bench_damage in ((0, 10), (30, 10), (30, 20)):  # コラッタの HP は 30
            with self.subTest(active_damage=active_damage, bench_damage=bench_damage):
                state = board(TR18, active_damage, bench_damage)
                done = declare(state)
                self.assertEqual(new_kinds(state, done)[:3], ["attack", "convention_applied", "damage"])
                dealt = self.check(state, done, active_damage // 10, 20 + active_damage)
                self.assertEqual(dealt["amount"], max(0, 20 + active_damage - 30))  # ラッキーの抵抗力は超（−30）
                self.assertEqual([p.damage for p in done.players[1].bench], [0, bench_damage])  # 控えポケモンは変わらない

    def test_weakness_is_applied_after_the_count(self):
        state = board(TR18, 10, 40, defender=B.HITMONCHAN)  # エビワラーの弱点は超
        dealt = self.check(state, declare(state), 1, 30)
        self.assertEqual((dealt["amount"], dealt["weakness"]), (60, True))

    def test_same_formula_as_without_bench_counters(self):
        """控えポケモンにのっていないとき（問いに当たらない）と、同じ基本となるダメージ。そのときは規約の記録はなく、既定の集合と同じログ。"""
        logs = []
        for key in (TR18, C.DEFAULT_SET):
            state = board(key, 30, 0)
            done = declare(state)
            self.assertEqual(records(done), [])
            self.assertEqual(damages(state, done)[0]["steps"][0][1], 50)
            logs.append([dict(e) for e in done.log])
        self.assertEqual(logs[0], logs[1])
        state = board(TR18, 30, 20)
        self.assertEqual(damages(state, declare(state))[0]["steps"][0][1], 50)

    def test_attack_worded_as_the_defending_pokemon_is_unchanged(self):
        """「相手にのっている」と書く「ヨガのポーズ」（バリヤード。CD4 に当たらない）は、控えにのっていても規約の記録がなく、既定の集合と同じログ。"""
        logs = []
        for key in (TR18, C.DEFAULT_SET):
            state = board(key, 30, 10, attacker=B.mon(MR_MIME, (P, P)))
            done = declare(state, 0)
            self.assertEqual(records(done), [])
            self.assertEqual(damages(state, done)[0]["steps"][0][1], 40)
            logs.append([dict(e) for e in done.log])
        self.assertEqual(logs[0], logs[1])

    def test_confused_attacker(self):
        """こんらんのコインの前に止めない。「おもて」ならワザを使って数える。「うら」ならワザは使えず、規約の記録はない。"""
        state = B.with_coin_results(board(TR18, confusion=True), B.H)
        done = declare(state)
        self.assertEqual(new_kinds(state, done)[:5], ["attack", "coin_flip", "confusion_check", "convention_applied", "damage"])
        self.check(state, done, 3, 50)
        state = B.with_coin_results(board(TR18, confusion=True), B.T)
        done = declare(state)
        self.assertEqual(records(done), [])
        self.assertEqual(damages(state, done), [])
        self.assertIn("confusion_damage", new_kinds(state, done))
        audited(self, done)

    def test_used_as_the_opponents_attack(self):
        state = copied(TR18)
        picking = declare(state, METRONOME)
        done = apply_kernel(picking, ResolveDecision(0, picking.decision.id, (picking.decision.options[-1],)))
        self.assertEqual(new_kinds(picking, done)[:3], ["copy_attack", "convention_applied", "damage"])
        self.check(picking, done, 3, 50)

    def test_prevented_damage_still_records_the_count(self):
        """相手が「ダメージを受けない」状態でも、数えるところまでは同じ（記録を書く）。ダメージは今までどおり無効になる。"""
        state = under(B.board(B.mon(B.JYNX, (P, P, P)), B.mon(H.CHANSEY, (F,), damage=30, prevent_damage=B.TURN - 1),
                              opponent_bench=(B.mon(B.RATTATA, damage=10),)), TR18)
        done = declare(state)
        self.assertEqual(new_kinds(state, done)[:3], ["attack", "convention_applied", "damage_prevented"])
        self.assertEqual(records(done)[0]["amount"], 3)
        self.assertEqual(done.players[1].active.damage, 30)
        audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        self.assertEqual(len({snap(declare(board(TR18), mode=mode)) for mode in PREFLIGHT_MODES}), 1)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr18(self):
        game = A.HostedGame(board(TR18).clone())
        self.assertEqual(game.submit(UseAttack(0, MEDITATE), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(records(game.state)[0]["amount"], 3)
        game = A.HostedGame(board(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, MEDITATE), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        state = board(TR18)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR18))
        self.assertEqual(snap(declare(report.state)), snap(declare(state)))


class AuditTest(unittest.TestCase):
    def done(self):
        return declare(board(TR18))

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
        for label, change in (("extra_field", lambda log, i: log[i].update(target_owner=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("bad_pokemon", lambda log, i: log[i].update(pokemon_id="2")), ("bad_player", lambda log, i: log[i].update(player=2)),
                              ("other_user", lambda log, i: log[i].update(player=1)), ("missing_amount", lambda log, i: log[i].pop("amount")),
                              ("negative_amount", lambda log, i: log[i].update(amount=-1)), ("bad_amount", lambda log, i: log[i].update(amount="3")),
                              ("more_than_dealt", lambda log, i: log[i].update(amount=6)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source=B.JYNX)),
                              ("twice", lambda log, i: log.insert(i, dict(log[i]))),
                              ("no_declaration", lambda log, i: log.pop(i - 1)),
                              ("after_the_damage", lambda log, i: log.insert(i + 2, log.pop(i)))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR17)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "source", "pokemon_id", "amount"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr18-v0.265.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr18-v0.265.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR18[0], 1, C.PINNED_SET_DIGESTS[TR18], len(C.SETS[TR18].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["scene"] for s in data["scenes"]}, {"bench_counters", "confused_attacker", "used_as_opponents_attack", "prevented_damage"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR18@1", CD4, data["convention"]["digest"], data["set"]["digest"], "2026-12-17", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.254.md"):
            self.assertIn("play-convention-tr18-v0.265.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
