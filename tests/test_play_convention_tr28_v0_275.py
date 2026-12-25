"""v0.275（docs/play-convention-tr28-v0.275.md）: ［へんしん］のメタモンのワザの説明が、ついている「○」エネルギー（カード）を数える・トラッシュするとき（TE1）の
プレイ用の続行規約 PC-TRANSFORM-ENERGY-ANY-COLOR@1（開発用の集合 CS-KYUURA-PLAY-TR28@1）。

利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E5 の案 A: 数える・トラッシュするときも、どの色としても扱う。範囲は監査の対局で止まった箇所だけ）。
明示的に選んだ TR28 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（TE1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR27）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR28: 止めずに進み、ついている基本エネルギーカードをすべてその色として数える（追加のダメージ）・選べるものにする（トラッシュ）。記録は 1 つのワザの 1 つの要素に 1 回
- 境界: 読み方が 1 つ（すべてその色）なら、1 つ前の集合と同じログ（記録なし）
- この規約で続けない場面（特殊エネルギーがついている・TE1 のほかの要素）は TR28 でも止まる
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
from tests import test_play_convention_tr27_v0_274 as T27
from tests.helpers import apply_kernel, build_test_state, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR28, TR27 = ("CS-KYUURA-PLAY-TR28", 1), ("CS-KYUURA-PLAY-TR27", 1)
CONV_ID = "PC-TRANSFORM-ENERGY-ANY-COLOR"
TE1 = "UNRESOLVED_TRANSFORM_ENERGY_COUNT"
STRICT_SETS = (C.DEFAULT_SET, TR27)
EXISTING_SET_DIGESTS = {**T27.EXISTING_SET_DIGESTS, TR27: "sha256:70f07264eb90f58265ab4c2e8b962162b86c7cb6d6732babae5a905cb8df8816"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
FIELDS = ["player", "source", "pokemon_id", "target_owner", "element", "energy_type"]
TURN = 7
QWILFISH_NEO2 = "neo2-035"  # ハリーセン（とげとげMAX: 自分についている「水」エネルギーの数ぶんコインを投げる。TE1 のほかの要素）

# 場面（名前 → 相手の対戦ポケモン（メタモンが同じカードになる）・メタモンについているエネルギー・ワザの位置・要素の種類・聞く色）
SCENES = {
    "water_gun": ({"card": H.LAPRAS}, [H.FIRE] * 3, 0, "extra_energy_damage", "water"),  # ラプラスのみずでっぽう（水）10+: 多い「水」エネルギー 1 個につき 10（2 個まで）
    "ember": ({"card": H.CHARMANDER}, [H.WATER, H.GRASS], 1, "discard_own_energy", "fire"),  # ヒトカゲのひのこ: 「炎」エネルギーカードを 1 枚トラッシュ
    "flamethrower": ({"card": H.CHARMELEON, "evolved_from": [H.CHARMANDER]}, [H.WATER, H.GRASS, H.FIRE], 1, "discard_own_energy", "fire"),  # リザードのかえんほうしゃ
}


# ---------------------------------------------------------------- 盤面


def board(name, key, *, energy=None, target=None):
    opponent, mine, _, _, _ = SCENES[name]
    state = build_test_state([{"active": {"card": H.DITTO, "energy": list(mine if energy is None else energy)}, "bench": [H.RATTATA]},
                              {"active": dict(opponent if target is None else target), "bench": [H.RATTATA]}], turn_number=TURN)
    return under(with_coin_results(state, *[H.H] * 6), key)


def use(name):
    return UseAttack(0, SCENES[name][2])


def source(name):
    return f"{SCENES[name][0]['card']}#{SCENES[name][2]}"


def finish(state, pick=-1):
    """決定（トラッシュするカード）を、選べるものの ``pick`` 番目で答えて進める。"""
    while state.decision is not None:
        d = state.decision
        state = apply_kernel(state, ResolveDecision(d.player, d.id, (d.options[pick],)))
    return state


def played(name, key=TR28, **kw):
    state = board(name, key, **kw)
    return state, finish(apply_kernel(state, use(name)))


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


def stops(test, state, command, code, mode=None):
    before = snap(state)
    with test.assertRaises(UnsupportedError) as raised:
        apply_kernel(state, command) if mode is None else apply_kernel(state, command, preflight=mode)
    test.assertEqual(raised.exception.code, code)
    test.assertEqual(snap(state), before)


class RegistrationTest(unittest.TestCase):
    def test_tr28_set_members_and_digests(self):
        spec = C.SETS[TR28]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr27 = C.SETS[TR27]
        self.assertEqual(len(tr27.members), 45)
        self.assertEqual(spec.members, tr27.members + ((CONV_ID, 1),))  # TR27@1 の 45 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR28])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (TE1,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-19", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if TE1 in c.scenes], [(CONV_ID, 1), ("PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED", 1), ("PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS", 1), ("PC-TRANSFORM-ENERGY-ANY-COLOR-COINS", 1), ("PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD", 1), ("PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED", 1), ("PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS", 1)])  # v0.330: TR51 で入れかえる規約（同じ集合には置けない）

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr28(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(board("ember", key), TE1), key)
        found = C.continuation_for(board("ember", TR28), TE1)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), TE1, TE1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_in_every_scene_and_mode(self):
        for key in STRICT_SETS:
            for name in SCENES:
                with self.subTest(key=key, name=name):
                    stops(self, board(name, key), use(name), TE1)
                    for mode in PREFLIGHT_MODES:
                        stops(self, board(name, key), use(name), TE1, mode)


class AppliesTest(unittest.TestCase):
    def test_every_scene_continues_with_one_record(self):
        """2 つの要素で、止めずに進む。記録は 1 つのワザの 1 つの要素に 1 回（選べるものを何度求めても・決定をまたいでも）。"""
        for name, (_, _, _, element, color) in SCENES.items():
            with self.subTest(name=name):
                state, done = played(name)
                ditto = state.players[0].active.pokemon_id
                found = records(done)
                self.assertEqual(len(found), 1)
                record = found[0]
                self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, TE1, TE1))
                self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["target_owner"], record["element"], record["energy_type"]),
                                 (0, source(name), ditto, 0, element, color))
                self.assertEqual(new_kinds(state, done)[:2], ["attack", "convention_applied"])
                audited(self, done)

    def test_extra_damage_counts_every_attached_energy(self):
        """みずでっぽう（水）10+: ついているエネルギー（炎）をすべて「水」として数える。必要なエネルギーより多い 1 個につき 10（2 個まで）。"""
        for count, damage in ((1, 10), (2, 20), (3, 30), (4, 30)):
            with self.subTest(count=count):
                state, done = played("water_gun", energy=[H.FIRE] * count)
                self.assertEqual(done.find_pokemon(state.players[1].active.pokemon_id)[1].damage, damage)
                self.assertEqual(len(records(done)), 1)
        state, done = played("water_gun", energy=[H.WATER, H.FIRE])  # 「水」と「炎」がまざる: 2 個とも「水」
        self.assertEqual(done.find_pokemon(state.players[1].active.pokemon_id)[1].damage, 20)

    def test_discard_offers_every_attached_energy_card(self):
        """ひのこ・かえんほうしゃ: トラッシュする「炎」エネルギーカードに、ついているエネルギーカードのどれでも選べる（決定の選べるものは、ついている順のすべて）。"""
        for name in ("ember", "flamethrower"):
            for pick in (0, -1):
                with self.subTest(name=name, pick=pick):
                    state = board(name, TR28)
                    ditto = state.players[0].active
                    waiting = apply_kernel(state, use(name))
                    self.assertEqual(waiting.decision.options, tuple(ditto.energy))
                    self.assertEqual((waiting.decision.min_choices, waiting.decision.max_choices), (1, 1))
                    done = finish(waiting, pick)
                    discarded = [e["energy"] for e in done.log if e["kind"] == "discard_energy"]
                    self.assertEqual(discarded, [ditto.energy[pick]])
                    self.assertGreater(done.find_pokemon(state.players[1].active.pokemon_id)[1].damage, 0)
                    self.assertEqual(len(records(done)), 1)
                    audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        for name in SCENES:
            with self.subTest(name=name):
                results = {snap(finish(apply_kernel(board(name, TR28), use(name), preflight=mode))) for mode in PREFLIGHT_MODES}
                self.assertEqual(len(results), 1)


class BoundaryTest(unittest.TestCase):
    def test_single_reading_is_the_same_as_the_previous_set(self):
        """境界: ついているエネルギーがすべてその色（読み方が 1 つ。止まらない場面）なら、1 つ前の集合（TR27）・既定の集合と同じログで、記録はない。"""
        for name, energy in (("water_gun", [H.WATER] * 3), ("ember", [H.FIRE] * 2), ("flamethrower", [H.FIRE] * 3)):
            with self.subTest(name=name):
                logs = [[dict(e) for e in played(name, key, energy=energy)[1].log] for key in (TR28, TR27, C.DEFAULT_SET)]
                self.assertEqual(logs[0], logs[1])
                self.assertEqual(logs[0], logs[2])
                self.assertFalse(records(played(name, TR28, energy=energy)[1]))


class OtherStopsTest(unittest.TestCase):
    def test_special_energy_still_stops(self):
        """特殊エネルギー（無色2個エネルギー）がついているときは、この規約では続けない（どの色としても使えるかは TE2 の問い。TR28 でも TE1 で止める）。"""
        for name, energy in (("water_gun", [H.FIRE, H.DOUBLE_COLORLESS_ENERGY]), ("ember", [H.WATER, H.DOUBLE_COLORLESS_ENERGY])):
            for key in (TR28, C.DEFAULT_SET):
                with self.subTest(name=name, key=key):
                    stops(self, board(name, key, energy=energy), use(name), TE1)

    def test_other_elements_still_stop(self):
        """TE1 のほかの要素（監査の対局で止まっていない。ついている「水」エネルギーの数ぶんコインを投げる）は、TR28 でも止める。"""
        for key in (TR28, C.DEFAULT_SET):
            with self.subTest(key=key):
                stops(self, board("water_gun", key, energy=[H.FIRE] * 4, target={"card": QWILFISH_NEO2}), UseAttack(0, 1), TE1)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr28(self):
        game = A.HostedGame(board("water_gun", TR28).clone())
        self.assertEqual(game.submit(use("water_gun"), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(records(game.state)[0]["source"], source("water_gun"))
        game = A.HostedGame(board("water_gun", C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(use("water_gun"), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_in_the_middle_of_the_decision_keeps_the_result(self):
        """トラッシュの決定を待っている状態を保存して復元しても、同じ結果になる（記録は 1 つのまま）。"""
        waiting = apply_kernel(board("ember", TR28), use("ember"))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(waiting)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR28))
        done = finish(report.state)
        self.assertEqual(snap(done), snap(finish(waiting)))
        self.assertEqual(len(records(done)), 1)


class AuditTest(unittest.TestCase):
    def done(self, name="ember"):
        return played(name)[1]

    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for name in SCENES:
            done = self.done(name)
            self.assertEqual(s2a_problems(done), [])
            card = SCENES[name][0]["card"]
            for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                                  ("missing_owner", lambda log, i: log[i].pop("target_owner")), ("other_owner", lambda log, i: log[i].update(target_owner=1)),
                                  ("missing_element", lambda log, i: log[i].pop("element")), ("bad_element", lambda log, i: log[i].update(element="status")),
                                  ("missing_color", lambda log, i: log[i].pop("energy_type")), ("bad_color", lambda log, i: log[i].update(energy_type="colorless")),
                                  ("bad_player", lambda log, i: log[i].update(player=2)), ("other_user", lambda log, i: log[i].update(player=1)),
                                  ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                                  ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source=card)),
                                  ("other_attack", lambda log, i: log[i].update(source=f"{card}#7")),
                                  ("no_declaration", lambda log, i: log.pop(i - 1)),
                                  ("twice", lambda log, i: log.insert(i, dict(log[i])))):
                with self.subTest(name=name, label=label):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR27)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr28-v0.275.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr28-v0.275.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR28[0], 1, C.PINNED_SET_DIGESTS[TR28], len(C.SETS[TR28].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["element"] for s in data["scenes"]}, {"extra_energy_damage", "discard_own_energy"})
        self.assertEqual({s["site"] for s in data["not_covered"]}, {"special_energy_attached", "other_elements", "super_transform", "color_list"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR28@1", TE1, data["convention"]["digest"], data["set"]["digest"], "2026-12-19", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.272.md"):
            self.assertIn("play-convention-tr28-v0.275.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
