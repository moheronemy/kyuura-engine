"""v0.268（docs/play-convention-tr21-v0.268.md）: 効果を受けない相手の対戦ポケモンへの効果だけを決める、その要素のコイン（HC3）のプレイ用の続行規約
PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR21@1）。

利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: コインは説明どおり投げ、結果は使わない）。明示的に選んだ TR21 の集合だけで
有効。プレイ用の取り決めで、史実の裁定の確定ではない（HC3 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く。守りは［ニュートラルシールド］のミュウ。進化ポケモンのワザのダメージも効果も受けない）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR20）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR21: この要素のコインの前の確かめ（特殊状態・にげるの禁止・ついているカードを手札にもどす効果）で、コインを 1 回投げ、「おもて」でも効果は無効のまま
- 当てない箇所（ワザ全体のコインの前の確かめ）は TR21 でも止まる。守りのない相手・今までも投げていた［バリアー］の相手では、規約の記録がなく、既定の集合と同じログ
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import test_light_pulse_last_hc3_v0_238 as V
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr20_v0_267 as T20
from tests.helpers import apply_kernel
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR21, TR20 = ("CS-KYUURA-PLAY-TR21", 1), ("CS-KYUURA-PLAY-TR20", 1)
CONV_ID = "PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED"
HC3 = V.HC3
STRICT_SETS = (C.DEFAULT_SET, TR20)
EXISTING_SET_DIGESTS = {**T20.EXISTING_SET_DIGESTS, TR20: "sha256:459117a9c1be9541831cb02244d5c31936db64ff355c0568a3f80e7f91d4f90a"}
under, snap, audited = T11.under, T11.snap, T11.audited
H, T = V.H, V.T
G = "PMCG1-097"  # 草エネルギー

# 進化ポケモンのワザ（この要素のコイン 1 枚が、相手の対戦ポケモンへの効果だけを決める）。(盤面の指定, ワザの位置), 「おもて」で無効になる要素, ダメージの要素があるか
SUPERSONIC = (({"card": "PMCG2-008", "energy": [G], "evolved_from": "PMCG2-001"}, 0), "confusion", False)  # ニドリーナの「ちょうおんぱ」
POISONPOWDER = (({"card": "PMCG2-011", "energy": [G], "evolved_from": "PMCG2-005"}, 0), "poison", True)  # ウツドンの「どくのこな」
ACID = (({"card": "PMCG2-016", "energy": [G, G], "evolved_from": ["PMCG2-005", "PMCG2-011"]}, 1), "retreat_lock", True)  # ウツボットの「ようかいえき」
TWISTER = (V.TWISTER, "attached_return", True)  # ピジョンの「ツイスター」
SCENES = {"status_only": SUPERSONIC, "damage_then_status": POISONPOWDER, "retreat_lock": ACID, "attached_return": TWISTER}


def board(scene, key, coin=H, kind="neutral"):
    return under(V.board(SCENES[scene][0], kind, coins=(coin,)), key)


def source_of(scene):
    spec, index = SCENES[scene][0]
    return f"{spec['card']}#{index}"


def use(scene, state, mode=None):
    index = SCENES[scene][0][1]
    return apply_kernel(state, UseAttack(0, index)) if mode is None else apply_kernel(state, UseAttack(0, index), preflight=mode)


def events(before, after):
    return [dict(e) for e in after.log[len(before.log):]]


def records(before, after):
    return [e for e in events(before, after) if e["kind"] == "convention_applied"]


class RegistrationTest(unittest.TestCase):
    def test_tr21_set_members_and_digests(self):
        spec = C.SETS[TR21]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr20 = C.SETS[TR20]
        self.assertEqual(len(tr20.members), 39)
        self.assertEqual(spec.members, tr20.members + ((CONV_ID, 1),))  # TR20@1 の 39 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR21])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (HC3,))
        self.assertEqual(convention.content["record"], ["player", "source", "target_owner", "pokemon_id"])
        self.assertIn("2026-12-18", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if HC3 in c.scenes], [(CONV_ID, 1), ("PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED", 1), ("PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED", 1), ("PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED", 1), ("PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT", 1), ("PC-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED", 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr21(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(board("status_only", key), HC3), key)
        found = C.continuation_for(board("status_only", TR21), HC3)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), HC3, HC3))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_before_the_declaration(self):
        for key in STRICT_SETS:
            for scene in SCENES:
                with self.subTest(key=key, scene=scene):
                    state = board(scene, key)
                    before = snap(state)
                    for mode in PREFLIGHT_MODES:
                        self.assertEqual(V.code_of(self, lambda: use(scene, state, mode=mode)), HC3)
                    self.assertEqual(snap(state), before)


class FlippedTest(unittest.TestCase):
    def test_coin_is_flipped_once_and_the_effect_stays_prevented(self):
        for scene, (_, element, has_damage) in SCENES.items():
            for coin in (H, T):
                with self.subTest(scene=scene, coin=coin):
                    state = board(scene, TR21, coin)
                    guard = state.players[1].active
                    done = use(scene, state)
                    ev = events(state, done)
                    (record,) = records(state, done)
                    self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, HC3, HC3))
                    self.assertEqual((record["player"], record["source"], record["target_owner"], record["pokemon_id"]), (0, source_of(scene), 1, guard.pokemon_id))
                    self.assertEqual(V.coins(ev), ["heads" if coin is H else "tails"])  # 説明どおり 1 回
                    at = next(i for i, e in enumerate(ev) if e["kind"] == "convention_applied")
                    self.assertEqual(ev[at + 1]["kind"], "coin_flip")  # 記録のすぐあとにコイン
                    self.assertEqual(V.prevented(ev), [(guard.pokemon_id, element)] if coin is H else [])
                    self.assertEqual(len(V.kinds(ev, "damage_prevented")), 1 if has_damage else 0)
                    self.assertEqual(V.kinds(ev, "damage", "special_condition", "persistent_effect_added", "attached_cards_to_hand"), [])
                    after = done.players[1].active  # 守られたポケモンは変わらない
                    self.assertEqual((after.pokemon_id, after.damage, after.energy, after.conditions, after.persistent_effects),
                                     (guard.pokemon_id, guard.damage, guard.energy, guard.conditions, guard.persistent_effects))
                    self.assertEqual((done.current_player, done.decision), (1, None))
                    audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        for scene in SCENES:
            for coin in (H, T):
                with self.subTest(scene=scene, coin=coin):
                    self.assertEqual(len({snap(use(scene, board(scene, TR21, coin), mode=mode)) for mode in PREFLIGHT_MODES}), 1)


class BoundaryTest(unittest.TestCase):
    def test_whole_attack_coin_still_stops(self):
        """ワザ全体のコインの前の確かめ（``void_coin_question``）で止める箇所は、この規約を当てない。TR21 でも今までどおり止まる。"""
        for spec in (V.CALL_OF_THE_NIGHT, V.ENERGY_CYCLE, V.TUSK_TOSS):
            with self.subTest(card=spec[0]["card"]):
                state = under(V.board(spec, "neutral", coins=(H, H)), TR21)
                before = snap(state)
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(V.code_of(self, lambda: apply_kernel(state, UseAttack(0, spec[1]), preflight=mode)), HC3)
                self.assertEqual(snap(state), before)

    def test_same_log_as_the_default_set_without_the_stop(self):
        """守りのない相手・今までも止めずに投げていた［バリアー］の相手では、規約の記録がなく、既定の集合と同じログ。"""
        for scene in SCENES:
            for kind in ("none", "barrier"):
                for coin in (H, T):
                    with self.subTest(scene=scene, kind=kind, coin=coin):
                        logs = []
                        for key in (TR21, C.DEFAULT_SET):
                            state = board(scene, key, coin, kind=kind)
                            done, _ = V.settle(use(scene, state), apply_kernel)
                            self.assertEqual(records(state, done), [])
                            logs.append([dict(e) for e in done.log])
                        self.assertEqual(logs[0], logs[1])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr21(self):
        game = A.HostedGame(board("retreat_lock", TR21).clone())
        self.assertEqual(game.submit(UseAttack(0, 1), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual([e["source"] for e in game.state.log if e["kind"] == "convention_applied"], [source_of("retreat_lock")])
        game = A.HostedGame(board("retreat_lock", C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 1), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        state = board("damage_then_status", TR21)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR21))
        self.assertEqual(snap(use("damage_then_status", report.state)), snap(use("damage_then_status", state)))


class AuditTest(unittest.TestCase):
    def done(self, coin=H):
        return use("damage_then_status", board("damage_then_status", TR21, coin))

    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for coin in (H, T):
            self.assertEqual(s2a_problems(self.done(coin)), [])
        done = self.done()
        pid = next(e for e in done.log if e["kind"] == "convention_applied")["pokemon_id"]

        def poisoned(log, i):
            log.insert(i + 3, {**log[i + 2], "kind": "special_condition", "condition": "poison"})

        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("bad_pokemon", lambda log, i: log[i].update(pokemon_id=str(pid))), ("bad_player", lambda log, i: log[i].update(player=2)),
                              ("same_side", lambda log, i: log[i].update(target_owner=0)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source="PMCG2-011")),
                              ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                              ("no_coin", lambda log, i: log.pop(i + 1)), ("two_coins", lambda log, i: log[i + 1].update(count=2)),
                              ("other_coin", lambda log, i: log[i + 1].update(player=1)),
                              ("prevented_on_tails", lambda log, i: log[i + 1].update(result="tails")),
                              ("other_pokemon_prevented", lambda log, i: log[i + 2].update(pokemon_id=pid + 1)),
                              ("effect_applied", poisoned)):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR20)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "source", "target_owner", "pokemon_id"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr21-v0.268.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr21-v0.268.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR21[0], 1, C.PINNED_SET_DIGESTS[TR21], len(C.SETS[TR21].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertEqual(data["decision"]["date"], "2026-12-18")
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["scene"] for s in data["scenes"]}, set(SCENES) | {"whole_attack_coin", "no_guard"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR21@1", HC3, data["convention"]["digest"], data["set"]["digest"], "2026-12-18", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.266.md"):
            self.assertIn("play-convention-tr21-v0.268.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
