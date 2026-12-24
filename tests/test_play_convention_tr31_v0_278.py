"""v0.278（docs/play-convention-tr31-v0.278.md）: オニスズメの「オウムがえし」（「前の相手の番に、このカードが受けたダメージと効果を【相手】に与える。
「オウムがえし」の効果は1回で消える。」）のプレイ用の続行規約 2 件（開発用の集合 CS-KYUURA-PLAY-TR31@1）。

- PC-MIRROR-MOVE-REFLECT-ONCE@1（OM1。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E10 の案 A）: 受けた続く効果を 1 度だけ与え、与えた効果はふつうに続く
- PC-MIRROR-MOVE-ATTACK-ONLY@1（OM2。同じ一覧の F6 の案 A）: 相手のワザで受けたダメージ・効果だけを与える

利用者の決定（2026-12-19）。明示的に選んだ TR31 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（OM1・OM2 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR30）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR31（OM1）: 受けたねむり・こんらんを相手の対戦ポケモンに 1 度だけ与える。与えた特殊状態は、ふつうの特殊状態と同じに続く
- TR31（OM2）: ワザ以外で受けたものは与えず、相手のワザで受けたものだけを与える（相手のワザを受けていなければ、与えるものはない）
- 境界: 続く効果のない場面（ダメージ・マヒ）・ワザ以外で受けていない場面は、1 つ前の集合と同じログ（記録なし）
- この規約で続けない場面（どく・持続する効果・2 つ以上の特殊状態）は TR31 でも OM1 で止まる
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import dataclasses
import json
import pathlib
import unittest

from kyuura_engine import EndTurn, PlayTrainer, UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.state import AttackReceived
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr30_v0_277 as T30
from tests.helpers import apply_kernel, build_test_state, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR31, TR30 = ("CS-KYUURA-PLAY-TR31", 1), ("CS-KYUURA-PLAY-TR30", 1)
ONCE_ID, ONLY_ID = "PC-MIRROR-MOVE-REFLECT-ONCE", "PC-MIRROR-MOVE-ATTACK-ONLY"
OM1, OM2 = "UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT", "UNRESOLVED_MIRROR_MOVE_NON_ATTACK"
STRICT_SETS = (C.DEFAULT_SET, TR30)
EXISTING_SET_DIGESTS = {**T30.EXISTING_SET_DIGESTS, TR30: "sha256:2cbec76136ead6fcce2773b881992a34a01f2acc649c7b6b8b0a4ea7ed3e6c37"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
ONCE_FIELDS, ONLY_FIELDS = ["player", "source", "pokemon_id", "element"], ["player", "source", "pokemon_id"]
HEADS, TAILS = CoinSide.HEADS, CoinSide.TAILS
TURN = 5  # オニスズメの持ち主（プレイヤー 0）の番。受けるのは 1 つ前の相手の番
SPEAROW, LICKITUNG, CLEFAIRY, LAPRAS, WEEDLE, SANDSHREW, DIGGER = H.SPEAROW, H.LICKITUNG, H.CLEFAIRY, H.LAPRAS, H.WEEDLE, H.SANDSHREW, H.DIGGER
G, W, F = H.GRASS, H.WATER, H.FIGHTING
ATTACK = f"{SPEAROW}#1"
USE = UseAttack(0, 1)  # プレイヤー 0 のオニスズメの「オウムがえし」
# 相手のポケモンと、前の相手の番に使うワザ: (カード, エネルギー, ワザの位置)
SING = (CLEFAIRY, (G,), 0)  # ピッピの「うたう」: コインが「おもて」ならねむり
SUPERSONIC = (LICKITUNG, (G, G), 1)  # ベロリンガの「ちょうおんぱ」: コインが「おもて」ならこんらん
CONFUSE_RAY = (LAPRAS, (W, W), 1)  # ラプラスの「あやしいひかり」: 10 ダメージ。コインが「おもて」ならこんらん
TONGUE_WRAP = (LICKITUNG, (G, G), 0)  # ベロリンガの「まきつくベロ」: 10 ダメージ。コインが「おもて」ならマヒ
POISON_STING = (WEEDLE, (G,), 0)  # ビードルの「どくばり」: 10 ダメージ。コインが「おもて」ならどく
SAND_ATTACK = (SANDSHREW, (F,), 0)  # サンドの「すなかけ」: 10 ダメージと、次の番のワザの成否のコイン（持続する効果）


# ---------------------------------------------------------------- 盤面


def coins(state, *sides):
    return with_coin_results(state, *sides) if sides else state


def before_opponent_turn(key, opponent, *, opponent_hand=()):
    card, energy, _ = opponent
    state = build_test_state([{"active": {"card": SPEAROW, "energy": [G, G, G]}, "bench": [H.RATTATA], "deck": [G] * 10, "prizes": 3},
                              {"active": {"card": card, "energy": list(energy)}, "bench": [H.RATTATA], "deck": [F] * 10, "prizes": 3, "hand": list(opponent_hand)}],
                             turn_number=TURN - 1, current_player=1)
    return under(state, key)


def healed(state):
    """オニスズメの特殊状態を直した盤面（ワザを使えるようにする。受けた記録は変わらない）。"""
    state = state.clone()
    spearow = state.players[0].active
    spearow.conditions = type(spearow.conditions)()
    return state


def received(key, opponent, *sides, digger=False):
    """前の相手の番に、相手がワザ（``opponent``）を使った盤面（オニスズメの持ち主の番）。``digger`` なら、ワザの前にトレーナー（バトル場は穴だらけ!）でオニスズメが 10 ダメージを
    受ける（相手が「おもて」・オニスズメの持ち主が「うら」）。オニスズメの特殊状態は直す。"""
    state = before_opponent_turn(key, opponent, opponent_hand=(DIGGER,) if digger else ())
    if digger:
        state = apply_kernel(coins(state, HEADS, TAILS), PlayTrainer(1, state.players[1].hand[-1]))
    state = apply_kernel(coins(state, *sides), UseAttack(1, opponent[2]))
    return healed(state)


def trainer_only(key):
    """前の相手の番に、ワザ以外（トレーナー）で 10 ダメージを受けただけの盤面（相手はワザを使わずに番を終わる）。"""
    state = before_opponent_turn(key, TONGUE_WRAP, opponent_hand=(DIGGER,))
    state = apply_kernel(coins(state, HEADS, TAILS), PlayTrainer(1, state.players[1].hand[-1]))
    return apply_kernel(state, EndTurn(1))


def records(done, convention=None):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] in ((ONCE_ID, ONLY_ID) if convention is None else (convention,))]


def stops(test, state, command, code, mode=None):
    before = snap(state)
    with test.assertRaises(UnsupportedError) as raised:
        apply_kernel(state, command) if mode is None else apply_kernel(state, command, preflight=mode)
    test.assertEqual(raised.exception.code, code)
    test.assertEqual(snap(state), before)


def opponent_active(state):
    return state.players[1].active


class RegistrationTest(unittest.TestCase):
    def test_tr31_set_members_and_digests(self):
        spec = C.SETS[TR31]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr30 = C.SETS[TR30]
        self.assertEqual(len(tr30.members), 48)
        self.assertEqual(spec.members, tr30.members + ((ONCE_ID, 1), (ONLY_ID, 1)))  # TR30@1 の 48 規約と、新しい 2 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR31])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        for convention_id, code, fields in ((ONCE_ID, OM1, ONCE_FIELDS), (ONLY_ID, OM2, ONLY_FIELDS)):
            convention = C.CONVENTIONS[(convention_id, 1)]
            self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
            self.assertEqual(convention.scenes, (code,))
            self.assertEqual(convention.content["record"], fields)
            self.assertIn("2026-12-19", convention.content["adoption"])
            self.assertIn((convention_id, 1), C.DEFAULT_REGISTRY.implemented_continuations)
            later = [("PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED", 1), ("PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN", 1), ("PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK", 1), ("PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK", 1), ("PC-MIRROR-MOVE-REFLECT-ONCE-GROWL", 1), ("PC-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK", 1)] if convention_id == "PC-MIRROR-MOVE-REFLECT-ONCE" else []  # v0.331: TR52 で入れかえる規約
            self.assertEqual([key for key, c in C.CONVENTIONS.items() if code in c.scenes], [(convention_id, 1), *later])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((ONCE_ID, 1), C.SETS[key].members)
                self.assertNotIn((ONLY_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr31(self):
        for convention_id, code in ((ONCE_ID, OM1), (ONLY_ID, OM2)):
            for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
                self.assertIsNone(C.continuation_for(before_opponent_turn(key, SING), code), key)
            found = C.continuation_for(before_opponent_turn(TR31, SING), code)
            self.assertEqual((found.convention, found.scene, found.code), ((convention_id, 1), code, code))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                text = path.read_text(encoding="utf-8")
                for convention_id in (ONCE_ID, ONLY_ID):
                    self.assertNotIn(f'"{convention_id}"', text, path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_in_every_mode(self):
        """厳密側: 宣言で止まる（OM1・OM2）。状態・ログ・乱数は変わらない。"""
        for key in STRICT_SETS:
            for mode in PREFLIGHT_MODES:
                with self.subTest(key=key, mode=mode):
                    stops(self, received(key, SING, HEADS, HEADS), USE, OM1, mode)
                    stops(self, received(key, SUPERSONIC, HEADS), USE, OM1, mode)
                    stops(self, received(key, CONFUSE_RAY, HEADS), USE, OM1, mode)
                    stops(self, trainer_only(key), USE, OM2, mode)
                    stops(self, received(key, TONGUE_WRAP, TAILS, digger=True), USE, OM2, mode)


class ReflectOnceTest(unittest.TestCase):
    """OM1: 受けたねむり・こんらんを 1 度だけ与える。与えた特殊状態はふつうに続く。"""

    def played(self, opponent, *sides, after=()):
        state = received(TR31, opponent, *sides)
        return state, apply_kernel(coins(state, *after), USE)

    def check_record(self, state, done, element):
        found = records(done)
        self.assertEqual(len(found), 1)
        record = found[0]
        self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (ONCE_ID, 1, OM1, OM1))
        self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["element"]), (0, ATTACK, state.players[0].active.pokemon_id, element))
        kinds = new_kinds(state, done)
        at = kinds.index("convention_applied")
        self.assertEqual(kinds[at:at + 2], ["convention_applied", "reflect_received"])
        event = done.log[len(state.log) + at + 1]
        self.assertIn(element, event["effects"])
        return event

    def test_received_sleep_is_given_and_lasts_like_any_sleep(self):
        """ピッピの「うたう」でねむりを受けた（ポケモンチェックのコインは「おもて」で回復）。「オウムがえし」で相手をねむりにする。そのあとのポケモンチェックのコインが「うら」なら
        ねむりのまま（1 回で消えない）、「おもて」なら回復する（ふつうのねむり）。"""
        for side, asleep in ((TAILS, True), (HEADS, False)):
            with self.subTest(side=side):
                state, done = self.played(SING, HEADS, HEADS, after=(side,))
                event = self.check_record(state, done, "sleep")
                self.assertEqual((event["damage"], event["effects"]), (0, ("sleep",)))
                self.assertIn("special_condition", new_kinds(state, done))
                self.assertEqual(opponent_active(done).conditions.asleep, asleep)
                self.assertEqual(opponent_active(done).damage, 0)
                self.assertEqual(done.current_player, 1)  # 番は相手に移っている（ポケモンチェックのあと）
                audited(self, done)

    def test_received_confusion_is_given_and_lasts(self):
        """ベロリンガの「ちょうおんぱ」でこんらんを受けた。「オウムがえし」で相手をこんらんにする。番が終わってもこんらんのまま（1 回で消えない）。"""
        state, done = self.played(SUPERSONIC, HEADS)
        event = self.check_record(state, done, "confusion")
        self.assertEqual((event["damage"], event["effects"]), (0, ("confusion",)))
        self.assertTrue(opponent_active(done).conditions.confused)
        self.assertEqual(done.current_player, 1)
        audited(self, done)

    def test_received_damage_and_confusion_are_both_given(self):
        """ラプラスの「あやしいひかり」で 10 ダメージとこんらんを受けた。受けたダメージ（10）を与えてから、こんらんにする。"""
        state, done = self.played(CONFUSE_RAY, HEADS)
        event = self.check_record(state, done, "confusion")
        self.assertEqual(event["damage"], 10)
        kinds = new_kinds(state, done)
        self.assertLess(kinds.index("damage"), kinds.index("special_condition"))
        self.assertEqual(opponent_active(done).damage, 10)
        self.assertTrue(opponent_active(done).conditions.confused)
        audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        for opponent, sides, after in ((SING, (HEADS, HEADS), (TAILS,)), (SUPERSONIC, (HEADS,), ()), (CONFUSE_RAY, (HEADS,), ())):
            with self.subTest(opponent=opponent):
                results = {snap(apply_kernel(coins(received(TR31, opponent, *sides), *after), USE, preflight=mode)) for mode in PREFLIGHT_MODES}
                self.assertEqual(len(results), 1)


class AttackOnlyTest(unittest.TestCase):
    """OM2: ワザ以外で受けたものは与えず、相手のワザで受けたものだけを与える。"""

    def check_record(self, state, done):
        found = records(done, ONLY_ID)
        self.assertEqual(len(found), 1)
        record = found[0]
        self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (ONLY_ID, 1, OM2, OM2))
        self.assertEqual((record["player"], record["source"], record["pokemon_id"]), (0, ATTACK, state.players[0].active.pokemon_id))
        self.assertNotIn("element", record)

    def test_trainer_only_gives_nothing(self):
        """トレーナーで 10 ダメージを受けただけ（相手のワザを受けていない）: 与えるものはない。"""
        state = trainer_only(TR31)
        self.assertEqual(state.players[0].active.damage, 10)
        done = apply_kernel(state, USE)
        self.check_record(state, done)
        kinds = new_kinds(state, done)
        at = kinds.index("convention_applied")
        self.assertEqual(kinds[at:at + 2], ["convention_applied", "mirror_move_none"])
        self.assertNotIn("damage", kinds)
        self.assertEqual(opponent_active(done).damage, 0)
        audited(self, done)

    def test_trainer_and_attack_gives_only_the_attack(self):
        """トレーナーで 10、相手のワザ（まきつくベロ）で 10 を受けた（合わせて 20）: 与えるのは、ワザで受けた 10 だけ。"""
        state = received(TR31, TONGUE_WRAP, TAILS, digger=True)
        self.assertEqual(state.players[0].active.damage, 20)
        done = apply_kernel(state, USE)
        self.check_record(state, done)
        kinds = new_kinds(state, done)
        at = kinds.index("convention_applied")
        self.assertEqual(kinds[at:at + 2], ["convention_applied", "reflect_received"])
        self.assertEqual(done.log[len(state.log) + at + 1]["damage"], 10)
        self.assertEqual(opponent_active(done).damage, 10)
        audited(self, done)

    def test_both_conventions_apply_in_order(self):
        """トレーナーで 10、相手のワザ（ちょうおんぱ）でこんらんを受けた: OM2 の記録 → OM1 の記録 → こんらんを与える（ダメージは与えない）。"""
        state = received(TR31, SUPERSONIC, HEADS, digger=True)
        done = apply_kernel(state, USE)
        self.assertEqual([e["convention"] for e in records(done)], [ONLY_ID, ONCE_ID])
        kinds = new_kinds(state, done)
        at = kinds.index("convention_applied")
        self.assertEqual(kinds[at:at + 3], ["convention_applied", "convention_applied", "reflect_received"])
        self.assertEqual(opponent_active(done).damage, 0)
        self.assertTrue(opponent_active(done).conditions.confused)
        audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        for build in (lambda: trainer_only(TR31), lambda: received(TR31, TONGUE_WRAP, TAILS, digger=True), lambda: received(TR31, SUPERSONIC, HEADS, digger=True)):
            results = {snap(apply_kernel(build(), USE, preflight=mode)) for mode in PREFLIGHT_MODES}
            self.assertEqual(len(results), 1)


class BoundaryTest(unittest.TestCase):
    def test_scenes_that_never_stopped_have_the_same_log_as_the_previous_set(self):
        """境界: 止まらない場面（受けていない・ダメージだけ・ダメージとマヒ）は、1 つ前の集合（TR30）・既定の集合と同じログで、記録はない。"""
        for label, build in (("nothing", lambda key: healed(apply_kernel(before_opponent_turn(key, TONGUE_WRAP), EndTurn(1)))),
                             ("damage", lambda key: received(key, TONGUE_WRAP, TAILS)), ("paralysis", lambda key: received(key, TONGUE_WRAP, HEADS))):
            with self.subTest(label=label):
                logs = [[dict(e) for e in apply_kernel(build(key), USE).log] for key in (TR31, TR30, C.DEFAULT_SET)]
                self.assertEqual(logs[0], logs[1])
                self.assertEqual(logs[0], logs[2])
                self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])

    def test_paralysis_is_still_given(self):
        done = apply_kernel(received(TR31, TONGUE_WRAP, HEADS), USE)
        self.assertEqual(opponent_active(done).damage, 10)
        self.assertTrue(opponent_active(done).conditions.paralyzed)


class OtherStopsTest(unittest.TestCase):
    def test_poison_and_persistent_effects_still_stop(self):
        """どく（どくの量が受けた記録にない）・持続する効果（与える処理がない）は、この規約では続けない（TR31 でも OM1 で止める）。"""
        for opponent, sides in ((POISON_STING, (HEADS,)), (SAND_ATTACK, ())):
            for key in (TR31, C.DEFAULT_SET):
                with self.subTest(opponent=opponent, key=key):
                    stops(self, received(key, opponent, *sides), USE, OM1)

    def test_two_statuses_still_stop(self):
        """ねむり・こんらん・マヒのうち 2 つ以上を受けていた記録（与える順番が要る）は、TR31 でも OM1 で止める。隣: 1 つなら続ける。"""
        state = received(TR31, SUPERSONIC, HEADS)
        spearow = state.players[0].active
        for reached, stop in ((("confusion", "paralysis"), True), (("sleep", "confusion"), True), (("damage", "confusion"), False), (("confusion",), False)):
            with self.subTest(reached=reached):
                working = state.clone()
                target = working.players[0].active
                target.history = tuple(dataclasses.replace(r, reached=reached) if isinstance(r, AttackReceived) else r for r in spearow.history)
                if stop:
                    stops(self, working, USE, OM1)
                else:
                    self.assertEqual(len(records(apply_kernel(working, USE), ONCE_ID)), 1)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr31(self):
        for build, convention in ((lambda key: received(key, SUPERSONIC, HEADS), ONCE_ID), (lambda key: trainer_only(key), ONLY_ID)):
            game = A.HostedGame(build(TR31).clone())
            self.assertEqual(game.submit(USE, submitter=0).outcome, D.ACCEPTED)
            self.assertEqual(records(game.state, convention)[0]["source"], ATTACK)
            game = A.HostedGame(build(C.DEFAULT_SET).clone())
            before = snap(game.state)
            self.assertNotEqual(game.submit(USE, submitter=0).outcome, D.ACCEPTED)
            self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_record(self):
        done = apply_kernel(received(TR31, SUPERSONIC, HEADS, digger=True), USE)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(done)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR31))
        self.assertEqual(snap(report.state), snap(done))
        self.assertEqual(len(records(report.state)), 2)


class AuditTest(unittest.TestCase):
    def tampered(self, done, convention, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == convention)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    COMMON = (("extra_field", lambda log, i: log[i].update(target_owner=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
              ("bad_player", lambda log, i: log[i].update(player=2)), ("other_player", lambda log, i: log[i].update(player=1)),
              ("other_pokemon", lambda log, i: log[i].update(pokemon_id=99)), ("wrong_version", lambda log, i: log[i].update(version=2)),
              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
              ("power_key", lambda log, i: log[i].update(source=f"{SPEAROW}@power0")), ("other_attack", lambda log, i: log[i].update(source=f"{SPEAROW}#0")),
              ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack" and log[j]["turn"] == log[i]["turn"]]),
              ("twice", lambda log, i: log.insert(i, dict(log[i]))))

    def test_audit_accepts_the_reflect_once_record_and_detects_tampering(self):
        for opponent, sides, after in ((SING, (HEADS, HEADS), (TAILS,)), (SUPERSONIC, (HEADS,), ()), (CONFUSE_RAY, (HEADS,), ())):
            done = apply_kernel(coins(received(TR31, opponent, *sides), *after), USE)
            self.assertEqual(s2a_problems(done), [])
            for label, change in self.COMMON + (("missing_element", lambda log, i: log[i].pop("element")), ("poison", lambda log, i: log[i].update(element="poison")),
                                                ("other_element", lambda log, i: log[i].update(element="sleep" if log[i]["element"] == "confusion" else "confusion")),
                                                ("no_reflect", lambda log, i: log.pop(i + 1)),
                                                ("reflect_without_effect", lambda log, i: log[i + 1].update(effects=()))):
                with self.subTest(opponent=opponent, label=label):
                    self.assertNotEqual(s2a_problems(self.tampered(done, ONCE_ID, change)), [])

    def test_audit_accepts_the_attack_only_record_and_detects_tampering(self):
        for build in (lambda: trainer_only(TR31), lambda: received(TR31, TONGUE_WRAP, TAILS, digger=True), lambda: received(TR31, SUPERSONIC, HEADS, digger=True)):
            done = apply_kernel(build(), USE)
            self.assertEqual(s2a_problems(done), [])
            for label, change in self.COMMON + (("element", lambda log, i: log[i].update(element="sleep")), ("no_next", lambda log, i: log.pop(i + 1)),
                                                ("next_other_attack", lambda log, i: log[i + 1].update(effect=f"{SPEAROW}#0", source=f"{SPEAROW}#0"))):
                with self.subTest(label=label):
                    self.assertNotEqual(s2a_problems(self.tampered(done, ONLY_ID, change)), [])

    def test_strict_sets_do_not_accept_the_records(self):
        done = apply_kernel(received(TR31, SUPERSONIC, HEADS, digger=True), USE)
        done.conventions = C.registered_identity(TR30)
        self.assertNotEqual(s2a_problems(done), [])

    def test_records_are_public_and_the_same_for_everyone(self):
        done = apply_kernel(received(TR31, SUPERSONIC, HEADS, digger=True), USE)
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        common = {"kind", "turn", "convention", "version", "scene", "code"}
        self.assertEqual([set(e) - common for e in seen[0]], [set(ONLY_FIELDS), set(ONCE_FIELDS)])


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr31-v0.278.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr31-v0.278.json").read_text(encoding="utf-8"))
        self.assertEqual([(c["id"], c["version"], c["digest"]) for c in data["conventions"]],
                         [(key, 1, C.PINNED_CONVENTION_DIGESTS[(key, 1)]) for key in (ONCE_ID, ONLY_ID)])
        for entry in data["conventions"]:
            convention = C.CONVENTIONS[(entry["id"], 1)]
            self.assertEqual(tuple(entry["scenes"]), convention.scenes)
            self.assertEqual(entry["record_fields"], convention.content["record"])
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR31[0], 1, C.PINNED_SET_DIGESTS[TR31], len(C.SETS[TR31].members)))
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["given"] for s in data["scenes"]}, {"sleep", "confusion", "damage_and_confusion", "nothing", "attack_damage_only"})
        self.assertEqual({s["site"] for s in data["not_covered"]}, {"poison", "persistent_effect", "two_statuses"})
        for word in (ONCE_ID + "@1", ONLY_ID + "@1", "CS-KYUURA-PLAY-TR31@1", OM1, OM2, data["set"]["digest"], "2026-12-19", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for entry in data["conventions"]:
            self.assertIn(entry["digest"], doc)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.272.md"):
            self.assertIn("play-convention-tr31-v0.278.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
