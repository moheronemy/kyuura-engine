"""v0.263（docs/play-convention-tr16-v0.263.md）: こんらんしたワザで自分が受ける 20 ダメージを「ワザによるダメージ」として扱う（A11）プレイ用の続行規約
PC-CONFUSION-DAMAGE-AS-ATTACK@1（開発用の集合 CS-KYUURA-PLAY-TR16@1）。

利用者の決定（2026-12-17。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D3 の案 A: プラスパワー・ディフェンダーを当てはめる。同じ日に、同じ問いで止めていたほかの効果にも
広げると決めた）。明示的に選んだ TR16 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（A11 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR15）は今のまま、宣言の前に止まる（状態・ログ・乱数は変わらない）
- TR16: A11 で止めていた 10 の盤面の計算。止めていなかった盤面・コインが「おもて」の盤面は、既定の集合と同じログ
- 規約で決めない場面（計算の順番の決定が要る）は、今までどおり止まる
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest
from unittest import mock

from kyuura_engine import UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import procedures as PR
from kyuura_engine import snapshot as S
from kyuura_engine.coins import CoinSide
from kyuura_engine.damage import DamageOrderRequired
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.state import SpecialConditions
from tests import helpers as H
from tests import test_confusion_attacks as SC
from tests import test_continuous_powers_v0_46 as S46
from tests import test_damage_modifiers_condition_bonuses_v0_108 as S108
from tests import test_darkness_metal_energy_v0_78 as S78
from tests import test_endure_armor_up_v0_110 as S110
from tests import test_markers_counters_v0_90 as S90
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr15_v0_262 as T15
from tests import test_pokemon_tools_stadiums_v0_81 as S81
from tests import test_power_suppression_lasting_locks_v0_92 as S92
from tests.helpers import apply_kernel, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR16, TR15 = ("CS-KYUURA-PLAY-TR16", 1), ("CS-KYUURA-PLAY-TR15", 1)
CONV_ID = "PC-CONFUSION-DAMAGE-AS-ATTACK"
A11 = "UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS"
STRICT_SETS = (C.DEFAULT_SET, TR15)
EXISTING_SET_DIGESTS = {**T15.EXISTING_SET_DIGESTS, TR15: "sha256:3a47479651bb248975839666b00b9c4639bab9cb7849ef21afc4137ac10f0f4d"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
HD, TL = CoinSide.HEADS, CoinSide.TAILS


# ---------------------------------------------------------------- 盤面（既定の集合では、こんらんのコインが「うら」なら A11 で止まる）。(状態, ワザを使うプレイヤー, ワザの位置) を返す


def pluspower():
    return SC.play_all(SC.confused(SC.VULPIX, hand_cards=[SC.PLUSPOWER]), SC.PLUSPOWER), 0, SC.CONFUSE_RAY


def defender():
    return SC.play_all(SC.confused(SC.VULPIX, hand_cards=[SC.DEFENDER]), SC.DEFENDER), 0, SC.CONFUSE_RAY


def metal_energy():
    return S78.board(active=S78.mon(S78.HITMONCHAN, (S78.FIGHTING, S78.MT), confusion=True), opponent_active=S78.mon(S78.RATTATA)), 0, 0


def rampage_power():  # わるいオコリザルの［きょうぼう］
    return S46.board(S46.mon(S46.DARK_PRIMEAPE, (S46.F, S46.F), confusion=True)), 0, 0


def relaxing_aroma():  # 相手のバトル場のエリカのフシギソウの［くつろぐかおり］
    return S46.board(S46.mon(S46.HITMONCHAN, (S46.F, S46.F, S46.F), confusion=True), S46.mon(S46.ERIKAS_IVYSAUR, (S46.G,))), 0, 0


def curse_marker():  # のろいマーカーののった、自分の弱点が当てはまるポケモン
    return S90.board(S90.mon(H.JYNX_PR1, (S90.P, S90.W), confusion=True, markers=[S90.MARKER_CURSE])), 0, 1


def bellsprout_tower():  # 「無色」ポケモンとマダツボミのとう
    owner = next(v for v in vars(S81).values() if isinstance(v, type) and hasattr(v, "_attack_board"))
    state = owner._attack_board(object.__new__(owner), S81.mon(H.RATTATA, (S81.W,), confusion=True), S81.mon(H.HITMONCHAN, (S81.FT,)), hand=[S81.BELLSPROUT_TOWER])
    return S81.use(state, S81.BELLSPROUT_TOWER), 0, 0


def screech():  # 「いやなおと」を受けたポケモン
    state = S92.board(S92.mon(S92.ONIX, (S92.F, S92.F)), opponent=S92.mon(H.HITMONCHAN, (S92.F, S92.F), confusion=True))
    return S92.declare(state, 0), 1, 0


def negative_ion():  # 「マイナスイオン」を受けたポケモン
    _, given = S108.negative_ion(S108.mon(S108.RATTATA, (S108.W,), confusion=True))
    return given, 1, 0


def armor_up():  # 「こうてつか」を持ち、20 で残りHPがなくなるポケモン
    _, given = S110.armored(S110.mon(H.RATTATA, (S110.W,)), forretress=S110.mon(S110.FORRETRESS, (S110.G, S110.G), damage=50))
    again = S110.own_turn_again(given)
    again.players[0].active.conditions = SpecialConditions(exclusive=S110.CONFUSED)
    return again, 0, 0


# 盤面 → (与えるダメージ, 計算の記録の 2 つめからの (段階の名前の始め, 数))
SCENES = {
    pluspower: (30, [("5 ", 30)]),
    defender: (0, [("7 ", 0)]),
    metal_energy: (0, [("5 ", 10), ("7 ", 0)]),
    rampage_power: (50, [("2 ", 50)]),
    relaxing_aroma: (10, [("6 ", 10)]),
    curse_marker: (80, [("3 弱点", 80)]),
    bellsprout_tower: (0, [("6 ", -10)]),
    screech: (40, [("8 ", 40)]),
    negative_ion: (10, [("2 ", 10)]),
    armor_up: (20, []),
}


def tails(make, key, mode=None):
    state, player, index = make()
    state = with_coin_results(under(state, key), TL)
    return state, (apply_kernel(state, UseAttack(player, index)) if mode is None else apply_kernel(state, UseAttack(player, index), preflight=mode))


def record_of(done):
    (record,) = [e for e in done.log if e["kind"] == "convention_applied"]
    return record


def plain(key, side):
    """ダメージを変える効果のない、こんらん状態のロコン（既定の集合でも止まらない）。"""
    state = with_coin_results(under(SC.confused(SC.VULPIX), key), side)
    return apply_kernel(state, UseAttack(0, SC.CONFUSE_RAY))


class RegistrationTest(unittest.TestCase):
    def test_tr16_set_members_and_digests(self):
        spec = C.SETS[TR16]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr15 = C.SETS[TR15]
        self.assertEqual(len(tr15.members), 34)
        self.assertEqual(spec.members, tr15.members + ((CONV_ID, 1),))  # TR15@1 の 34 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR16])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (A11,))
        self.assertEqual(convention.content["record"], ["player", "source", "pokemon_id", "amount"])
        self.assertIn("2026-12-17", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if A11 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr16(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(under(pluspower()[0], key), A11), key)
        found = C.continuation_for(under(pluspower()[0], TR16), A11)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), A11, A11))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_declaration_still_stops(self):
        for key in STRICT_SETS:
            for make in SCENES:
                with self.subTest(key=key, scene=make.__name__):
                    state, player, index = make()
                    state = with_coin_results(under(state, key), TL)
                    before = snap(state)
                    for mode in PREFLIGHT_MODES:
                        with self.assertRaises(UnsupportedError) as raised:
                            apply_kernel(state, UseAttack(player, index), preflight=mode)
                        self.assertEqual(raised.exception.code, A11)
                    self.assertEqual(snap(state), before)


class CalculationTest(unittest.TestCase):
    def test_the_20_is_calculated_as_attack_damage(self):
        for make, (amount, steps) in SCENES.items():
            with self.subTest(scene=make.__name__):
                state, done = tails(make, TR16)
                player = make()[1]
                attacker = state.players[player].active
                (hit,) = [e for e in done.log[len(state.log):] if e["kind"] == "confusion_damage"]
                self.assertEqual((hit["amount"], hit["as_attack_damage"], hit["player"], hit["pokemon_id"]), (amount, True, player, attacker.pokemon_id))
                self.assertEqual(hit["steps"][0], ("1 基本となる計算", 20))
                self.assertEqual([(label[:len(start)], value) for (label, value), (start, _) in zip(hit["steps"][1:], steps)], steps)
                self.assertEqual(len(hit["steps"]), 1 + len(steps))
                self.assertFalse([e for e in done.log[len(state.log):] if e["kind"] == "damage"])  # もとのワザのダメージはない
                record = record_of(done)
                self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, A11, A11))
                self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["amount"]), (player, hit["effect"], attacker.pokemon_id, amount))
                kinds = new_kinds(state, done)
                self.assertLess(kinds.index("confusion_damage"), kinds.index("convention_applied"))
                audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        for make in SCENES:
            with self.subTest(scene=make.__name__):
                results = {snap(tails(make, TR16, mode)[1]) for mode in PREFLIGHT_MODES}
                self.assertEqual(len(results), 1)

    def test_curse_marker_uses_the_attack_multiplier(self):
        _, done = tails(curse_marker, TR16)
        (hit,) = [e for e in done.log if e["kind"] == "confusion_damage"]
        self.assertEqual((hit["weakness"], hit["weakness_multiplier"], hit["amount"]), (True, 4, 80))

    def test_armor_up_survives_the_confusion_damage(self):
        state, done = tails(armor_up, TR16)
        (survived,) = [e for e in done.log[len(state.log):] if e["kind"] == "knockout_survived"]
        attacker = state.players[0].active
        self.assertEqual((survived["pokemon_id"], survived["remaining_hp"], survived["attacker_pokemon_id"]), (attacker.pokemon_id, 10, attacker.pokemon_id))
        self.assertFalse([e for e in done.log[len(state.log):] if e["kind"] == "knock_out"])
        self.assertEqual(done.players[0].active.pokemon_id, attacker.pokemon_id)

    def test_knock_out_by_the_boosted_damage(self):
        """のろいマーカーの 80 で HP 以上になれば、今までのこんらんのダメージと同じく「きぜつ」する（相手がサイドを取る）。"""
        state, done = tails(curse_marker, TR16)
        self.assertTrue([e for e in done.log[len(state.log):] if e["kind"] == "knock_out"])

    def test_heads_and_plain_boards_are_the_same_as_the_default_set(self):
        """コインが「おもて」ならこんらんのダメージはなく、規約も当てない（既定の集合では、同じ盤面は「おもて」でも宣言の前に止まる）。ダメージを変える効果のない盤面は、
        「うら」でも既定の集合と同じログ（今までの 20）。"""
        for make in (pluspower, rampage_power):
            state, player, index = make()
            done = apply_kernel(with_coin_results(under(state, TR16), HD), UseAttack(player, index))
            self.assertFalse([e for e in done.log if e["kind"] in ("convention_applied", "confusion_damage")], make.__name__)
        for side in (HD, TL):
            logs = [[dict(e) for e in plain(key, side).log] for key in (TR16, C.DEFAULT_SET)]
            self.assertEqual(logs[0], logs[1])
            self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied" or e.get("as_attack_damage")])
        self.assertEqual([e["amount"] for e in plain(TR16, TL).log if e["kind"] == "confusion_damage"], [20])

    def test_a_calculation_that_needs_an_order_decision_still_stops(self):
        """同じ段階の効果の計算の順番をプレイヤーが決める場面（p.321）は、規約で決めていないので、今までどおり A11 で止まる（状態は変わらない）。盤面ではなく、
        計算が順番の決定を求めたときの扱いを確かめる。"""
        state, player, index = pluspower()
        state = with_coin_results(under(state, TR16), TL)
        before = snap(state)
        with mock.patch("kyuura_engine.effects.confusion_attack_damage_calculation", side_effect=DamageOrderRequired(8, ())):
            problem, lookup, calc = PR.confusion_damage_ruling(state, state.players[player].active)
            self.assertEqual((problem.code, lookup, calc), (A11, None, None))
            for mode in PREFLIGHT_MODES:
                with self.assertRaises(UnsupportedError) as raised:
                    apply_kernel(state, UseAttack(player, index), preflight=mode)
                self.assertEqual(raised.exception.code, A11)
        self.assertEqual(snap(state), before)

    def test_ruling_without_a_problem(self):
        state = under(SC.confused(SC.VULPIX), TR16)
        self.assertEqual(PR.confusion_damage_ruling(state, state.players[0].active), (None, None, None))


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr16(self):
        state, _ = tails(rampage_power, TR16)
        game = A.HostedGame(state.clone())
        self.assertEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), snap(apply_kernel(state, UseAttack(0, 0))))
        strict, player, index = rampage_power()
        game = A.HostedGame(with_coin_results(strict, TL).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(player, index), submitter=player).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        state, done = tails(pluspower, TR16)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR16))
        self.assertEqual(snap(apply_kernel(report.state, UseAttack(0, SC.CONFUSE_RAY))), snap(done))


class AuditTest(unittest.TestCase):
    def done(self):
        return tails(rampage_power, TR16)[1]

    def tampered(self, done, change, kind="convention_applied"):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == kind)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        done = self.done()
        self.assertEqual(s2a_problems(done), [])
        for label, change in (("extra_field", lambda log, i: log[i].update(available=1)), ("missing_amount", lambda log, i: log[i].pop("amount")),
                              ("negative_amount", lambda log, i: log[i].update(amount=-10)), ("other_amount", lambda log, i: log[i].update(amount=20)),
                              ("bad_player", lambda log, i: log[i].update(player=2)), ("other_user", lambda log, i: log[i].update(player=1)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source="PMCG4-041")),
                              ("other_attack", lambda log, i: log[i].update(source="PMCG4-041#1")),
                              ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")), ("other_pokemon", lambda log, i: log[i].update(pokemon_id=99)),
                              ("removed", lambda log, i: log.pop(i)),
                              ("twice", lambda log, i: log.insert(i, dict(log[i])))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])
        for label, change in (("mark_removed", lambda log, i: log[i].pop("as_attack_damage")), ("mark_false", lambda log, i: log[i].update(as_attack_damage=False)),
                              ("damage_changed", lambda log, i: log[i].update(amount=20))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change, "confusion_damage")), [])

    def test_a_mark_without_a_record_is_detected(self):
        done = plain(TR16, TL)
        self.assertEqual(s2a_problems(done), [])
        self.assertNotEqual(s2a_problems(self.tampered(done, lambda log, i: log[i].update(as_attack_damage=True), "confusion_damage")), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR15)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        records = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(records[0], records[1])
        self.assertEqual(records[0], records[2])
        self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "source", "pokemon_id", "amount"})
        hits = [[e for e in visible_log(done, viewer) if e["kind"] == "confusion_damage"] for viewer in (0, 1, None)]
        self.assertEqual(hits[0], hits[1])
        self.assertEqual(hits[0], hits[2])
        self.assertTrue(hits[0][0]["as_attack_damage"])


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr16-v0.263.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr16-v0.263.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR16[0], 1, C.PINNED_SET_DIGESTS[TR16], len(C.SETS[TR16].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["scene"]: s["damage"] for s in data["scenes"]}, {make.__name__: amount for make, (amount, _) in SCENES.items()})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR16@1", A11, data["convention"]["digest"], data["set"]["digest"], "2026-12-17", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.254.md"):
            self.assertIn("play-convention-tr16-v0.263.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
