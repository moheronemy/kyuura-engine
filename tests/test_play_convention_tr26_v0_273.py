"""v0.273（docs/play-convention-tr26-v0.273.md）: ワザの処理が終わって変身の状態が変わり、HP がのっているダメージ以下になったポケモンのきぜつを判定する時点（TK1）の
プレイ用の続行規約 PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER@1（開発用の集合 CS-KYUURA-PLAY-TR26@1）。

利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E4 の案 A: その処理のきぜつといっしょに判定する）。明示的に選んだ TR26 の集合だけで有効。
プレイ用の取り決めで、史実の裁定の確定ではない（TK1 の停止コードは厳密側・既存の集合で active のまま）。当てるのは、ワザの要素のあと・きぜつの判定の前の解除の箇所だけ。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR25）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR26: 止めずに進み、もどったポケモンは、そのワザのきぜつの判定で「きぜつ」する（記録 → きぜつ → サイド）
- 境界: もどっても HP がのっているダメージより大きければ、既定の集合と同じログ（記録なし）
- この規約で続けない TK1 の箇所（きぜつの処理のあとの最大HPの確かめ・トレーナーの処理の終わり・HP がのっているダメージ以下でなくなる向き）は TR26 でも止まる
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import effects as E
from kyuura_engine import snapshot as S
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.state import Phase
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr25_v0_272 as T25
from tests import test_super_transform_dark_pulse_v0_124 as S124
from tests.helpers import apply_kernel
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR26, TR25 = ("CS-KYUURA-PLAY-TR26", 1), ("CS-KYUURA-PLAY-TR25", 1)
CONV_ID = "PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER"
TK1 = "UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING"
STRICT_SETS = (C.DEFAULT_SET, TR25)
EXISTING_SET_DIGESTS = {**T25.EXISTING_SET_DIGESTS, TR25: "sha256:403d99b3c126f0a047b94fbcbaad871394fe2f1a894b13bee711a5883b46d52c"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
WHIRLWIND = 0  # ピジョン（PMCG1-066）の「ふきとばし」（20 ダメージ。相手が選ぶ控えと入れ替える）
SOURCE = f"{H.PIDGEOTTO}#{WHIRLWIND}"
FIELDS = ["player", "source", "pokemon_id", "target_owner"]


# ---------------------------------------------------------------- 盤面


def whirlwind(key, damage, *, opponent_bench=(H.RATTATA,)):
    """ピジョン（HP60）の「ふきとばし」20。相手の対戦ポケモンは［へんしん］のメタモン（ピジョンの姿の HP60。印刷の HP は 50）で、``damage`` のダメージがのっている。
    ワザのあと、メタモンは控えにもどって姿がもどる。``damage`` が 30 なら、もどった HP50 がのっているダメージ 50 以下になる（既定の集合では TK1）。"""
    return under(S124.board(S124.mon(H.PIDGEOTTO, (S124.W, S124.W), evolved_from=H.PIDGEY), S124.mon(S124.CLASSIC_DITTO, damage=damage),
                            opponent_bench=opponent_bench), key)


def finish(state):
    """決定（入れ替える控え・サイド・バトル場に出す）を、最初の選べるもので答えて進める。"""
    while state.decision is not None:
        d = state.decision
        state = apply_kernel(state, ResolveDecision(d.player, d.id, (d.options[0],)))
    return state


def switched(state, mode=None):
    """「ふきとばし」を宣言し、入れ替える控えの決定に答える（相手の控えが 1 匹でも、相手が選ぶ決定が出る）。"""
    asked = apply_kernel(state, UseAttack(0, WHIRLWIND)) if mode is None else apply_kernel(state, UseAttack(0, WHIRLWIND), preflight=mode)
    d = asked.decision
    assert (d.kind, d.player) == ("forced_switch", 1), (d.kind, d.player)
    return apply_kernel(asked, ResolveDecision(1, d.id, (d.options[0],)))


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
    def test_tr26_set_members_and_digests(self):
        spec = C.SETS[TR26]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr25 = C.SETS[TR25]
        self.assertEqual(len(tr25.members), 43)
        self.assertEqual(spec.members, tr25.members + ((CONV_ID, 1),))  # TR25@1 の 43 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR26])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (TK1,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-19", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if TK1 in c.scenes], [(CONV_ID, 1), ("PC-TRANSFORM-CHANGE-KNOCKOUT", 1), ("PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED", 1), ("PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT", 1), ("PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END", 1), ("PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED", 1),
                         ("PC-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED", 1)])  # v0.323: TR46 で入れかえる規約（同じ集合には置けない）

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr26(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(whirlwind(key, 30), TK1), key)
        found = C.continuation_for(whirlwind(TR26, 30), TK1)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), TK1, TK1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                stops(self, whirlwind(key, 30), UseAttack(0, WHIRLWIND), TK1)  # 先読みが、入れ替えの答えのどれでも止まると確かめて、宣言の前に止める
                for mode in PREFLIGHT_MODES:
                    state = whirlwind(key, 30)
                    before = snap(state)
                    with self.assertRaises(UnsupportedError) as raised:  # 先読みの方式によって、宣言か、入れ替えの決定への答えで止まる
                        switched(state, mode)
                    self.assertEqual(raised.exception.code, TK1, mode)
                    self.assertEqual(snap(state), before)


class TogetherTest(unittest.TestCase):
    def test_reverted_pokemon_is_knocked_out_in_the_attack_knockout_check(self):
        """止めずに進む。もどったメタモン（控え・HP50・ダメージ 50）は、そのワザのきぜつの判定で「きぜつ」し、ワザを使った側がサイドを取る。"""
        state = whirlwind(TR26, 30)
        ditto = state.players[1].active
        asked = switched(state)
        kinds = new_kinds(state, asked)
        self.assertEqual(kinds[:4], ["attack", "damage", "forced_switch", "convention_applied"])
        self.assertEqual(kinds.index("knock_out"), 4)  # 記録のすぐあとが、きぜつの処理
        self.assertEqual((asked.decision.kind, asked.decision.player), ("take_prize", 0))
        record = record_of(asked)
        self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, TK1, TK1))
        self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["target_owner"]), (0, SOURCE, ditto.pokemon_id, 1))
        (knocked,) = [e for e in asked.log if e["kind"] == "knock_out"]
        self.assertEqual(knocked["player"], 1)
        self.assertIsNone(asked.find_pokemon(ditto.pokemon_id))
        done = finish(asked)
        self.assertIs(done.phase, Phase.MAIN)
        self.assertEqual(len(done.players[0].prizes), 5)
        self.assertEqual(len([e for e in done.log if e["kind"] == "convention_applied"]), 1)
        audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        results = {snap(switched(whirlwind(TR26, 30), mode)) for mode in PREFLIGHT_MODES}
        self.assertEqual(len(results), 1)

    def test_choice_of_the_new_active_comes_before_the_record(self):
        """相手の控えが 2 匹なら、入れ替える控えの決定が先。答えのあとで、もどったメタモンに規約を当てる（どの答えでも同じ）。"""
        for pick in (0, 1):
            with self.subTest(pick=pick):
                state = whirlwind(TR26, 30, opponent_bench=(H.RATTATA, H.RATTATA))
                asked = apply_kernel(state, UseAttack(0, WHIRLWIND))
                d = asked.decision
                self.assertEqual((d.kind, d.player, len(d.options)), ("forced_switch", 1, 2))
                self.assertFalse([e for e in asked.log if e["kind"] == "convention_applied"])
                after = apply_kernel(asked, ResolveDecision(1, d.id, (d.options[pick],)))
                self.assertEqual(record_of(after)["pokemon_id"], state.players[1].active.pokemon_id)
                self.assertEqual(len([e for e in after.log if e["kind"] == "knock_out"]), 1)
                audited(self, finish(after))

    def test_no_drop_below_damage_is_the_same_as_the_default_set(self):
        """境界: もどっても HP50 がのっているダメージ 40 より大きい（止まらない場面）。既定の集合と同じログで、記録はない。"""
        logs = [[dict(e) for e in finish(apply_kernel(whirlwind(key, 20), UseAttack(0, WHIRLWIND))).log] for key in (TR26, C.DEFAULT_SET)]
        self.assertEqual(logs[0], logs[1])
        self.assertFalse([e for e in logs[0] if e["kind"] in ("convention_applied", "knock_out")])

    def test_knocked_out_before_the_switch_is_the_same_as_the_default_set(self):
        """境界: ワザのダメージで、ピジョンの姿のまま HP60 以下になる（入れ替えない。ふつうのきぜつ）。記録はない。"""
        logs = [[dict(e) for e in finish(apply_kernel(whirlwind(key, 40), UseAttack(0, WHIRLWIND))).log] for key in (TR26, C.DEFAULT_SET)]
        self.assertEqual(logs[0], logs[1])
        self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])
        self.assertEqual(len([e for e in logs[0] if e["kind"] == "knock_out"]), 1)


class OtherStopsTest(unittest.TestCase):
    def test_drop_after_the_knockout_processing_still_stops(self):
        """写したワザで変身のもとをきぜつさせ、きぜつの処理のあとでもどって HP がのっているダメージ以下になる（v0.124 の盤面）。きぜつの判定のあとの確かめの箇所で、
        この規約では続けない（TR26 でも TK1）。"""
        for key in (TR26, C.DEFAULT_SET):
            with self.subTest(key=key):
                state = S124.board(S124.mon(S124.DITTO_SUPER, (S124.W, S124.W), damage=30), S124.mon(S124.LAPRAS, (S124.W,), damage=70), bench=(S124.RATTATA,),
                                   opponent_bench=(S124.RATTATA,))
                mine = S124.super_transform(state, state.players[1].active.pokemon_id)
                mine.players[0].active.damage = 40
                mine = under(mine, key)
                stops(self, mine, UseAttack(0, 0, card=S124.current_form(mine, mine.players[0].active).card), TK1)

    def test_trainer_release_still_stops(self):
        """トレーナーカードの処理の終わりの解除（v0.124 の突風の盤面）は、この規約では続けない（TR26 でも TK1）。"""
        for key in (TR26, C.DEFAULT_SET):
            with self.subTest(key=key):
                only = under(S124.board(S124.mon(S124.LAPRAS, (S124.W,)), S124.mon(S124.CLASSIC_DITTO, damage=60), opponent_bench=(S124.CHARMANDER,), hand=(S124.GUST,)), key)
                if E.max_hp(only, only.players[1].active) <= 60:
                    self.skipTest("盤面の前提（ラプラスの姿の HP がダメージより大きい）が合わない")
                stops(self, only, PlayTrainer(0, S124.card_of(only, 0, S124.GUST)), TK1)

    @staticmethod
    def to_bench(state):
        """相手の対戦ポケモン（メタモン）を控えにもどす（盤面を直接作る。姿がもどる）。"""
        state = state.clone()
        side = state.players[1]
        side.bench.append(side.active)
        side.active = side.bench.pop(0)
        return state

    def frozen(self, attacker, damage):
        """``attacker`` の姿のメタモンを固定し（処理の始め）、そのあとでダメージをのせた状態。"""
        state = under(S124.board(S124.mon(attacker), S124.mon(S124.CLASSIC_DITTO), opponent_bench=(H.RATTATA,)), TR26)
        E.freeze_forms(state)
        self.assertTrue(state.frozen_forms)
        state.players[1].active.damage = damage
        return state

    def test_release_function_applies_only_at_the_attack_end_and_only_when_hp_drops(self):
        """解除の関数を、作った状態で直接確かめる。ワザの終わりの解除（``attack_end``）で、HP がのっているダメージ以下に**なる**向きだけに規約を当てる。"""
        drop = self.to_bench(self.frozen(H.PIDGEOTTO, 55))  # ピジョンの姿 HP60 > 55 → もどって HP50 ≦ 55
        ditto = drop.players[1].bench[-1].pokemon_id
        applied = drop.clone()
        E.release_frozen_forms(applied, attack_end=(0, SOURCE))
        self.assertEqual((record_of(applied)["pokemon_id"], record_of(applied)["target_owner"]), (ditto, 1))
        with self.assertRaises(UnsupportedError) as raised:
            E.release_frozen_forms(drop.clone())  # ワザの終わりでない解除（特殊能力・トレーナー）は、TR26 でも止める
        self.assertEqual(raised.exception.code, TK1)
        lift = self.to_bench(self.frozen(H.PIDGEY, 45))  # ポッポの姿 HP40 ≦ 45 → もどって HP50 > 45（「きぜつ」しなくなる向き）
        for attack_end in ((0, SOURCE), None):
            with self.subTest(attack_end=attack_end):
                trial = lift.clone()
                with self.assertRaises(UnsupportedError) as raised:
                    E.release_frozen_forms(trial, attack_end=attack_end)  # 決めていない向きは、ワザの終わりの解除でも止める
                self.assertEqual(raised.exception.code, TK1)
                self.assertFalse([e for e in trial.log if e["kind"] == "convention_applied"])
        same = self.frozen(H.PIDGEOTTO, 55)  # 姿が変わらなければ、止まらず、記録もない
        E.release_frozen_forms(same, attack_end=(0, SOURCE))
        self.assertFalse([e for e in same.log if e["kind"] == "convention_applied"])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr26(self):
        game = A.HostedGame(whirlwind(TR26, 30).clone())
        self.assertEqual(game.submit(UseAttack(0, WHIRLWIND), submitter=0).outcome, D.ACCEPTED)
        d = game.state.decision
        self.assertEqual(game.submit(ResolveDecision(1, d.id, (d.options[0],)), submitter=1).outcome, D.ACCEPTED)
        self.assertEqual(record_of(game.state)["source"], SOURCE)
        game = A.HostedGame(whirlwind(C.DEFAULT_SET, 30).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, WHIRLWIND), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        state = whirlwind(TR26, 30)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR26))
        self.assertEqual(snap(switched(report.state)), snap(switched(state)))


class AuditTest(unittest.TestCase):
    def done(self):
        return finish(switched(whirlwind(TR26, 30)))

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
        knock = next(dict(e) for e in done.log if e["kind"] == "knock_out")
        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("missing_owner", lambda log, i: log[i].pop("target_owner")), ("bad_owner", lambda log, i: log[i].update(target_owner=2)),
                              ("bad_player", lambda log, i: log[i].update(player=2)), ("other_user", lambda log, i: log[i].update(player=1)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source=H.PIDGEOTTO)),
                              ("other_attack", lambda log, i: log[i].update(source=f"{H.PIDGEOTTO}#1")),
                              ("twice", lambda log, i: log.insert(i, dict(log[i]))),
                              ("no_declaration", lambda log, i: log.pop(i - 3)),
                              ("after_the_knockout", lambda log, i: log.insert(i, dict(knock, turn=record["turn"])))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR25)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        records = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(records[0], records[1])
        self.assertEqual(records[0], records[2])
        self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr26-v0.273.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr26-v0.273.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR26[0], 1, C.PINNED_SET_DIGESTS[TR26], len(C.SETS[TR26].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["scene"] for s in data["scenes"]}, {"attack_end_release_drop"})
        self.assertEqual({s["site"] for s in data["not_covered"]},
                         {"attack_end_release_lift", "after_knockout_max_hp_drop", "power_trainer_stadium_release", "pokemon_check", "switch_lookahead"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR26@1", TK1, data["convention"]["digest"], data["set"]["digest"], "2026-12-19", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.266.md"):
            self.assertIn("play-convention-tr26-v0.273.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
