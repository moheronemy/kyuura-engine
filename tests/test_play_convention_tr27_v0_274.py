"""v0.274（docs/play-convention-tr27-v0.274.md）: 説明が「ダメージを与えた後、…」の効果で、そのダメージの要素がダメージを与えなかったとき（Z23）の
プレイ用の続行規約 PC-EFFECT-AFTER-NO-DAMAGE-APPLIES@1（開発用の集合 CS-KYUURA-PLAY-TR27@1）。

利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E3 の案 A: ダメージを与えなくても、あとの効果は与える）。明示的に選んだ TR27 の集合だけで有効。
プレイ用の取り決めで、史実の裁定の確定ではない（Z23 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR26）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR27: 止めずに進み、あとの効果を与える（4 つの要素: 特殊状態・相手の入れ替え・自分の入れ替え・自分を山札にもどす。ダメージを与えなかった理由 3 つ）
- 境界: ダメージを与えたときは、既定の集合と同じログ（記録なし）。あとの効果の要素のほかの確かめ（コイン・控えがいない）は変えない
- この規約で続けない場面（受けるポケモンがうらのカードで、おもてにしてトラッシュした。Z23-d）は TR27 でも止まる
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
from kyuura_engine import effects as E
from kyuura_engine import snapshot as S
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as P
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr26_v0_273 as T26
from tests.helpers import apply_kernel, build_test_state, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR27, TR26 = ("CS-KYUURA-PLAY-TR27", 1), ("CS-KYUURA-PLAY-TR26", 1)
CONV_ID = "PC-EFFECT-AFTER-NO-DAMAGE-APPLIES"
Z23 = "UNRESOLVED_EFFECT_AFTER_NO_DAMAGE"
STRICT_SETS = (C.DEFAULT_SET, TR26)
EXISTING_SET_DIGESTS = {**T26.EXISTING_SET_DIGESTS, TR26: "sha256:48cac340d2a2b38716d64c38c18e5d25792dc4f9e3fd86b4000ef26b9847f2b2"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
FIELDS = ["player", "source", "pokemon_id", "target_owner", "element"]
TURN = 7
BROCKS_RHYHORN_GD, ERIKAS_GLOOM_GD = "GD1-012", "GD4-003"  # タケシのサイホーン（つのでなげる）・エリカのクサイハナ（ゆめみのまい）

# 「ダメージを与えた後、…」のワザ（名前 → ワザを使うポケモン・ワザの位置・あとの効果の種類）
SNORLAX = {"card": H.ROCKETS_SNORLAX, "energy": [H.FIRE] * 3}  # たおれこむ: 自分を「ねむり」
ATTACKS = {
    "tumble": (SNORLAX, 0, ["sleep"]),
    "cloud_gas": ({"card": H.KOGAS_KOFFING, "energy": [H.GRASS, H.GRASS]}, 1, ["return_in_play_to_deck"]),  # くもがくれガス: 「おもて」なら自分を山札にもどす
    "teleport_blast": ({"card": H.DARK_ALAKAZAM, "evolved_from": [H.ABRA, H.DARK_KADABRA], "energy": [H.PSYCHIC] * 3}, 0, ["self_switch"]),  # のぞむなら自分の控えと入れ替える
    "horn_toss": ({"card": BROCKS_RHYHORN_GD, "energy": [H.FIRE, H.FIRE]}, 0, ["forced_switch"]),  # つのでなげる: 相手の対戦ポケモンを控えと入れ替える
    "poison_bite": ({"card": H.ARIADOS_NEO1, "evolved_from": [H.SPINARAK_NEO1], "energy": [H.GRASS] * 3}, 1, ["poison"]),  # きゅうけつどく: 相手を「どく」
    "dream_dance": ({"card": ERIKAS_GLOOM_GD, "evolved_from": [H.ERIKAS_ODDISH], "energy": [H.GRASS] * 3}, 0, ["sleep", "sleep"]),  # ゆめみのまい: 自分と相手を「ねむり」
}
# ダメージを与えない相手（理由 → 相手の対戦ポケモン）
SHIELD = {"card": H.METAPOD, "evolved_from": H.CATERPIE, "prevent_damage": TURN - 1}  # かたまる（「ダメージを受けない」状態）
DEFENDED = {"card": H.MACHOP, "trainers": [(H.DEFENDER, TURN)]}  # ディフェンダーで最終ダメージが 0（たおれこむ 20）
TRANSPARENT = {"card": H.HAUNTER, "evolved_from": H.GASTLY}  # ［とうめい］（コインが「おもて」なら受けない）


# ---------------------------------------------------------------- 盤面


def board(name, key, target=None, *, bench=(H.RATTATA,), opponent_bench=(H.RATTATA,), coin=H.H):
    mine, _, _ = ATTACKS[name]
    state = build_test_state([{"active": dict(mine), "bench": list(bench)}, {"active": dict(SHIELD if target is None else target), "bench": list(opponent_bench)}],
                             turn_number=TURN)
    return under(with_coin_results(state, *[coin] * 6), key)


def use(name):
    return UseAttack(0, ATTACKS[name][1])


def source(name):
    return f"{ATTACKS[name][0]['card']}#{ATTACKS[name][1]}"


def finish(state):
    """決定（入れ替える控え・バトル場に出す）を、最初の選べるもので答えて進める。"""
    while state.decision is not None:
        d = state.decision
        state = apply_kernel(state, ResolveDecision(d.player, d.id, (d.options[0],)))
    return state


def played(name, key=TR27, target=None, **kw):
    state = board(name, key, target, **kw)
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
    def test_tr27_set_members_and_digests(self):
        spec = C.SETS[TR27]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr26 = C.SETS[TR26]
        self.assertEqual(len(tr26.members), 44)
        self.assertEqual(spec.members, tr26.members + ((CONV_ID, 1),))  # TR26@1 の 44 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR27])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (Z23,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-19", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if Z23 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr27(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(board("tumble", key), Z23), key)
        found = C.continuation_for(board("tumble", TR27), Z23)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), Z23, Z23))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_in_every_attack_and_mode(self):
        for key in STRICT_SETS:
            for name in ATTACKS:
                with self.subTest(key=key, name=name):
                    stops(self, board(name, key), use(name), Z23)
                    for mode in PREFLIGHT_MODES:
                        stops(self, board(name, key), use(name), Z23, mode)

    def test_strict_sets_still_stop_for_every_reason(self):
        for key in STRICT_SETS:
            for target in (SHIELD, DEFENDED, TRANSPARENT):
                with self.subTest(key=key, target=target["card"]):
                    stops(self, board("tumble", key, target), use("tumble"), Z23)


class AppliesTest(unittest.TestCase):
    def test_every_element_gives_the_effect(self):
        """4 つの要素（特殊状態・相手の入れ替え・自分の入れ替え・自分を山札にもどす）で、止めずに進み、あとの効果を与える。記録は効果の要素ごとに 1 つ。"""
        for name, (mine, index, elements) in ATTACKS.items():
            with self.subTest(name=name):
                state, done = played(name)
                target = state.players[1].active.pokemon_id
                found = records(done)
                self.assertEqual([r["element"] for r in found], elements)
                for record in found:
                    self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, Z23, Z23))
                    self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["target_owner"]), (0, source(name), target, 1))
                kinds = new_kinds(state, done)
                self.assertEqual(kinds[:3], ["attack", "damage_prevented", "convention_applied"])
                self.assertEqual(state.players[1].active.damage, 0)
                audited(self, done)

    def test_results_of_the_effects(self):
        _, done = played("tumble")
        self.assertTrue([e for e in done.log if e["kind"] == "special_condition" and e.get("player") == 0])  # 自分が「ねむり」
        state, done = played("horn_toss")
        self.assertEqual(done.players[1].active.pokemon_id, state.players[1].bench[0].pokemon_id)  # 相手を入れ替えた
        state, done = played("teleport_blast")
        self.assertEqual(done.players[0].active.pokemon_id, state.players[0].bench[0].pokemon_id)  # 自分を入れ替えた
        state, done = played("cloud_gas")
        self.assertIsNone(done.find_pokemon(state.players[0].active.pokemon_id))  # 「おもて」: 自分を山札にもどした
        state, done = played("poison_bite")
        self.assertTrue(done.find_pokemon(state.players[1].active.pokemon_id)[1].conditions.poison)  # 相手が「どく」（ダメージを受けない状態は、効果は受ける）
        state, done = played("dream_dance")
        self.assertEqual(sorted(e["player"] for e in done.log if e["kind"] == "special_condition"), [0, 1])  # 自分と相手が「ねむり」

    def test_every_reason_of_no_damage(self):
        """ダメージを与えなかった理由（「ダメージを受けない」状態・最終ダメージが 0・［とうめい］で受けなかった）のどれでも、自分を「ねむり」にする。"""
        for target, second in ((SHIELD, "damage_prevented"), (DEFENDED, "damage"), (TRANSPARENT, "coin_flip")):
            with self.subTest(target=target["card"]):
                state, done = played("tumble", target=target)
                kinds = new_kinds(state, done)
                self.assertEqual(kinds[1], second)
                self.assertEqual(kinds[kinds.index("convention_applied") + 1], "special_condition")
                self.assertEqual(len(records(done)), 1)
                audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        for name in ATTACKS:
            with self.subTest(name=name):
                results = {snap(finish(apply_kernel(board(name, TR27), use(name), preflight=mode))) for mode in PREFLIGHT_MODES}
                self.assertEqual(len(results), 1)


class BoundaryTest(unittest.TestCase):
    def test_damage_dealt_is_the_same_as_the_default_set(self):
        """境界: ダメージを与えた（止まらない場面）なら、1 つ前の集合（TR26。ほかの規約は同じ）と同じログで、記録はない。"""
        for name in ATTACKS:
            with self.subTest(name=name):
                logs = [[dict(e) for e in played(name, key, {"card": H.MACHOP})[1].log] for key in (TR27, TR26)]
                self.assertEqual(logs[0], logs[1])
                self.assertFalse(records(played(name, TR27, {"card": H.MACHOP})[1]))
        state, done = played("tumble", TR27, TRANSPARENT, coin=H.T)  # ［とうめい］が「うら」: ダメージを与えた（厳密側は、コインの結果によらず宣言の前に止める）
        self.assertFalse(records(done))
        self.assertGreater(done.find_pokemon(state.players[1].active.pokemon_id)[1].damage, 0)

    def test_other_checks_of_the_effect_are_unchanged(self):
        """あとの効果の要素のほかの確かめは変えない: くもがくれガスのコインが「うら」ならもどさない。控えがいなければ入れ替えない。"""
        state, done = played("cloud_gas", coin=H.T)
        self.assertEqual(len(records(done)), 1)
        self.assertIsNotNone(done.find_pokemon(state.players[0].active.pokemon_id))
        self.assertFalse([e for e in done.log if e["kind"] == "return_in_play_to_deck"])
        state, done = played("teleport_blast", bench=())
        self.assertEqual(done.players[0].active.pokemon_id, state.players[0].active.pokemon_id)
        audited(self, done)


class OtherStopsTest(unittest.TestCase):
    def test_lost_target_still_stops(self):
        """受けるポケモンがうらのカードで、おもてにしてトラッシュした（対象がいない。Z23-d）ときは、この規約では続けない（TR27 でも止める。記録はない）。"""
        for key in (TR27, C.DEFAULT_SET):
            with self.subTest(key=key):
                state = board("tumble", key)
                run = type("Run", (), {})()
                run.state, run.player, run.key = state, 0, E.AttackKey(H.ROCKETS_SNORLAX, 0)
                run.res = type("Res", (), {"question": staticmethod(lambda name, detail, error=None: error)})()
                target = state.players[1].active
                lost = E.DamageResult(E.OPPONENT_ACTIVE, 1, target.pokemon_id, False, None, False, lost=True)
                with self.assertRaises(UnsupportedError) as raised:
                    P.effect_after_no_damage(run, lost, "sleep")
                self.assertEqual(raised.exception.code, Z23)
                self.assertFalse(records(state))
        state = board("tumble", TR27)
        run.state = state
        prevented = E.DamageResult(E.OPPONENT_ACTIVE, 1, state.players[1].active.pokemon_id, True, None, False)
        P.effect_after_no_damage(run, prevented, "sleep")  # 対象がいれば、同じ呼び方で規約を当てる
        self.assertEqual(len(records(state)), 1)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr27(self):
        game = A.HostedGame(board("tumble", TR27).clone())
        self.assertEqual(game.submit(use("tumble"), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(records(game.state)[0]["source"], source("tumble"))
        game = A.HostedGame(board("tumble", C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(use("tumble"), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        state = board("horn_toss", TR27)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR27))
        self.assertEqual(snap(finish(apply_kernel(report.state, use("horn_toss")))), snap(finish(apply_kernel(state, use("horn_toss")))))


class AuditTest(unittest.TestCase):
    def done(self):
        return played("tumble")[1]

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
        record = records(done)[0]
        dealt = next(dict(e) for e in played("tumble", target={"card": H.MACHOP})[1].log if e["kind"] == "damage")
        self.assertGreater(dealt["amount"], 0)
        dealt.update(turn=record["turn"], pokemon_id=record["pokemon_id"])
        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("missing_owner", lambda log, i: log[i].pop("target_owner")), ("bad_owner", lambda log, i: log[i].update(target_owner=2)),
                              ("missing_element", lambda log, i: log[i].pop("element")), ("bad_element", lambda log, i: log[i].update(element="burn")),
                              ("bad_player", lambda log, i: log[i].update(player=2)), ("other_user", lambda log, i: log[i].update(player=1)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source=H.ROCKETS_SNORLAX)),
                              ("other_attack", lambda log, i: log[i].update(source=f"{H.ROCKETS_SNORLAX}#1")),
                              ("no_declaration", lambda log, i: log.pop(i - 2)),
                              ("after_damage_was_dealt", lambda log, i: log.insert(i, dict(dealt)))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_two_records_in_one_attack_are_accepted(self):
        done = played("dream_dance")[1]
        self.assertEqual(len(records(done)), 2)
        self.assertEqual(s2a_problems(done), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR26)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr27-v0.274.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr27-v0.274.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR27[0], 1, C.PINNED_SET_DIGESTS[TR27], len(C.SETS[TR27].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["element"] for s in data["scenes"]}, {"status", "forced_switch", "self_switch", "return_in_play_to_deck"})
        self.assertEqual({s["site"] for s in data["not_covered"]}, {"lost_face_down_target"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR27@1", Z23, data["convention"]["digest"], data["set"]["digest"], "2026-12-19", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.266.md"):
            self.assertIn("play-convention-tr27-v0.274.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
