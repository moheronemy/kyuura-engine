"""v0.272（docs/play-convention-tr25-v0.272.md）: 「自分の場のほかの…がはたらいているとき、この力は、はたらかない」と書く同じ力が 2 匹以上ではたらきうるとき（DF1）の
プレイ用の続行規約 PC-SELF-EXCLUDING-POWER-ONE-WORKS@1（開発用の集合 CS-KYUURA-PLAY-TR25@1）。

利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E6 の案 A: 1 つだけはたらく）。明示的に選んだ TR25 の集合だけで有効。
プレイ用の取り決めで、史実の裁定の確定ではない（DF1 の停止コードは厳密側・既存の集合で active のまま）。当てるのは［わるいはどう］の箇所だけ。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR24）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR25: ［わるいはどう］が 2 匹・3 匹でも、コインと追加は 1 匹ぶん。1 匹のときと同じダメージ・同じ数のコイン
- 候補が 1 匹のときは既定の集合と同じログ。［わるいはどう］のほかの停止（DP1）・［DARK df］［NORMAL df］ の箇所（DF1）は TR25 でも止まる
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
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr24_v0_271 as T24
from tests import test_super_transform_dark_pulse_v0_124 as S124
from tests import test_unown_idfnj_powers_v0_97 as S97
from tests.helpers import apply_kernel, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR25, TR24 = ("CS-KYUURA-PLAY-TR25", 1), ("CS-KYUURA-PLAY-TR24", 1)
CONV_ID = "PC-SELF-EXCLUDING-POWER-ONE-WORKS"
DF1, DP1 = "UNRESOLVED_SELF_EXCLUDING_POWER_COPIES", "UNRESOLVED_DARK_PULSE_TIMING"
STRICT_SETS = (C.DEFAULT_SET, TR24)
EXISTING_SET_DIGESTS = {**T24.EXISTING_SET_DIGESTS, TR24: "sha256:3a8f91533558ab9958be2668bcc61f3def95b17727334805e39543bb44e3e82c"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
HD, TL = H.H, H.T
KICK, FLAME_PILLAR = 0, 1  # わるいギャロップ（PMCG4-014）のワザの位置（うしろげり 20・ひばしら）
SOURCE = f"{S124.DARK_RAPIDASH}#{KICK}"
FIELDS = ["player", "source", "pokemon_ids", "pokemon_id"]
COINS = (((HD, HD), 40), ((HD, TL), 30), ((TL,), 20))  # コインの面 → うしろげり 20 と追加（20・10・0）


# ---------------------------------------------------------------- 盤面


def rapidash():
    return S124.mon(S124.DARK_RAPIDASH, (S124.R, S124.R), evolved_from=S124.PONYTA)


def holders(key, count, *, opponent_bench=()):
    """わるいギャロップのワザ。自分の控えに、［わるいはどう］を持つ GR団のミュウツーが ``count`` 匹（2 匹以上なら、既定の集合では宣言の前に DF1）。"""
    return under(S124.board(rapidash(), S124.mon(H.LAPRAS, (S124.W,)), bench=tuple(S124.mon(S124.GR_MEWTWO) for _ in range(count)),
                            opponent_bench=opponent_bench), key)


def declare(state, index=KICK, *coins, mode=None):
    state = with_coin_results(state, *coins) if coins else state
    return apply_kernel(state, UseAttack(0, index)) if mode is None else apply_kernel(state, UseAttack(0, index), preflight=mode)


def record_of(done):
    (record,) = [e for e in done.log if e["kind"] == "convention_applied"]
    return record


def stops(test, state, command, code, mode=None):
    before = snap(state)
    with test.assertRaises(UnsupportedError) as raised:
        apply_kernel(state, command) if mode is None else apply_kernel(state, command, preflight=mode)
    test.assertEqual(raised.exception.code, code)
    test.assertEqual(snap(state), before)


class RegistrationTest(unittest.TestCase):
    def test_tr25_set_members_and_digests(self):
        spec = C.SETS[TR25]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr24 = C.SETS[TR24]
        self.assertEqual(len(tr24.members), 42)
        self.assertEqual(spec.members, tr24.members + ((CONV_ID, 1),))  # TR24@1 の 42 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR25])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (DF1,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-18", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if DF1 in c.scenes], [(CONV_ID, 1), ("PC-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS", 1)])  # v0.471: TR143 で入れかえる規約（同じ集合には置けない）

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr25(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(holders(key, 2), DF1), key)
        found = C.continuation_for(holders(TR25, 2), DF1)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), DF1, DF1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop(self):
        for key in STRICT_SETS:
            for count in (2, 3):
                with self.subTest(key=key, count=count):
                    for mode in PREFLIGHT_MODES:
                        stops(self, holders(key, count), UseAttack(0, KICK), DF1, mode)  # 宣言の前に止まる（コインを投げない）


class OneWorksTest(unittest.TestCase):
    def test_one_coin_group_and_one_bonus(self):
        """2 匹・3 匹でも、コインは 1 匹ぶん（1 枚目が「うら」なら 1 枚）、追加は 1 匹ぶん（0・10・20）。"""
        for count in (2, 3):
            for sides, damage in COINS:
                with self.subTest(count=count, sides=sides):
                    state = holders(TR25, count)
                    done = declare(state, KICK, *sides)
                    kinds = new_kinds(state, done)
                    self.assertEqual(kinds[:2], ["attack", "convention_applied"])
                    self.assertEqual(kinds[2:2 + len(sides) + 1], ["coin_flip"] * len(sides) + ["dark_pulse"])
                    self.assertEqual((kinds.count("coin_flip"), kinds.count("dark_pulse"), kinds.count("convention_applied")), (len(sides), 1, 1))
                    self.assertEqual(done.players[1].active.damage, damage)
                    candidates = [p.pokemon_id for p in state.players[0].bench]
                    record = record_of(done)
                    self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, DF1, DF1))
                    self.assertEqual((record["player"], record["source"], list(record["pokemon_ids"])), (0, SOURCE, candidates))
                    self.assertIn(record["pokemon_id"], candidates)
                    (pulse,) = [e for e in done.log if e["kind"] == "dark_pulse"]
                    self.assertEqual((pulse["pokemon_id"], pulse["amount"]), (record["pokemon_id"], damage - 20))
                    audited(self, done)

    def test_same_damage_and_coins_as_one_holder(self):
        """1 匹ぶんの効果: 1 匹だけのとき（既定の集合）と、ダメージ・コインの枚数と面が同じ。"""
        for sides, damage in COINS:
            with self.subTest(sides=sides):
                one, two = declare(holders(C.DEFAULT_SET, 1), KICK, *sides), declare(holders(TR25, 2), KICK, *sides)
                flips = [[e["result"] for e in done.log if e["kind"] == "coin_flip"] for done in (one, two)]
                self.assertEqual(flips[0], flips[1])
                self.assertEqual((one.players[1].active.damage, two.players[1].active.damage), (damage, damage))

    def test_every_preflight_mode_gives_the_same_result(self):
        results = {snap(declare(holders(TR25, 2), KICK, HD, TL, mode=mode)) for mode in PREFLIGHT_MODES}
        self.assertEqual(len(results), 1)

    def test_one_holder_is_the_same_as_the_default_set(self):
        logs = [[dict(e) for e in declare(holders(key, 1), KICK, HD, HD).log] for key in (TR25, C.DEFAULT_SET)]
        self.assertEqual(logs[0], logs[1])
        self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])

    def test_no_holder_and_non_dark_attacker_have_no_record(self):
        state = under(S124.board(S124.mon(H.LAPRAS, (S124.W,)), S124.mon(H.LAPRAS, (S124.W,)), bench=(S124.mon(S124.GR_MEWTWO), S124.mon(S124.GR_MEWTWO))), TR25)
        done = apply_kernel(state, UseAttack(0, 0))  # 「わるい」ポケモンでないワザ: ［わるいはどう］ははたらかない
        self.assertFalse([e for e in done.log if e["kind"] in ("convention_applied", "dark_pulse")])


class OtherStopsTest(unittest.TestCase):
    def test_dark_pulse_timing_stops_remain(self):
        """［わるいはどう］のほかの停止（DP1）は TR25 でも止まる（規約を当てた記録・コインの前）。"""
        asked = declare(holders(TR25, 2, opponent_bench=(H.RATTATA,)), FLAME_PILLAR, HD, HD)  # ひばしら: 相手の対戦ポケモンへのダメージは 1 匹ぶんの追加で続く
        d = asked.decision
        self.assertEqual((d.kind, d.context_value("unresolved_code")), ("discard_energy", DP1))
        self.assertEqual(len([e for e in asked.log if e["kind"] == "convention_applied"]), 1)
        stops(self, asked, ResolveDecision(0, d.id, (d.options[0],)), DP1)  # 同じワザの 2 つめのダメージ
        done = apply_kernel(asked, ResolveDecision(0, d.id, ()))
        self.assertEqual(done.players[1].active.damage, 50)
        self.assertEqual(len([e for e in done.log if e["kind"] == "dark_pulse"]), 1)
        audited(self, done)

    def test_damage_calculation_sites_still_stop(self):
        """［DARK df］・［NORMAL df］ のダメージの計算の箇所は、この規約では続けない（TR25 でも DF1）。"""
        for key in (TR25, C.DEFAULT_SET):
            with self.subTest(key=key):
                normal = under(S97.board(S97.mon(H.RATTATA, (S97.W,)), opponent=S97.mon(S97.UI), opponent_bench=(S97.mon(S97.UN), S97.mon(S97.UN))), key)
                stops(self, normal, UseAttack(0, 0), DF1)
                dark = under(S97.board(S97.umbreon(), opponent=S97.mon(S97.UD), opponent_bench=(S97.mon(S97.UD),)), key)
                stops(self, dark, UseAttack(0, 0), DF1)
                chosen = under(S97.board(S97.mon(S97.MURKROW, (S97.DK, S97.W)), opponent=S97.mon(H.RATTATA),
                                         opponent_bench=(S97.mon(S97.UI), S97.mon(S97.UD), S97.mon(S97.UD))), key)
                choosing = S97.declare(chosen, 1)
                self.assertEqual(choosing.decision.context_value("unresolved_code"), DF1)  # 選んだポケモンへのダメージ: 選ぶと止める


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr25(self):
        game = A.HostedGame(holders(TR25, 2).clone())
        self.assertEqual(game.submit(UseAttack(0, KICK), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(record_of(game.state)["source"], SOURCE)
        game = A.HostedGame(holders(C.DEFAULT_SET, 2).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, KICK), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        state = with_coin_results(holders(TR25, 2), HD, TL)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR25))
        self.assertEqual(snap(apply_kernel(report.state, UseAttack(0, KICK))), snap(apply_kernel(state, UseAttack(0, KICK))))


class AuditTest(unittest.TestCase):
    def done(self):
        return declare(holders(TR25, 2), KICK, HD, HD)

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
        other = next(p for p in record["pokemon_ids"] if p != record["pokemon_id"])
        pulse = next(dict(e) for e in done.log if e["kind"] == "dark_pulse")
        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("holder_not_a_candidate", lambda log, i: log[i].update(pokemon_id=99)), ("bad_player", lambda log, i: log[i].update(player=2)),
                              ("other_user", lambda log, i: log[i].update(player=1)), ("missing_candidates", lambda log, i: log[i].pop("pokemon_ids")),
                              ("one_candidate", lambda log, i: log[i].update(pokemon_ids=(record["pokemon_id"],))),
                              ("repeated_candidate", lambda log, i: log[i].update(pokemon_ids=(record["pokemon_id"],) * 2)),
                              ("other_holder_than_the_coin", lambda log, i: log[i].update(pokemon_id=other)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source="PMCG4-014")),
                              ("other_attack", lambda log, i: log[i].update(source=f"{S124.DARK_RAPIDASH}#{FLAME_PILLAR}")),
                              ("twice", lambda log, i: log.insert(i, dict(log[i]))),
                              ("no_declaration", lambda log, i: log.pop(i - 1)),
                              ("no_coin_after", lambda log, i: log.insert(i + 1, {"kind": "effect_skipped", "turn": record["turn"], "player": 0})),
                              ("second_bonus", lambda log, i: log.insert(i + 4, dict(pulse, pokemon_id=other)))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR24)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        records = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(records[0], records[1])
        self.assertEqual(records[0], records[2])
        self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr25-v0.272.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr25-v0.272.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR25[0], 1, C.PINNED_SET_DIGESTS[TR25], len(C.SETS[TR25].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["scene"] for s in data["scenes"]}, {"two_dark_pulse_holders", "three_dark_pulse_holders"})
        self.assertEqual({s["site"] for s in data["not_covered"]}, {"damage_calculation_ignored_scope", "damage_calculation", "chosen_target_damage"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR25@1", DF1, data["convention"]["digest"], data["set"]["digest"], "2026-12-18", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.266.md"):
            self.assertIn("play-convention-tr25-v0.272.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
