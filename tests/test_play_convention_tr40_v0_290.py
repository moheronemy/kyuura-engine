"""v0.290（docs/play-convention-tr40-v0.290.md）: ワザを失敗させうるコイン（こんらん・相手のバトル場のベイビィポケモンのルール・p.309 の手順 4）のあるポケモンが、時点の決まらない
「はがしてすてる」・「はがして手札にもどす」ワザを使うとき、はがすのをワザの効果として扱う（コインでワザが失敗したら、はがさない。HC1）プレイ用の続行規約
PC-ENERGY-REMOVAL-AS-ATTACK-EFFECT@1（開発用の集合 CS-KYUURA-PLAY-TR40@1）。

利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F7 の案 A）。明示的に選んだ TR40 の集合だけで有効。プレイ用の取り決めで、公式の裁定ではない
（HC1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR39）は今のまま、コインの前に止まる（こんらん・手順 4・ベイビィ）
- TR40: こんらんの「うら」・手順 4 の「うら」・ベイビィのコインの「うら」でワザが失敗したら、はがさない（記録 1 回）。「おもて」なら、はがす要素をワザの効果として処理する（記録なし）
- 「はがしてすてる」（ミュウツーの「バリアー」）と「はがして手札にもどす」（ナツメのケーシィの「エネループ」）の両方
- 境界: コインのないとき・時点の決まっている要素（ゴースの「みちづれ」）は今までと同じログ。こんらんと手順 4 が重なると、TR39 と TR40 の記録が 1 回ずつ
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
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr34_v0_283 as T34
from tests import test_play_convention_tr39_v0_289 as T39
from tests import test_variable_coins_search_attachments_v0_113 as V113
from tests.helpers import BASE_GASTLY, FIGHTING, HITMONCHAN, MEWTWO, PSYCHIC, RATTATA, SABRINAS_ABRA, H, T, apply_kernel, build_test_state, with_coin_results
from tests.log_audit import s2a_problems
from tests.test_held_cards_v0_31 import mon
from tests.test_prize_order_hc1_fix_v0_139 import BARRIER, sand_attacked

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR40, TR39 = ("CS-KYUURA-PLAY-TR40", 1), ("CS-KYUURA-PLAY-TR39", 1)
CONV_ID = "PC-ENERGY-REMOVAL-AS-ATTACK-EFFECT"
TR39_CONV_ID = "PC-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN"
HC1 = "UNRESOLVED_DISCARD_ENERGY_TIMING"
STRICT_SETS = (C.DEFAULT_SET, TR39)
EXISTING_SET_DIGESTS = {**T39.EXISTING_SET_DIGESTS, TR39: "sha256:8ae741cc10625c9bb6d5b920980e468e18527c4658dfd1368c59e43b08f6bdcb"}
under, snap, audited = T11.under, T11.snap, T11.audited
FIELDS = ["player", "source", "pokemon_id"]
PICHU = "neo1-042"
ENERGY_LOOP = 0  # ナツメのケーシィの「エネループ」（「超」エネルギーカードを 1 枚はがして手札にもどす）
REMOVED = ("discard_energy", "return_energy_to_hand")


def confused(key, card=MEWTWO, energy=(PSYCHIC, PSYCHIC)):
    """7 番（プレイヤー 0 の番）。プレイヤー 0 のこんらんのポケモン。"""
    state = build_test_state([{"active": mon(card, energy, confusion=True), "bench": [RATTATA]},
                              {"active": mon(HITMONCHAN, (FIGHTING,)), "bench": [RATTATA]}], turn_number=7)
    return under(state, key)


def step4(key, card=MEWTWO, energy=(PSYCHIC, PSYCHIC), **extra):
    """9 番（プレイヤー 0 の番）。プレイヤー 0 のポケモンが、前の番にサンドの「すなかけ」を受けている（手順 4 のコイン）。"""
    return under(sand_attacked(mon(card, energy, **extra)), key)


def baby(key):
    """プレイヤー 0 のミュウツーが、相手のバトル場のピチュー（ベイビィポケモンのルールのコイン）にワザを使う。"""
    return under(V113.board(mon(MEWTWO, (PSYCHIC, PSYCHIC)), opponent=mon(PICHU)), key)


def attack(state, index, *sides, mode=None):
    kw = {} if mode is None else {"preflight": mode}
    return apply_kernel(with_coin_results(state.clone(), *sides), UseAttack(state.current_player, index), **kw)


def finish(state):
    """はがすカードを選ぶ決定が待っていれば、はじめの選べるもので答える。"""
    while state.decision is not None and state.decision.player == state.current_player and state.decision.kind in ("discard_energy", "return_energy"):
        d = state.decision
        state = apply_kernel(state, ResolveDecision(d.player, d.id, (d.options[0],)))
    return state


def records(done, conv=CONV_ID):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == conv]


def removed(state, done):
    return [e for e in done.log[len(state.log):] if e["kind"] in REMOVED]


class RegistrationTest(unittest.TestCase):
    def test_tr40_set_members_and_digests(self):
        spec = C.SETS[TR40]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        self.assertEqual(len(C.SETS[TR39].members), 58)
        self.assertEqual(spec.members, C.SETS[TR39].members + ((CONV_ID, 1),))
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR40])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (HC1,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-20", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if HC1 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr40(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(confused(key), HC1), key)
        found = C.continuation_for(confused(TR40), HC1)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), HC1, HC1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_stop_before_the_coin(self):
        for key in STRICT_SETS:
            for label, state, index in (("confused", confused(key), BARRIER), ("step4", step4(key), BARRIER), ("baby", baby(key), BARRIER),
                                        ("energy_loop", step4(key, SABRINAS_ABRA, (PSYCHIC,)), ENERGY_LOOP)):
                for mode in (None,) + tuple(PREFLIGHT_MODES):
                    with self.subTest(key=key, label=label, mode=mode):
                        T34.stops(self, state, UseAttack(0, index), HC1, mode)


class AppliesTest(unittest.TestCase):
    def assert_failed_without_removal(self, state, done, failure):
        [record] = records(done)
        attacker = state.players[0].active
        self.assertEqual({k: record[k] for k in FIELDS}, {"player": 0, "source": record["source"], "pokemon_id": attacker.pokemon_id})
        self.assertEqual(removed(state, done), [])
        new = done.log[len(state.log):]
        self.assertIn(failure, [(e["kind"], e.get("reason") or e.get("succeeded")) for e in new[:new.index(record)]])
        self.assertEqual(done.current_player, 1)  # ワザは使ったことになり、番は終わる
        audited(self, done)

    def test_confused_tails_keeps_the_energy(self):
        """こんらんの「うら」: 自分にこんらんのダメージ。はがさない。記録はこんらんのダメージのあとに 1 回。どの先読みの方法でも同じ。"""
        results = []
        for mode in (None,) + tuple(PREFLIGHT_MODES):
            state = confused(TR40)
            done = attack(state, BARRIER, T, mode=mode)
            self.assert_failed_without_removal(state, done, ("confusion_check", False))
            self.assertEqual(len(done.players[0].active.energy), 2)
            [hurt] = [e for e in done.log[len(state.log):] if e["kind"] == "confusion_damage"]
            self.assertEqual(done.players[0].active.damage, state.players[0].active.damage + hurt["amount"])  # ミュウツーは弱点（超）で 40
            self.assertEqual(done.log[done.log.index(records(done)[0]) - 1]["kind"], "confusion_damage")
            results.append(snap(done))
        self.assertEqual(len(set(results)), 1)

    def test_confused_heads_removes_as_an_effect(self):
        """こんらんの「おもて」: はがす要素をワザの効果として処理する（こんらんのコインのあとに 1 枚トラッシュ）。記録はない。"""
        state = confused(TR40)
        done = finish(attack(state, BARRIER, H))
        kinds = [e["kind"] for e in done.log[len(state.log):]]
        self.assertLess(kinds.index("confusion_check"), kinds.index("discard_energy"))
        self.assertEqual(len(done.players[0].discard) - len(state.players[0].discard), 1)
        self.assertEqual(records(done), [])
        audited(self, done)

    def test_step4_tails_keeps_the_energy(self):
        for label, card, energy, index in (("discard", MEWTWO, (PSYCHIC, PSYCHIC), BARRIER), ("return_to_hand", SABRINAS_ABRA, (PSYCHIC,), ENERGY_LOOP)):
            with self.subTest(label=label):
                state = step4(TR40, card, energy)
                done = attack(state, index, T)
                self.assert_failed_without_removal(state, done, ("attack_failed", "attack_check"))
                self.assertEqual(len(done.players[0].active.energy), len(energy))
                self.assertEqual(len(done.players[0].hand), len(state.players[0].hand))
                self.assertEqual(done.log[done.log.index(records(done)[0]) - 1]["kind"], "attack_failed")

    def test_step4_heads_removes_as_an_effect(self):
        for label, card, energy, index, kind in (("discard", MEWTWO, (PSYCHIC, PSYCHIC), BARRIER, "discard_energy"),
                                                  ("return_to_hand", SABRINAS_ABRA, (PSYCHIC,), ENERGY_LOOP, "return_energy_to_hand")):
            with self.subTest(label=label):
                state = step4(TR40, card, energy)
                done = finish(attack(state, index, H))
                kinds = [e["kind"] for e in done.log[len(state.log):]]
                self.assertLess(kinds.index("attack_check"), kinds.index(kind))
                self.assertEqual(len(done.players[0].active.energy), len(energy) - 1)
                self.assertEqual(records(done), [])
                audited(self, done)

    def test_baby_rule_tails_keeps_the_energy(self):
        state = baby(TR40)
        done = attack(state, BARRIER, T)
        self.assert_failed_without_removal(state, done, ("attack_failed", "baby_rule"))
        self.assertEqual(len(done.players[0].active.energy), 2)
        done = finish(attack(state, BARRIER, H))
        self.assertEqual(len(done.players[0].active.energy), 1)
        self.assertEqual(records(done), [])
        audited(self, done)

    def test_confused_with_a_step4_coin_writes_both_records(self):
        """こんらんで手順 4 のコインもあるとき: 手順 4 の「うら」でワザは失敗し（TR39: こんらんのコインは投げない）、はがさない（TR40）。記録は TR39・TR40 の順に 1 回ずつ。"""
        state = step4(TR40, confusion=True)
        done = attack(state, BARRIER, T)
        new = [e for e in done.log[len(state.log):] if e["kind"] in ("attack_failed", "convention_applied", "coin_flip")]
        self.assertEqual([(e["kind"], e.get("convention") or e.get("source") or e.get("reason")) for e in new],
                         [("coin_flip", "attack_check"), ("attack_failed", "attack_check"), ("convention_applied", TR39_CONV_ID), ("convention_applied", CONV_ID)])
        self.assertEqual(removed(state, done), [])
        audited(self, done)
        T34.stops(self, step4(TR39, confusion=True), UseAttack(0, BARRIER), HC1)


class BoundaryTest(unittest.TestCase):
    def test_without_a_coin_is_the_same_as_the_previous_set(self):
        for sides in ((H,) * 3,):
            logs = []
            for key in (TR40, TR39, C.DEFAULT_SET):
                state = under(build_test_state([{"active": mon(MEWTWO, (PSYCHIC, PSYCHIC)), "bench": [RATTATA]},
                                                {"active": mon(HITMONCHAN, (FIGHTING,)), "bench": [RATTATA]}], turn_number=7), key)
                logs.append([dict(e) for e in finish(attack(state, BARRIER, *sides)).log])
            self.assertEqual(logs[0], logs[1])
            self.assertEqual(logs[0], logs[2])
            self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])

    def test_effect_timing_attack_is_the_same_as_the_previous_set(self):
        """時点の決まっている要素（v0.240 のゴースの「みちづれ」）は、こんらんの「うら」でも規約の記録を書かない。"""
        logs = [[dict(e) for e in attack(confused(key, BASE_GASTLY), 1, T).log] for key in (TR40, TR39)]
        self.assertEqual(logs[0], logs[1])
        self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr40(self):
        game = A.HostedGame(with_coin_results(confused(TR40).clone(), T))
        self.assertEqual(game.submit(UseAttack(0, BARRIER), submitter=0).outcome, D.ACCEPTED)
        game = A.HostedGame(confused(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, BARRIER), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set(self):
        state = step4(TR40)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR40))
        self.assertEqual(snap(attack(report.state, BARRIER, T)), snap(attack(state, BARRIER, T)))


class AuditTest(unittest.TestCase):
    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for label, done in (("step4", attack(step4(TR40), BARRIER, T)), ("confused", attack(confused(TR40), BARRIER, T))):
            self.assertEqual(s2a_problems(done), [], label)
            source = records(done)[0]["source"]
            pid = records(done)[0]["pokemon_id"]
            discard = {"kind": "discard_energy", "turn": done.log[-1]["turn"], "player": 0, "pokemon_id": pid, "effect": source}
            failure = next(j for j, e in enumerate(done.log) if e["kind"] in ("attack_failed", "confusion_check") and e.get("pokemon_id") == pid
                           and e.get("turn") == records(done)[0]["turn"])
            for name, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_id", lambda log, i: log[i].pop("pokemon_id")),
                                 ("bad_id", lambda log, i: log[i].update(pokemon_id="3")), ("bad_player", lambda log, i: log[i].update(player=2)),
                                 ("other_player", lambda log, i: log[i].update(player=1)), ("other_source", lambda log, i: log[i].update(source=f"{MEWTWO}#0")),
                                 ("other_pokemon", lambda log, i: log[i].update(pokemon_id=pid + 1)),
                                 ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_SHIFT_COLOR_DURATION", code="UNRESOLVED_SHIFT_COLOR_DURATION")),
                                 ("wrong_version", lambda log, i: log[i].update(version=2)),
                                 ("no_failure", lambda log, i: log.pop(failure)),
                                 ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                                 ("discard_after", lambda log, i: log.insert(i + 1, dict(discard))),
                                 ("discard_before", lambda log, i: log.insert(i, dict(discard))),
                                 ("twice", lambda log, i: log.insert(i, dict(log[i])))):
                with self.subTest(label=label, name=name):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = attack(step4(TR40), BARRIER, T)
        done.conventions = C.registered_identity(TR39)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = attack(step4(TR40), BARRIER, T)
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr40-v0.290.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr40-v0.290.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR40[0], 1, C.PINNED_SET_DIGESTS[TR40], len(C.SETS[TR40].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR40@1", HC1, data["convention"]["digest"], data["set"]["digest"], "2026-12-20", "公式の裁定でも"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr40-v0.290.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
