"""v0.267（docs/play-convention-tr20-v0.267.md）: 説明が弱点・抵抗力について書いていない控えへのダメージ（JS1）のプレイ用の続行規約
PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED@1（開発用の集合 CS-KYUURA-PLAY-TR20@1）。

利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E1 の案 A: 弱点・抵抗力を計算しない）。明示的に選んだ TR20 の集合だけで有効。
プレイ用の取り決めで、史実の裁定の確定ではない（JS1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR19）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR20: 控えの全員が受ける要素（じしん・じばく）・選んだ控えが受ける要素（スパーク・ねこパンチ）で、弱点・抵抗力を計算しないで与える。計算するかどうかで変わらない
  ときは、規約の記録がなく、既定の集合と同じログ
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
from tests import test_fifteen_reused_effects_v0_37 as V37
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr19_v0_266 as T19
from tests import test_selected_target_damage_v0_89 as V89
from tests import test_selfdestruct_spread_count_v0_39 as V39
from tests.helpers import CoinSide, apply_kernel
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR20, TR19 = ("CS-KYUURA-PLAY-TR20", 1), ("CS-KYUURA-PLAY-TR19", 1)
CONV_ID = "PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED"
JS1 = "UNRESOLVED_BENCH_DAMAGE_WEAKNESS_RESISTANCE"
STRICT_SETS = (C.DEFAULT_SET, TR19)
EXISTING_SET_DIGESTS = {**T19.EXISTING_SET_DIGESTS, TR19: "sha256:ebbde4af8975c65b1fbed8ca63f38cabfaea9299c6276ff9a9a13937893ba02c"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
HEADS, TAILS = CoinSide.HEADS, CoinSide.TAILS
EARTHQUAKE = 1  # 第1弾のダグトリオの「じしん」（自分の控えポケモン全員にも10ダメージ）
SOURCE = f"{V37.DUGTRIO}#{EARTHQUAKE}"


# ---------------------------------------------------------------- 盤面


def earthquake(key, bench=(V37.RATTATA, V37.KOGAS_PIDGEY, V37.MACHOP)):
    """ダグトリオ（闘）の「じしん」。自分の控えに、闘に弱点のコラッタ・闘に抵抗力のキョウのポッポ・どちらもないワンリキー。"""
    return under(V37.board(V37.mon(V37.DUGTRIO), bench=bench), key)


def selfdestruct(key):
    """第1弾のコイルの「じばく」。自分の控えに雷に抵抗力のサンド、相手の控えに雷に弱点のゼニガメ（どちらの控えも受ける）。"""
    return under(V39.board(V39.mon(V39.MAGNEMITE), bench=(V39.SANDSHREW,), opponent_bench=(V39.SQUIRTLE,)), key)


def spark(key, opponent_bench=(V39.RATTATA, V39.SQUIRTLE)):
    """第2弾のピカチュウの「スパーク」（相手の控えを 1 匹選ぶ）。決定を待っている状態を返す。"""
    return V39.attack(under(V39.board(V39.mon(V39.JUNGLE_PIKACHU), opponent_bench=opponent_bench), key), 0)


def cat_punch(key):
    """カスミのコダックの「ちょうのうりょく」で使う「ねこパンチ」（相手プレイヤーが受けるポケモンを選ぶ）。決定を待っている状態を返す。"""
    state = under(V89.board(V89.mon(H.MISTYS_PSYDUCK, (V89.P,)), opponent=V89.mon(H.MEOWTH_PR1, (V89.W, V89.W)),
                            opponent_bench=(V89.mon(H.CHARMANDER), V89.mon(H.RATTATA))), key)
    selecting = V89.declare(state, 0, HEADS, HEADS, HEADS)
    return V89.answer(H.with_coin_results(selecting, TAILS), (0,))


def use(state, mode=None):
    return apply_kernel(state, UseAttack(0, EARTHQUAKE)) if mode is None else apply_kernel(state, UseAttack(0, EARTHQUAKE), preflight=mode)


def records(before, after):
    return [e for e in after.log[len(before.log):] if e["kind"] == "convention_applied"]


def bench_damage(before, after, target):
    return {e.get("pokemon_id"): (e["amount"], bool(e.get("weakness")), bool(e.get("resistance")))
            for e in after.log[len(before.log):] if e["kind"] == "damage" and e.get("target") == target}


class RegistrationTest(unittest.TestCase):
    def test_tr20_set_members_and_digests(self):
        spec = C.SETS[TR20]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr19 = C.SETS[TR19]
        self.assertEqual(len(tr19.members), 38)
        self.assertEqual(spec.members, tr19.members + ((CONV_ID, 1),))  # TR19@1 の 38 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR20])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (JS1,))
        self.assertEqual(convention.content["record"], ["player", "source", "pokemon_ids"])
        self.assertIn("2026-12-18", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if JS1 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr20(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(earthquake(key), JS1), key)
        found = C.continuation_for(earthquake(TR20), JS1)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), JS1, JS1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_before_the_declaration(self):
        for key in STRICT_SETS:
            for name, state in (("earthquake", earthquake(key)), ("selfdestruct", selfdestruct(key))):
                with self.subTest(key=key, board=name):
                    before = snap(state)
                    for mode in PREFLIGHT_MODES:
                        with self.assertRaises(UnsupportedError) as raised:
                            use(state, mode=mode)
                        self.assertEqual(raised.exception.code, JS1)
                    self.assertEqual(snap(state), before)

    def test_strict_sets_still_stop_on_the_choice(self):
        for key in STRICT_SETS:
            with self.subTest(key=key, board="spark"):
                waiting = spark(key)
                squirtle = V39.pid_of(waiting, 1, V39.SQUIRTLE)
                self.assertEqual(waiting.decision.context_value("unresolved_choices"), (squirtle,))
                before = snap(waiting)
                with self.assertRaises(UnsupportedError) as raised:
                    apply_kernel(waiting, ResolveDecision(0, waiting.decision.id, (squirtle,)))
                self.assertEqual(raised.exception.code, JS1)
                self.assertEqual(snap(waiting), before)
            with self.subTest(key=key, board="cat_punch"):
                waiting = cat_punch(key)
                self.assertEqual(waiting.decision.context_value("unresolved_code"), JS1)
            with self.subTest(key=key, board="spark_all"):
                state = under(V39.board(V39.mon(V39.JUNGLE_PIKACHU), opponent_bench=(V39.SQUIRTLE,)), key)
                with self.assertRaises(UnsupportedError) as raised:
                    V39.attack(state, 0)
                self.assertEqual(raised.exception.code, JS1)


class NotAppliedTest(unittest.TestCase):
    def check(self, state, done, source, pokemon_ids):
        (record,) = records(state, done)
        self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, JS1, JS1))
        self.assertEqual((record["player"], record["source"], record["pokemon_ids"]), (0, source, tuple(pokemon_ids)))
        audited(self, done)

    def test_earthquake_gives_ten_to_every_bench_pokemon(self):
        state = earthquake(TR20)
        done = use(state)
        rattata, pidgey, machop = (p.pokemon_id for p in state.players[0].bench)
        self.check(state, done, SOURCE, [rattata, pidgey])  # 計算するかどうかで変わるのは、弱点のコラッタと抵抗力のキョウのポッポ
        self.assertEqual(bench_damage(state, done, "self_bench"), {rattata: (10, False, False), pidgey: (10, False, False), machop: (10, False, False)})
        self.assertEqual([p.damage for p in done.players[0].bench], [10, 10, 10])

    def test_selfdestruct_covers_both_benches(self):
        """じばくは、相手の控え・自分の控えを別の要素で与える。要素ごとに記録を書く。"""
        state = selfdestruct(TR20)
        done = use(state)
        got = records(state, done)
        squirtle, sandshrew = V39.pid_of(state, 1, V39.SQUIRTLE), V39.pid_of(state, 0, V39.SANDSHREW)
        self.assertEqual(sorted(tuple(r["pokemon_ids"]) for r in got), sorted([(squirtle,), (sandshrew,)]))
        self.assertEqual(bench_damage(state, done, "opponent_bench"), {squirtle: (10, False, False)})
        self.assertEqual(bench_damage(state, done, "self_bench"), {sandshrew: (10, False, False)})
        audited(self, done)

    def test_spark_can_choose_any_bench_pokemon(self):
        for card, recorded in ((V39.SQUIRTLE, True), (V39.RATTATA, False)):
            with self.subTest(card=card):
                waiting = spark(TR20)
                self.assertIsNone(waiting.decision.context_value("unresolved_choices"))
                chosen = V39.pid_of(waiting, 1, card)
                done = apply_kernel(waiting, ResolveDecision(0, waiting.decision.id, (chosen,)))
                self.assertEqual(bench_damage(waiting, done, "opponent_bench"), {chosen: (10, False, False)})
                self.assertEqual([tuple(r["pokemon_ids"]) for r in records(waiting, done)], [(chosen,)] if recorded else [])
                audited(self, done)

    def test_spark_is_declared_when_every_bench_pokemon_differs(self):
        state = under(V39.board(V39.mon(V39.JUNGLE_PIKACHU), opponent_bench=(V39.SQUIRTLE,)), TR20)
        waiting = V39.attack(state, 0)
        squirtle = V39.pid_of(waiting, 1, V39.SQUIRTLE)
        done = apply_kernel(waiting, ResolveDecision(0, waiting.decision.id, (squirtle,)))
        self.assertEqual(bench_damage(waiting, done, "opponent_bench"), {squirtle: (10, False, False)})

    def test_cat_punch_chosen_by_the_opponent(self):
        waiting = cat_punch(TR20)
        self.assertIsNone(waiting.decision.context_value("unresolved_choices"))
        charmander = V89.opponent_ids(waiting)[1]
        done = V89.answer(waiting, (charmander,))
        self.assertEqual(bench_damage(waiting, done, "opponent_bench"), {charmander: (20, False, False)})
        (record,) = records(waiting, done)
        self.assertEqual((record["player"], record["pokemon_ids"]), (0, (charmander,)))
        audited(self, done)

    def test_same_result_as_the_default_set_when_nothing_differs(self):
        """計算するかどうかで受けるダメージが変わらないときは、規約の記録がなく、既定の集合と同じログ。"""
        logs = []
        for key in (TR20, C.DEFAULT_SET):
            state = earthquake(key, bench=(V37.MACHOP,))
            done = use(state)
            self.assertEqual(records(state, done), [])
            logs.append([dict(e) for e in done.log])
        self.assertEqual(logs[0], logs[1])

    def test_every_preflight_mode_gives_the_same_result(self):
        self.assertEqual(len({snap(use(earthquake(TR20), mode=mode)) for mode in PREFLIGHT_MODES}), 1)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr20(self):
        game = A.HostedGame(earthquake(TR20).clone())
        self.assertEqual(game.submit(UseAttack(0, EARTHQUAKE), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual([e["source"] for e in game.state.log if e["kind"] == "convention_applied"], [SOURCE])
        game = A.HostedGame(earthquake(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, EARTHQUAKE), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        state = earthquake(TR20)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR20))
        self.assertEqual(snap(use(report.state)), snap(use(state)))


class AuditTest(unittest.TestCase):
    def done(self):
        return use(earthquake(TR20))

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
        ids = next(e for e in done.log if e["kind"] == "convention_applied")["pokemon_ids"]

        def weak(log, i):
            next(e for e in log[i + 1:] if e["kind"] == "damage" and e.get("pokemon_id") == ids[0]).update(weakness=True)

        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_ids", lambda log, i: log[i].pop("pokemon_ids")),
                              ("empty_ids", lambda log, i: log[i].update(pokemon_ids=[])), ("bad_ids", lambda log, i: log[i].update(pokemon_ids=["1"])),
                              ("repeated_ids", lambda log, i: log[i].update(pokemon_ids=[ids[0], ids[0]])),
                              ("bad_player", lambda log, i: log[i].update(player=2)), ("other_user", lambda log, i: log[i].update(player=1)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source=V37.DUGTRIO)),
                              ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                              ("weakness_applied", weak)):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR19)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "source", "pokemon_ids"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr20-v0.267.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr20-v0.267.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR20[0], 1, C.PINNED_SET_DIGESTS[TR20], len(C.SETS[TR20].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertEqual(data["decision"]["date"], "2026-12-18")
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["scene"] for s in data["scenes"]}, {"all_bench", "both_benches", "chosen_bench", "chosen_by_opponent", "nothing_differs"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR20@1", JS1, data["convention"]["digest"], data["set"]["digest"], "2026-12-18", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.266.md"):
            self.assertIn("play-convention-tr20-v0.267.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
