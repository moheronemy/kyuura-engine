"""v0.269（docs/play-convention-tr22-v0.269.md）: ダメージを受けないポケモンへのダメージの量だけを決めるコイン（v0.4b）のプレイ用の続行規約
PC-PREVENTED-COIN-DAMAGE-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR22@1）。

利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: コインは説明どおり投げ、結果は使わない）。明示的に選んだ TR22 の集合だけで
有効。プレイ用の取り決めで、史実の裁定の確定ではない（v0.4b の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く。守りは［バリアー］のミュウツーか、［ニュートラルシールド］のミュウ）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR21）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR22: ワザの失敗のコイン・ダメージの要素のコイン（相手が投げるコイン・「うら」が出るまで投げるコインも）・選ぶ個体へのダメージのコイン・控えへのダメージを決める
  ワザ全体のコインの前の確かめで、コインを説明どおり投げ、ダメージは無効のまま
- 当てない箇所（ほかの要素が持つコインの前の確かめ）は、今までどおり止める処理のまま。守りのない相手では、規約の記録がなく、既定の集合と同じログ
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import re
import unittest

from kyuura_engine import EndTurn, UseAttack, apply_command
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from tests import test_light_pulse_last_hc3_v0_238 as V
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr21_v0_268 as T21
from tests.helpers import RATTATA, apply_kernel, build_test_state, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR22, TR21 = ("CS-KYUURA-PLAY-TR22", 1), ("CS-KYUURA-PLAY-TR21", 1)
CONV_ID = "PC-PREVENTED-COIN-DAMAGE-FLIPPED"
CODE = "UNRESOLVED_PREVENTED_COIN_DAMAGE"
STRICT_SETS = (C.DEFAULT_SET, TR21)
EXISTING_SET_DIGESTS = {**T21.EXISTING_SET_DIGESTS, TR21: "sha256:70fb1771bd4642c47cb79924e4e6e33437ce0640e2bd54584a63169ed6879951"}
under, snap, audited = T11.under, T11.snap, T11.audited
H, T = V.H, V.T
F, P, W, DCE = "PMCG1-102", "PMCG1-101", "PMCG1-099", "PMCG1-096"

# 場面 → ((盤面の指定, ワザの位置), 守り, コインの並び, コインを投げるプレイヤー, 盤面のほかの指定)。コインはどれも、ダメージの量だけを決める
SCENES = {
    "fail_coin": (({"card": "PMCG5-049", "energy": [F, F]}, 0), "barrier", (H, H), 0, {}),  # タケシのサイホーンの「ドリルタックル」（ワザの失敗のコイン 2 枚）
    "fail_coin_tails": (({"card": "PMCG5-049", "energy": [F, F]}, 0), "barrier", (H, T), 0, {}),  # 同じ（「うら」でワザは失敗）
    "until_tails": (({"card": "PMCG3-034", "energy": [F, F]}, 0), "barrier", (H, H, T), 0, {}),  # イシツブテの「れんぞくいしなげ」（「うら」が出るまで）
    "opponent_flips": (({"card": "PMCG4-037", "energy": [P, P, P], "evolved_from": "PMCG1-045"}, 1), "neutral", (T, T), 1, {}),  # わるいスリーパーの「ベンチをあやつる」
    "heads_times": (({"card": "PMCG4-021", "energy": [W], "evolved_from": "PMCG1-023"}, 0), "neutral", (H, H), 0, {}),  # わるいカメールの「おうふくびんた」
    "heads_bonus": (({"card": "neo2-045", "energy": [DCE, DCE], "evolved_from": "PMCG2-017"}, 1), "neutral", (H, T), 0, {}),  # ハッサムの「ダブルクロー」
    "chosen_target": (({"card": "SI-010", "energy": [DCE]}, 1), "barrier", (H,), 0, {"bench": 0}),  # ベロリンガの「のびるベロ」（選べるのは相手の対戦ポケモンだけ）
}
BLIZZARD = ({"card": "PMCG5-066", "energy": [DCE, DCE], "evolved_from": "PMCG5-063"}, 0)  # エリカのハクリューの「ふぶき」（ワザ全体のコインが控えへのダメージだけを決める）


def board(scene, key):
    spec, guard, coins, _, extra = SCENES[scene]
    return under(V.board(spec, guard, coins=coins, **extra), key)


def plain_board(scene, key):
    """守りのない相手（ラッキー）。"""
    spec, _, coins, _, extra = SCENES[scene]
    state = build_test_state([{"active": spec[0], "bench": [RATTATA, RATTATA], "deck": [RATTATA] * 6},
                              {"active": {"card": "neo4-092"}, "bench": [{"card": RATTATA}] * extra.get("bench", 2), "deck": [RATTATA] * 6}],
                             current_player=1, turn_number=6)
    return under(apply_command(with_coin_results(state, *coins, *([T] * 6)), EndTurn(1)), key)


def bench_board(key, coin=H, guarded=True):
    """主体 0 の控えはなし。主体 1 の控えは、進化ポケモンのワザのダメージを受けないミュウ 2 匹（``guarded``）か、コラッタ 2 匹。"""
    other = {"card": V.MEW} if guarded else {"card": RATTATA}
    state = build_test_state([{"active": BLIZZARD[0], "bench": [], "deck": [RATTATA] * 6},
                              {"active": {"card": RATTATA}, "bench": [other, other], "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    return under(apply_command(with_coin_results(state, coin, *([T] * 6)), EndTurn(1)), key)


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
    def test_tr22_set_members_and_digests(self):
        spec = C.SETS[TR22]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr21 = C.SETS[TR21]
        self.assertEqual(len(tr21.members), 40)
        self.assertEqual(spec.members, tr21.members + ((CONV_ID, 1),))  # TR21@1 の 40 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR22])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (CODE,))
        self.assertEqual(convention.content["record"], ["player", "source", "pokemon_ids"])
        self.assertIn("2026-12-18", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if CODE in c.scenes], [(CONV_ID, 1), ("PC-NULLIFIED-DAMAGE-COIN-FLIPPED", 1), ("PC-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS", 1)])  # v0.328: TR49 で入れかえる規約（同じ集合には置けない）

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr22(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(board("fail_coin", key), CODE), key)
        found = C.continuation_for(board("fail_coin", TR22), CODE)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), CODE, CODE))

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
                        self.assertEqual(V.code_of(self, lambda: use(scene, state, mode=mode)), CODE)
                    self.assertEqual(snap(state), before)
            with self.subTest(key=key, scene="bench"):
                state = bench_board(key)
                before = snap(state)
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(V.code_of(self, lambda: apply_kernel(state, UseAttack(0, 0), preflight=mode)), CODE)
                self.assertEqual(snap(state), before)


class FlippedTest(unittest.TestCase):
    def test_coins_are_flipped_as_written_and_the_damage_stays_prevented(self):
        for scene, (_, _, coins, flipper, _) in SCENES.items():
            with self.subTest(scene=scene):
                state = board(scene, TR22)
                guard = state.players[1].active
                done, _ = V.settle(use(scene, state), apply_kernel)
                ev = events(state, done)
                (record,) = records(state, done)
                self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, CODE, CODE))
                self.assertEqual((record["player"], record["source"], record["pokemon_ids"]), (0, source_of(scene), (guard.pokemon_id,)))
                flips = V.kinds(ev, "coin_flip")
                self.assertEqual([e["result"] for e in flips], ["heads" if c is H else "tails" for c in coins])  # 説明どおりの枚数
                self.assertEqual({e["player"] for e in flips}, {flipper})  # 説明どおりのプレイヤー
                at = next(i for i, e in enumerate(ev) if e["kind"] == "convention_applied")
                self.assertEqual(ev[at + 1]["kind"], "coin_flip")  # 記録のすぐあとにコイン
                failed = scene == "fail_coin_tails"
                self.assertEqual(len(V.kinds(ev, "attack_failed")), 1 if failed else 0)
                self.assertEqual([e["pokemon_id"] for e in V.kinds(ev, "damage_prevented")], [] if failed else [guard.pokemon_id])
                self.assertEqual(V.kinds(ev, "damage", "special_condition", "knock_out"), [])
                after = done.players[1].active  # 守られたポケモンは変わらない
                self.assertEqual((after.pokemon_id, after.damage, after.energy, after.conditions), (guard.pokemon_id, guard.damage, guard.energy, guard.conditions))
                self.assertEqual((done.current_player, done.decision), (1, None))
                audited(self, done)

    def test_whole_attack_coin_for_bench_damage(self):
        for coin in (H, T):
            with self.subTest(coin=coin):
                state = bench_board(TR22, coin)
                guards = [p.pokemon_id for p in state.players[1].bench]
                done = apply_kernel(state, UseAttack(0, 0))
                ev = events(state, done)
                (record,) = records(state, done)
                self.assertEqual((record["player"], record["source"], record["pokemon_ids"]), (0, "PMCG5-066#0", tuple(sorted(guards))))
                self.assertEqual([e["result"] for e in V.kinds(ev, "coin_flip")], ["heads" if coin is H else "tails"])
                self.assertEqual([e["pokemon_id"] for e in V.kinds(ev, "damage_prevented")], guards if coin is H else [])
                self.assertEqual([e["amount"] for e in V.kinds(ev, "damage")], [30])  # 相手の対戦ポケモンへの 30 ダメージは今までどおり
                self.assertEqual([p.damage for p in done.players[1].bench], [0, 0])
                audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        for scene in SCENES:
            with self.subTest(scene=scene):
                self.assertEqual(len({snap(use(scene, board(scene, TR22), mode=mode)) for mode in PREFLIGHT_MODES}), 1)
        self.assertEqual(len({snap(apply_kernel(bench_board(TR22), UseAttack(0, 0), preflight=mode)) for mode in PREFLIGHT_MODES}), 1)


class BoundaryTest(unittest.TestCase):
    def test_other_checks_keep_the_stop(self):
        """この規約を当てるのは、``void_coin_question`` の 2 か所と ``Damage.run`` の 1 か所だけ。ほかの要素が持つコインの前の確かめ（8 か所と、選ぶ個体ごとの理由 1 か所）は、
        規約を見ずに今までどおり止める処理のまま（処理の形の確かめ）。"""
        source = pathlib.Path(PR.__file__).read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r'raise (?:run\.)?res\.question\("prevented_coin_damage"', source)), 8)  # うち 1 つは ``prevented_coin_damage_stop``、1 つは ``prevented_coin_path_stop``（v0.373。2 か所をまとめた）の中
        self.assertEqual(len(re.findall(r'return "prevented_coin_damage"', source)), 1)
        self.assertEqual(len(re.findall(r"^ +prevented_coin_damage_stop\(run, ", source, flags=re.M)), 3)
        self.assertEqual(source.count('QUESTIONS["prevented_coin_damage"]'), 3)  # v0.328 から、選んだ個体の経路（TR49 の規約だけ）も引く。v0.373 から、``prevented_coin_path_stop`` も引く

    def test_same_log_as_the_default_set_without_the_stop(self):
        """守りのない相手では、規約の記録がなく、既定の集合と同じログ。"""
        for scene in SCENES:
            with self.subTest(scene=scene):
                logs = []
                for key in (TR22, C.DEFAULT_SET):
                    state = plain_board(scene, key)
                    done, _ = V.settle(use(scene, state), apply_kernel)
                    self.assertEqual(records(state, done), [])
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(logs[0], logs[1])
        logs = []
        for key in (TR22, C.DEFAULT_SET):
            state = bench_board(key, guarded=False)
            done = apply_kernel(state, UseAttack(0, 0))
            self.assertEqual(records(state, done), [])
            logs.append([dict(e) for e in done.log])
        self.assertEqual(logs[0], logs[1])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr22(self):
        game = A.HostedGame(board("until_tails", TR22).clone())
        self.assertEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual([e["source"] for e in game.state.log if e["kind"] == "convention_applied"], [source_of("until_tails")])
        game = A.HostedGame(board("until_tails", C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        state = board("heads_times", TR22)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR22))
        self.assertEqual(snap(use("heads_times", report.state)), snap(use("heads_times", state)))


class AuditTest(unittest.TestCase):
    def done(self):
        return apply_kernel(bench_board(TR22), UseAttack(0, 0))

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
        pids = next(e for e in done.log if e["kind"] == "convention_applied")["pokemon_ids"]

        def damaged(log, i):
            log.insert(i + 2, {"kind": "damage", "turn": log[i]["turn"], "player": 1, "pokemon_id": pids[0], "effect": log[i]["source"], "amount": 30})

        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_ids")),
                              ("bad_pokemon", lambda log, i: log[i].update(pokemon_ids=[str(pids[0])])), ("no_pokemon", lambda log, i: log[i].update(pokemon_ids=[])),
                              ("repeated_pokemon", lambda log, i: log[i].update(pokemon_ids=[pids[0], pids[0]])),
                              ("bad_player", lambda log, i: log[i].update(player=2)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source="PMCG5-066")),
                              ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                              ("no_coin", lambda log, i: log.pop(i + 1)), ("other_attack_coin", lambda log, i: log[i + 1].update(effect="PMCG5-066#1")),
                              ("damage_dealt", damaged)):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR21)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "source", "pokemon_ids"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr22-v0.269.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr22-v0.269.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR22[0], 1, C.PINNED_SET_DIGESTS[TR22], len(C.SETS[TR22].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertEqual(data["decision"]["date"], "2026-12-18")
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["scene"] for s in data["scenes"]}, set(SCENES) | {"bench_whole_coin", "other_checks", "no_guard"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR22@1", CODE, data["convention"]["digest"], data["set"]["digest"], "2026-12-18", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.266.md"):
            self.assertIn("play-convention-tr22-v0.269.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
