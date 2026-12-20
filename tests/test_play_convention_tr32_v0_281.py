"""v0.281（docs/play-convention-tr32-v0.281.md）: ［わるいはどう］がはたらきうるワザのダメージの要素を無効にしたとき（DP1 の 1 つの経路）の
プレイ用の続行規約 PC-DARK-PULSE-VOIDED-COIN-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR32@1）。

利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F1: 相手がダメージを受けない場面でも、コインは投げ、結果は使わない）。
明示的に選んだ TR32 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（DP1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・経路つきの照会）
- 厳密側（既定の集合と TR31）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR32: 止めずに、ワザを使ったプレイヤーがコインを説明どおり投げ（1 枚目が「おもて」なら 2 枚目）、結果を使わない（監査の対局で出た 2 つの場面: ［ニュートラルシールド］・
  「かくれる」の効果）
- 境界: ダメージを受ける場面は、1 つ前の集合と同じログ（記録なし）
- この規約で続けない場面（同じワザの 2 つめのダメージ・受けるときのコインで受けないことになりうる・同じ力が 2 匹以上で 1 つだけはたらく規約がない）は TR32 でも止まる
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
from kyuura_engine.resolution.kernel import DARK_PULSE_VOIDED_PATH
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr31_v0_278 as T31
from tests.helpers import apply_kernel, with_coin_results
from tests.log_audit import s2a_problems
from tests.test_virtual_attacks_transformation_v0_49 import board as field
from tests.test_virtual_attacks_transformation_v0_49 import mon

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR32, TR31, TR24 = ("CS-KYUURA-PLAY-TR32", 1), ("CS-KYUURA-PLAY-TR31", 1), ("CS-KYUURA-PLAY-TR24", 1)
CONV_ID, COPIES_ID = "PC-DARK-PULSE-VOIDED-COIN-FLIPPED", "PC-SELF-EXCLUDING-POWER-ONE-WORKS"
DP1 = "UNRESOLVED_DARK_PULSE_TIMING"
STRICT_SETS = (C.DEFAULT_SET, TR31)
EXISTING_SET_DIGESTS = {**T31.EXISTING_SET_DIGESTS, TR31: "sha256:c88da64faf2000a509c88d8f8b753db76a7f42a7c9442cfd00633ef4f52bbe43"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
FIELDS = ["player", "source", "pokemon_id", "target_owner", "target"]
DARK_RAPIDASH, PONYTA = "PMCG4-014", "PMCG4-013"  # わるいギャロップ（うしろげり（無無）20・ひばしら（炎炎）30 と、のぞむなら相手の控えに 10）
GR_MEWTWO = "PRN-041"  # GR団のミュウツー（［わるいはどう］）
MEW = "PR1-005"  # ミュウ（［ニュートラルシールド］: 相手の進化ポケモンからの「ワザ」を受けない）
ODDISH = "neo1-001"  # ナゾノクサ（「かくれる」: コインが「おもて」なら、次の相手の番、ワザによるダメージや効果を受けない）
HAUNTER = "PMCG3-030"  # ゴースト（［とうめい］: ワザによるダメージや効果を受ける時、コインを投げる）
KICK, PILLAR = f"{DARK_RAPIDASH}#0", f"{DARK_RAPIDASH}#1"
PULSE = f"{GR_MEWTWO}@power0"
SIDES = ((H.H, H.H), (H.H, H.T), (H.T,))
AMOUNTS = {(H.H, H.H): 20, (H.H, H.T): 10, (H.T,): 0}


# ---------------------------------------------------------------- 盤面


def rapidash():
    return mon(DARK_RAPIDASH, (H.FIRE,) * 3, evolved_from=PONYTA)


def mew_board(key, *coins, holders=1, defender=MEW, opponent_bench=(H.RATTATA,)):
    """プレイヤー 0 のわるいギャロップ（進化ポケモン）が、プレイヤー 1 のミュウ（［ニュートラルシールド］）にワザを使う。プレイヤー 0 のベンチに［わるいはどう］の持ち主。"""
    state = field(rapidash(), mon(defender, (H.PSYCHIC,)), bench=tuple(mon(GR_MEWTWO) for _ in range(holders)), opponent_bench=opponent_bench)
    return under(with_coin_results(state, *coins) if coins else state, key)


def hide_board(key, *coins):
    """プレイヤー 0 のナゾノクサが「かくれる」を使い（「おもて」）、次の番にプレイヤー 1 のわるいギャロップがワザを使う。プレイヤー 1 のベンチに［わるいはどう］の持ち主。"""
    state = field(mon(ODDISH, (H.GRASS,) * 3), rapidash(), opponent_bench=(mon(GR_MEWTWO),))
    state = apply_kernel(under(with_coin_results(state, H.H), key), UseAttack(0, 0))
    return with_coin_results(state, *coins) if coins else state


def records(done, convention=CONV_ID):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == convention]


def stops(test, state, command, code, mode=None):
    before = snap(state)
    with test.assertRaises(UnsupportedError) as raised:
        apply_kernel(state, command) if mode is None else apply_kernel(state, command, preflight=mode)
    test.assertEqual(raised.exception.code, code)
    test.assertEqual(snap(state), before)


class RegistrationTest(unittest.TestCase):
    def test_tr32_set_members_and_digests(self):
        spec = C.SETS[TR32]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr31 = C.SETS[TR31]
        self.assertEqual(len(tr31.members), 50)
        self.assertEqual(spec.members, tr31.members + ((CONV_ID, 1),))  # TR31@1 の 50 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR32])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (DP1,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertEqual(convention.content["paths"], [DARK_PULSE_VOIDED_PATH])
        self.assertIn("2026-12-20", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if DP1 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr32_and_only_for_the_path(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for_path(mew_board(key), DP1, DARK_PULSE_VOIDED_PATH), key)
        found = C.continuation_for_path(mew_board(TR32), DP1, DARK_PULSE_VOIDED_PATH)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), DP1, DP1))
        self.assertIsNone(C.continuation_for_path(mew_board(TR32), DP1, "second_damage"))  # DP1 のほかの経路は決めていない

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_in_every_mode(self):
        for key in STRICT_SETS:
            for name, state, player in (("mew", mew_board(key), 0), ("hide", hide_board(key), 1)):
                for attack in (0, 1):
                    with self.subTest(key=key, board=name, attack=attack):
                        stops(self, state, UseAttack(player, attack), DP1)
                        for mode in PREFLIGHT_MODES:
                            stops(self, state, UseAttack(player, attack), DP1, mode)


class AppliesTest(unittest.TestCase):
    def check(self, state, done, player, source, sides):
        """無効の記録 → 規約の記録 → コイン（1 枚目が「おもて」なら 2 枚）→ 結果の記録。ダメージは与えない（結果を使わない）。"""
        defender = state.players[1 - player].active
        holder = state.players[player].bench[0].pokemon_id
        found = records(done)
        self.assertEqual(len(found), 1)
        record = found[0]
        self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, DP1, DP1))
        self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["target_owner"], record["target"]),
                         (player, source, holder, 1 - player, defender.pokemon_id))
        kinds = new_kinds(state, done)
        at = kinds.index("convention_applied")
        self.assertEqual(kinds[at - 1:at + 2 + len(sides)], ["damage_prevented", "convention_applied"] + ["coin_flip"] * len(sides) + ["dark_pulse"])
        flips = [e for e in done.log[len(state.log):] if e["kind"] == "coin_flip"]
        self.assertEqual([(e["player"], e["source"], e["effect"], e["count"], e["result"], e["pokemon_id"]) for e in flips],
                         [(player, "power", PULSE, 1, side.value, holder) for side in sides])
        pulse = [e for e in done.log if e["kind"] == "dark_pulse"]
        self.assertEqual([(e["player"], e["pokemon_id"], e["target_pokemon_id"], e["effect"], tuple(e["coins"]), e["amount"]) for e in pulse],
                         [(player, holder, defender.pokemon_id, source, tuple(side.value for side in sides), AMOUNTS[sides])])
        self.assertFalse([e for e in done.log[len(state.log):] if e["kind"] == "damage"])
        self.assertEqual(done.players[1 - player].active.damage, defender.damage)
        audited(self, done)

    def test_neutral_shield(self):
        """監査の対局で出た型 1: ［ニュートラルシールド］のミュウ（対局ではわるいブースターの「いかり」。ここでは進化ポケモンのわるいギャロップの「うしろげり」）。"""
        for sides in SIDES:
            with self.subTest(sides=sides):
                state = mew_board(TR32, *sides)
                done = apply_kernel(state, UseAttack(0, 0))
                self.assertIsNone(done.decision)
                self.assertEqual(done.current_player, 1)  # ワザは終わり、番が相手へ
                self.check(state, done, 0, KICK, sides)

    def test_hide(self):
        """監査の対局の場面 2: 「かくれる」の効果を持つナゾノクサに、わるいギャロップが「うしろげり」を使う。"""
        for sides in SIDES:
            with self.subTest(sides=sides):
                state = hide_board(TR32, *sides)
                done = apply_kernel(state, UseAttack(1, 0))
                self.assertIsNone(done.decision)
                self.check(state, done, 1, KICK, sides)

    def test_every_preflight_mode_gives_the_same_result(self):
        for sides in SIDES:
            for attack in (0, 1):
                with self.subTest(sides=sides, attack=attack):
                    results = {snap(apply_kernel(mew_board(TR32, *sides), UseAttack(0, attack), preflight=mode)) for mode in PREFLIGHT_MODES}
                    self.assertEqual(len(results), 1)

    def test_result_is_kept_and_a_second_damage_still_stops(self):
        """「ひばしら」: 無効になった相手の対戦ポケモンへのダメージでコインを投げたあと、控えへのダメージ（同じワザの 2 つめのダメージ）は、今までどおり選ぶと止まる（DP1 の
        別の場面。決めていない）。与えない答えは残る。コインは投げ直さない。"""
        for sides in SIDES:
            with self.subTest(sides=sides):
                state = mew_board(TR32, *sides)
                asked = apply_kernel(state, UseAttack(0, 1))
                d = asked.decision
                self.assertEqual((d.kind, set(d.context_value("unresolved_choices")), d.context_value("unresolved_code")), ("discard_energy", set(d.options), DP1))
                stops(self, asked, ResolveDecision(0, d.id, (d.options[0],)), DP1)
                done = apply_kernel(asked, ResolveDecision(0, d.id, ()))
                self.assertEqual((len(records(done)), len([e for e in done.log if e["kind"] == "dark_pulse"])), (1, 1))
                self.assertEqual(len([e for e in done.log if e["kind"] == "coin_flip"]), len(sides))
                self.assertEqual([p.damage for p in (done.players[1].active, *done.players[1].bench)], [0, 0])
                audited(self, done)
        
    def test_two_holders_use_the_one_works_convention_too(self):
        """同じ力を持つポケモンが 2 匹: v0.272 の規約（1 つだけはたらく）の記録を、この規約の記録のあと・コインの前に書く。コインは 1 匹ぶん。"""
        for sides in SIDES:
            with self.subTest(sides=sides):
                state = mew_board(TR32, *sides, holders=2)
                done = apply_kernel(state, UseAttack(0, 0))
                kinds = new_kinds(state, done)
                at = kinds.index("convention_applied")
                self.assertEqual(kinds[at:at + 3 + len(sides)], ["convention_applied", "convention_applied"] + ["coin_flip"] * len(sides) + ["dark_pulse"])
                self.assertEqual((len(records(done)), len(records(done, COPIES_ID))), (1, 1))
                self.assertEqual(list(records(done, COPIES_ID)[0]["pokemon_ids"]), [p.pokemon_id for p in state.players[0].bench])
                audited(self, done)
        

class BoundaryTest(unittest.TestCase):
    def test_damage_that_is_received_has_the_same_log_as_the_previous_set(self):
        """境界: ダメージを受ける相手（たねポケモンのラプラス。止まらない場面）なら、1 つ前の集合（TR31）・既定の集合と同じログで、記録はない。"""
        for sides in SIDES:
            with self.subTest(sides=sides):
                logs = [[dict(e) for e in apply_kernel(mew_board(key, *sides, defender=H.LAPRAS), UseAttack(0, 0)).log] for key in (TR32, TR31, C.DEFAULT_SET)]
                self.assertEqual(logs[0], logs[1])
                self.assertEqual(logs[0], logs[2])
                self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])
                self.assertEqual([e["amount"] for e in logs[0] if e["kind"] == "dark_pulse"], [AMOUNTS[sides]])

    def test_without_the_power_nothing_changes(self):
        """［わるいはどう］の持ち主がいなければ、無効になるだけで、どの集合でも同じ（コインも記録もない）。"""
        logs = [[dict(e) for e in apply_kernel(mew_board(key, holders=0), UseAttack(0, 0)).log] for key in (TR32, C.DEFAULT_SET)]
        self.assertEqual(logs[0], logs[1])
        self.assertEqual([e["kind"] for e in logs[0] if e["kind"] in ("convention_applied", "coin_flip", "dark_pulse")], [])


class OtherStopsTest(unittest.TestCase):
    def test_possible_evasion_still_stops(self):
        """受けるときのコインで受けないことになりうる（［とうめい］のゴースト）は、この規約では続けない（TR32 でも DP1 で止める）。"""
        for key in (TR32, C.DEFAULT_SET):
            with self.subTest(key=key):
                stops(self, mew_board(key, defender=HAUNTER), UseAttack(0, 0), DP1)

    def test_two_holders_without_the_one_works_convention_still_stop(self):
        """同じ力が 2 匹以上で、1 つだけはたらく規約（v0.272）のない集合は、今までどおり DP1 で止まる（TR32 は TR31 の規約をすべて持つので、登録表を差し替えて確かめる）。"""
        state = mew_board(TR32, holders=2)
        self.assertIsNotNone(C.continuation_for(state, "UNRESOLVED_SELF_EXCLUDING_POWER_COPIES"))
        for key in (TR24, C.DEFAULT_SET):  # TR24: v0.272 の規約より前の集合
            with self.subTest(key=key):
                stops(self, mew_board(key, holders=2), UseAttack(0, 0), DP1)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr32(self):
        game = A.HostedGame(mew_board(TR32, H.H, H.H).clone())
        self.assertEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(records(game.state)[0]["source"], KICK)
        game = A.HostedGame(mew_board(C.DEFAULT_SET, H.H, H.H).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_record(self):
        done = apply_kernel(mew_board(TR32, H.H, H.T), UseAttack(0, 0))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(done)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR32))
        self.assertEqual(snap(report.state), snap(done))
        self.assertEqual(len(records(report.state)), 1)

    def test_restore_in_the_middle_keeps_the_coin_result(self):
        """「ひばしら」の決定の途中で保存・復元しても、コインの結果を運び、投げ直さない。"""
        asked = apply_kernel(mew_board(TR32, H.H, H.H), UseAttack(0, 1))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(asked)))
        self.assertEqual(report.status, "restored")
        d = report.state.decision
        done = apply_kernel(report.state, ResolveDecision(0, d.id, ()))
        self.assertEqual(len([e for e in done.log if e["kind"] in ("coin_flip", "dark_pulse")]), 3)


class AuditTest(unittest.TestCase):
    def done(self, sides=(H.H, H.H), holders=1):
        return apply_kernel(mew_board(TR32, *sides, holders=holders), UseAttack(0, 0))

    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for sides in SIDES:
            done = self.done(sides)
            self.assertEqual(s2a_problems(done), [])
            last = 1 + len(sides)  # 規約の記録から数えた、結果の記録の位置
            for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                                  ("missing_owner", lambda log, i: log[i].pop("target_owner")), ("bad_owner", lambda log, i: log[i].update(target_owner=2)),
                                  ("own_side", lambda log, i: log[i].update(target_owner=log[i]["player"])),
                                  ("missing_target", lambda log, i: log[i].pop("target")), ("other_target", lambda log, i: log[i].update(target=99)),
                                  ("same_target", lambda log, i: log[i].update(target=log[i]["pokemon_id"])),
                                  ("bad_player", lambda log, i: log[i].update(player=2)), ("other_player", lambda log, i: log[i].update(player=1, target_owner=0)),
                                  ("other_pokemon", lambda log, i: log[i].update(pokemon_id=99)),
                                  ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                                  ("wrong_version", lambda log, i: log[i].update(version=2)),
                                  ("power_key", lambda log, i: log[i].update(source=PULSE)), ("other_attack", lambda log, i: log[i].update(source=PILLAR)),
                                  ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                                  ("no_prevented", lambda log, i: log.pop(i - 1)),
                                  ("no_coin", lambda log, i: [log.pop(i + 1) for _ in sides]), ("no_pulse", lambda log, i: log.pop(i + last)),
                                  ("pulse_other_target", lambda log, i: log[i + last].update(target_pokemon_id=99)),
                                  ("pulse_other_holder", lambda log, i: log[i + last].update(pokemon_id=99)),
                                  ("pulse_twice", lambda log, i: log.insert(i + last, dict(log[i + last]))),
                                  ("twice", lambda log, i: log.insert(i, dict(log[i])))):
                with self.subTest(sides=sides, label=label):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_pulse_after_a_voided_damage_needs_the_record(self):
        """逆向き: ダメージを無効にした記録のすぐあとの［わるいはどう］のコインと結果は、規約の記録がなければ問題（1 匹・2 匹の両方）。"""
        for holders in (1, 2):
            with self.subTest(holders=holders):
                self.assertNotEqual(s2a_problems(self.tampered(self.done(holders=holders), lambda log, i: log.pop(i))), [])

    def test_used_result_is_found(self):
        """結果を使った（そのワザのダメージの 6 段階に追加がある）記録は問題。"""
        done = self.done()
        fake = {"kind": "damage", "turn": done.log[-1]["turn"], "steps": [["2", 20], ["6 ［わるいはどう］", 40]]}
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "dark_pulse")
        self.assertNotEqual(s2a_problems(self.tampered(done, lambda log, _: log.insert(i + 1, fake))), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR31)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr32-v0.281.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr32-v0.281.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR32[0], 1, C.PINNED_SET_DIGESTS[TR32], len(C.SETS[TR32].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["paths"], convention.content["paths"])
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({tuple(s["coins"]) for s in data["scenes"]}, {("heads", "heads"), ("heads", "tails"), ("tails",)})
        self.assertEqual({s["site"] for s in data["not_covered"]},
                         {"second_damage", "own_side", "nonpositive_before_step_3", "possible_evasion", "step_6_non_additive", "non_attack_frame", "copies_without_convention"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR32@1", DP1, data["convention"]["digest"], data["set"]["digest"], "2026-12-20", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr32-v0.281.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
