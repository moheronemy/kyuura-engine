"""v0.291（docs/play-convention-tr41-v0.291.md）: キョウ秘伝,変わり身の術の「相手がワザを使う時」の入れ替えと、ワザの要素より先に投げるコイン（ベイビィポケモンのルール・
p.309 の手順 4・5・クチバシティジム）では、入れ替えが先で、コインはそのあと（NT1）のプレイ用の続行規約 PC-NINJA-TRICK-BEFORE-ATTACK-COINS@1（開発用の集合
CS-KYUURA-PLAY-TR41@1）。

利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F8 の案 A）。明示的に選んだ TR41 の集合だけで有効。プレイ用の取り決めで、公式の裁定ではない
（NT1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。v0.65 のテストの盤面: プレイヤー 0 のキョウのドガースに変わり身の術をつけ、プレイヤー 1 のエビワラーの番にする。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR40）は今のまま、宣言の前に止まる（こんらん・手順 4・控えのベイビィポケモン）
- TR41: 宣言のあと、規約の記録・入れ替えの決定（コインの前）。答えのあとにコイン。入れ替えないとき・入れ替えたとき・コインでワザが失敗したとき
- 入れ替えで控えのベイビィポケモンが出たら、そのあとにベイビィポケモンのルールのコインを投げる
- 境界: コインのないときは今までと同じ（ワザの要素の前に聞く。記録なし）
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・決定を待つあいだの保存と復元・先読みの方法・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.conditions import confuse
from kyuura_engine.decisions import NINJA_TRICK
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr34_v0_283 as T34
from tests import test_play_convention_tr40_v0_290 as T40
from tests.helpers import FIGHTING, GRASS, HITMONCHAN, KOGAS_KOFFING, KOGAS_NINJA_TRICK, RATTATA, H, T, apply_kernel, with_coin_results
from tests.log_audit import s2a_problems
from tests.test_held_cards_v0_31 import mon
from tests.test_reactive_decisions_v0_65 import table, trick_board

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR41, TR40 = ("CS-KYUURA-PLAY-TR41", 1), ("CS-KYUURA-PLAY-TR40", 1)
CONV_ID = "PC-NINJA-TRICK-BEFORE-ATTACK-COINS"
NT1 = "UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER"
STRICT_SETS = (C.DEFAULT_SET, TR40)
EXISTING_SET_DIGESTS = {**T40.EXISTING_SET_DIGESTS, TR40: "sha256:ea47bc6498b4ca57e14052471606283a66aab8c41de8d1aa7faec06f790b93c5"}
under, snap, audited = T11.under, T11.snap, T11.audited
FIELDS = ["player", "source", "pokemon_id"]
SOURCE = f"{HITMONCHAN}#0"
PICHU = "neo1-042"
SMOKESCREEN = 0  # キョウのドガースの「えんまく」（手順 4 の効果）


def confused(key):
    """8 番（プレイヤー 1 の番）。プレイヤー 1 のエビワラーがこんらん。プレイヤー 0 のキョウのドガースに変わり身の術。"""
    state, _ = trick_board()
    confuse(state, 1, state.players[1].active, effect="test")
    return under(state, key)


def smoked(key, bench=(RATTATA,)):
    """8 番（プレイヤー 1 の番）。プレイヤー 0 のキョウのドガースが変わり身の術をつけて「えんまく」を使ったあと（エビワラーに手順 4 のコイン）。"""
    state = table(mon(KOGAS_KOFFING, (GRASS,)), mon(HITMONCHAN, (FIGHTING, FIGHTING, FIGHTING)), bench=list(bench), opponent_bench=[RATTATA], hand=[KOGAS_NINJA_TRICK])
    uid = next(u for u in state.players[0].hand if state.cards[u].card_id == KOGAS_NINJA_TRICK)
    state = apply_kernel(state, PlayTrainer(0, uid))
    state = apply_kernel(state, UseAttack(0, SMOKESCREEN))
    assert state.current_player == 1
    return under(state, key)


def baby_bench(key):
    """8 番（プレイヤー 1 の番）。プレイヤー 0 の控えにピチュー（入れ替えで出れば、ベイビィポケモンのルールのコイン）。ほかのコインはない。"""
    state, _ = trick_board(bench=[PICHU])
    return under(state, key)


def declare(state, *sides, mode=None):
    kw = {} if mode is None else {"preflight": mode}
    return apply_kernel(with_coin_results(state.clone(), *sides) if sides else state.clone(), UseAttack(1, 0), **kw)


def answer(state, choices, *sides):
    d = state.decision
    return apply_kernel(with_coin_results(state, *sides) if sides else state, ResolveDecision(d.player, d.id, tuple(choices)))


def new_kinds(before, after):
    return [(e["kind"], e.get("convention") or e.get("source") or e.get("reason")) for e in after.log[len(before.log):]
            if e["kind"] in ("convention_applied", "ninja_trick", "ninja_trick_declined", "coin_flip", "attack_failed", "confusion_damage", "baby_rule_coin", "damage")]


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


class RegistrationTest(unittest.TestCase):
    def test_tr41_set_members_and_digests(self):
        spec = C.SETS[TR41]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        self.assertEqual(len(C.SETS[TR40].members), 59)
        self.assertEqual(spec.members, C.SETS[TR40].members + ((CONV_ID, 1),))
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR41])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (NT1,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-20", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if NT1 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr41(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(confused(key), NT1), key)
        found = C.continuation_for(confused(TR41), NT1)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), NT1, NT1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_stop_before_the_declaration(self):
        for key in STRICT_SETS:
            for label, board in (("confused", confused), ("step4", smoked), ("baby_bench", baby_bench)):
                for mode in (None,) + tuple(PREFLIGHT_MODES):
                    with self.subTest(key=key, label=label, mode=mode):
                        T34.stops(self, board(key), UseAttack(1, 0), NT1, mode)


class AppliesTest(unittest.TestCase):
    def test_the_switch_is_asked_before_the_coins(self):
        """宣言のあと: 規約の記録 1 回と、コインの前の入れ替えの決定（どの先読みの方法でも同じ）。コインはまだ投げていない。"""
        for label, board in (("confused", confused), ("step4", smoked), ("baby_bench", baby_bench)):
            results = []
            for mode in (None,) + tuple(PREFLIGHT_MODES):
                with self.subTest(label=label, mode=mode):
                    state = board(TR41)
                    new = declare(state, mode=mode)
                    d = new.decision
                    self.assertEqual((d.kind, d.player, d.context_value("before_coins")), (NINJA_TRICK, 0, 1))
                    self.assertEqual(new_kinds(state, new), [("convention_applied", CONV_ID)])
                    [record] = records(new)
                    self.assertEqual({k: record[k] for k in FIELDS}, {"player": 0, "source": SOURCE, "pokemon_id": state.players[0].active.pokemon_id})
                    audited(self, new)
                    results.append(snap(new))
            self.assertEqual(len(set(results)), 1)

    def test_confused_declined_then_the_confusion_coin(self):
        state = confused(TR41)
        new = declare(state)
        done = answer(new, (), T)
        self.assertEqual(new_kinds(new, done), [("ninja_trick_declined", None), ("coin_flip", "confusion"), ("confusion_damage", None)])
        audited(self, done)

    def test_confused_switched_then_the_attack_hits_the_new_active(self):
        state = confused(TR41)
        new = declare(state)
        bench = new.decision.options[0]
        done = answer(new, (bench,), H)
        self.assertEqual(new_kinds(new, done)[:3], [("ninja_trick", None), ("coin_flip", "confusion"), ("damage", None)])
        [switch] = [e for e in done.log[len(new.log):] if e["kind"] == "ninja_trick"]
        self.assertEqual(switch["new_pokemon_id"], bench)
        [hit] = [e for e in done.log[len(new.log):] if e["kind"] == "damage"]
        self.assertEqual(hit["player"], 0)  # 入れ替えて出たラッタが受ける（このダメージできぜつする）
        audited(self, done)

    def test_step4_tails_fails_after_the_switch(self):
        """手順 4 の「うら」でワザは失敗しても、先に答えた入れ替えはそのまま（取り消さない）。"""
        state = smoked(TR41)
        new = declare(state)
        bench = new.decision.options[0]
        done = answer(new, (bench,), T)
        self.assertEqual(new_kinds(new, done), [("ninja_trick", None), ("coin_flip", "attack_check"), ("attack_failed", "attack_check")])
        self.assertEqual(done.players[0].active.pokemon_id, bench)
        self.assertEqual(done.players[0].active.damage, 0)
        audited(self, done)
        done = answer(new, (), H)
        self.assertEqual(new_kinds(new, done), [("ninja_trick_declined", None), ("coin_flip", "attack_check"), ("damage", None)])
        audited(self, done)

    def test_a_switched_in_baby_brings_the_baby_rule_coin(self):
        """入れ替えで控えのピチューが出たら、そのあとにベイビィポケモンのルールのコインを投げる。入れ替えなければ、そのコインはない。"""
        state = baby_bench(TR41)
        new = declare(state)
        done = answer(new, new.decision.options, T)
        self.assertEqual(new_kinds(new, done), [("ninja_trick", None), ("coin_flip", "baby_rule"), ("baby_rule_coin", None), ("attack_failed", "baby_rule")])
        audited(self, done)
        done = answer(new, ())
        self.assertNotIn("baby_rule_coin", [k for k, _ in new_kinds(new, done)])
        self.assertIn(("damage", None), new_kinds(new, done))
        audited(self, done)

    def test_restore_while_the_decision_waits(self):
        new = declare(smoked(TR41))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(new)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR41))
        for choices, side in (((), H), (new.decision.options, T)):
            self.assertEqual(snap(answer(report.state.clone(), choices, side)), snap(answer(new.clone(), choices, side)))


class BoundaryTest(unittest.TestCase):
    def test_without_a_coin_is_the_same_as_the_previous_set(self):
        """コインがなければ、今までどおりワザの要素の前に聞く（コインの前の印なし。記録なし）。"""
        logs = []
        for key in (TR41, TR40, C.DEFAULT_SET):
            state, _ = trick_board()
            new = declare(under(state, key))
            self.assertIsNone(new.decision.context_value("before_coins"))
            logs.append([dict(e) for e in answer(new, ()).log])
        self.assertEqual(logs[0], logs[1])
        self.assertEqual(logs[0], logs[2])
        self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr41(self):
        game = A.HostedGame(confused(TR41).clone())
        self.assertEqual(game.submit(UseAttack(1, 0), submitter=1).outcome, D.ACCEPTED)
        game = A.HostedGame(confused(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(1, 0), submitter=1).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)


class AuditTest(unittest.TestCase):
    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        new = declare(smoked(TR41))
        done = answer(new, new.decision.options, H)
        self.assertEqual(s2a_problems(new), [])
        self.assertEqual(s2a_problems(done), [])
        coin = {"kind": "coin_flip", "turn": done.log[-1]["turn"], "player": 1, "source": "attack_check", "result": "heads"}
        for name, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_id", lambda log, i: log[i].pop("pokemon_id")),
                             ("bad_id", lambda log, i: log[i].update(pokemon_id="3")), ("bad_player", lambda log, i: log[i].update(player=2)),
                             ("attacker_side", lambda log, i: log[i].update(player=1)), ("other_source", lambda log, i: log[i].update(source=f"{HITMONCHAN}#1")),
                             ("other_pokemon", lambda log, i: log[i].update(pokemon_id=log[i]["pokemon_id"] + 1)),
                             ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_SHIFT_COLOR_DURATION", code="UNRESOLVED_SHIFT_COLOR_DURATION")),
                             ("wrong_version", lambda log, i: log[i].update(version=2)),
                             ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                             ("coin_before", lambda log, i: log.insert(i, dict(coin))),
                             ("no_answer_after", lambda log, i: log.pop(i + 1)),
                             ("answer_twice", lambda log, i: log.insert(i + 2, dict(log[i + 1]))),
                             ("twice", lambda log, i: log.insert(i, dict(log[i])))):
            with self.subTest(name=name):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        new = declare(smoked(TR41))
        done = answer(new, (), H)
        done.conventions = C.registered_identity(TR40)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = answer(declare(smoked(TR41)), (), H)
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr41-v0.291.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr41-v0.291.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR41[0], 1, C.PINNED_SET_DIGESTS[TR41], len(C.SETS[TR41].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR41@1", NT1, data["convention"]["digest"], data["set"]["digest"], "2026-12-20", "公式の裁定でも"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr41-v0.291.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
