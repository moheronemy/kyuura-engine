"""v0.284（docs/play-convention-tr35-v0.284.md）: 同じきぜつの処理で、きぜつしたときに使える特殊能力（ふしちょう）の候補が 2 つ以上あるとき（P32）のプレイ用の続行規約
PC-POST-KNOCKOUT-POWERS-OWNER-ORDER@1（開発用の集合 CS-KYUURA-PLAY-TR35@1）。

利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A のうち P32: きぜつしたときの力は、持ち主のプレイヤーが順番を選ぶ）。
明示的に選んだ TR35 の集合だけで有効。プレイ用の取り決めで、公式の裁定ではない（P32 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR34）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR35: カスミのニョロボンの「ウォーターリング」で、相手のバトル場とベンチの R団のファイヤー（［ふしちょう］）が同時にきぜつする（監査の対局で出た場面）。持ち主が
  次に使うカードを選ぶ（選ばなければ残りを使わない）
- 境界: 候補が 1 つなら、1 つ前の集合・既定の集合と同じログ（記録なし）
- この規約で続けない場面（持ち主の違う候補）は、TR35 でも止まる
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・状態の確かめ・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import ResolveDecision, UseAttack, check_invariants
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.decisions import POST_KNOCKOUT_POWER
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr34_v0_283 as T34
from tests.helpers import apply_kernel, build_test_state
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR35, TR34 = ("CS-KYUURA-PLAY-TR35", 1), ("CS-KYUURA-PLAY-TR34", 1)
CONV_ID = "PC-POST-KNOCKOUT-POWERS-OWNER-ORDER"
P32 = "UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER"
STRICT_SETS = (C.DEFAULT_SET, TR34)
EXISTING_SET_DIGESTS = {**T34.EXISTING_SET_DIGESTS, TR34: "sha256:26c2dea453d24d58932be0dab775f61b8bf55565e3da9f22b15a4d72cd70b99a"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
FIELDS = ["player", "cards"]
POLIWRATH, POLIWHIRL, POLIWAG = "PMCG6-039", "PMCG5-029", "PMCG5-022"  # カスミのニョロボン（ウォーターリング（水水無無）30。お互いの水以外の控えに 10）
MOLTRES = H.ROCKETS_MOLTRES  # R団のファイヤー（HP 60。［ふしちょう］: このカードが「きぜつ」したとき、使える。トラッシュから手札に加える）
ANSWERS = ("decline_all", "first_only", "second_only", "both_first", "both_second")


# ---------------------------------------------------------------- 盤面


def ring_board(key, *, them_bench=None, own_bench=None):
    """5 番。プレイヤー 0 のカスミのニョロボンが「ウォーターリング」を使う。プレイヤー 1 のバトル場（ダメージ 30）とベンチ（ダメージ 50）に R団のファイヤー。"""
    state = build_test_state([
        {"active": {"card": POLIWRATH, "evolved_from": [POLIWAG, POLIWHIRL], "energy": [H.WATER] * 4}, "bench": own_bench if own_bench is not None else [H.MACHOP],
         "deck": [H.WATER] * 10, "prizes": 3},
        {"active": {"card": MOLTRES, "damage": 30}, "bench": them_bench if them_bench is not None else [{"card": MOLTRES, "damage": 50}, H.MACHOP],
         "deck": [H.WATER] * 10, "prizes": 3},
    ], current_player=0, turn_number=5)
    return under(state, key)


def cards_of(state):
    """きぜつするファイヤーのカード（バトル場・ベンチの順）。"""
    them = state.players[1]
    return [them.active.card, them.bench[0].card]


def play(state, answer="both_first", mode=None):
    """「ウォーターリング」を使い、サイドを取り、ふしちょうの決定に ``answer`` で答え、バトル場に出す。"""
    kw = {} if mode is None else {"preflight": mode}
    active, bench = cards_of(state)
    plan = {"decline_all": [()], "first_only": [(active,), ()], "second_only": [(bench,), ()],
            "both_first": [(active,), (bench,)], "both_second": [(bench,), (active,)]}[answer]
    state = apply_kernel(state, UseAttack(0, 0), **kw)
    while state.decision is not None:
        d = state.decision
        choices = plan.pop(0) if d.kind == POST_KNOCKOUT_POWER else (d.options[0],)
        state = apply_kernel(state, ResolveDecision(d.player, d.id, choices), **kw)
    return state


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


def answers(state, done):
    return [(e["kind"], e["card"]) for e in done.log[len(state.log):] if e["kind"] in ("post_knockout_power_declared", "post_knockout_power_declined", "return_to_hand")]


class RegistrationTest(unittest.TestCase):
    def test_tr35_set_members_and_digests(self):
        spec = C.SETS[TR35]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr34 = C.SETS[TR34]
        self.assertEqual(len(tr34.members), 53)
        self.assertEqual(spec.members, tr34.members + ((CONV_ID, 1),))  # TR34@1 の 53 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR35])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (P32,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-20", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if P32 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr35(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(ring_board(key), P32), key)
        found = C.continuation_for(ring_board(TR35), P32)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), P32, P32))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_in_every_mode(self):
        for key in STRICT_SETS:
            for mode in (None,) + tuple(PREFLIGHT_MODES):
                with self.subTest(key=key, mode=mode):
                    T34.stops(self, ring_board(key), UseAttack(0, 0), P32, mode)


class AppliesTest(unittest.TestCase):
    def test_owner_chooses_the_order(self):
        """サイドのあと、持ち主（プレイヤー 1）が、2 枚のファイヤーから次に使うものを選ぶ。選んだカードを使い、残りは今までの 1 枚の決定。選ばなければ残りを使わない。"""
        for answer in ANSWERS:
            with self.subTest(answer=answer):
                state = ring_board(TR35)
                active, bench = cards_of(state)
                done = play(state, answer)
                [record] = records(done)
                self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, P32, P32))
                self.assertEqual((record["player"], list(record["cards"])), (1, [active, bench]))
                kinds = new_kinds(state, done)
                at = kinds.index("convention_applied")
                self.assertEqual(kinds[at - 1], "take_prize")
                self.assertTrue(kinds[at + 1].startswith("post_knockout_power_"))
                expected = {
                    "decline_all": [("post_knockout_power_declined", active), ("post_knockout_power_declined", bench)],
                    "first_only": [("post_knockout_power_declared", active), ("return_to_hand", active), ("post_knockout_power_declined", bench)],
                    "second_only": [("post_knockout_power_declared", bench), ("return_to_hand", bench), ("post_knockout_power_declined", active)],
                    "both_first": [("post_knockout_power_declared", active), ("return_to_hand", active), ("post_knockout_power_declared", bench), ("return_to_hand", bench)],
                    "both_second": [("post_knockout_power_declared", bench), ("return_to_hand", bench), ("post_knockout_power_declared", active), ("return_to_hand", active)],
                }[answer]
                self.assertEqual(answers(state, done), expected)
                returned = [card for kind, card in expected if kind == "return_to_hand"]
                self.assertEqual(sorted(c for c in done.players[1].hand if c in (active, bench)), sorted(returned))
                self.assertEqual(sorted(c for c in done.players[1].discard if c in (active, bench)), sorted({active, bench} - set(returned)))
                self.assertEqual(done.card_def(done.players[1].active.card).id, H.MACHOP)
                audited(self, done)

    def test_first_decision_offers_both_cards(self):
        state = ring_board(TR35)
        mid = apply_kernel(state, UseAttack(0, 0))
        while mid.decision.kind != POST_KNOCKOUT_POWER:
            mid = apply_kernel(mid, ResolveDecision(mid.decision.player, mid.decision.id, (mid.decision.options[0],)))
        d = mid.decision
        self.assertEqual((d.player, d.options, d.min_choices, d.max_choices, d.resume), (1, tuple(cards_of(state)), 0, 1, "post_knockout"))
        self.assertEqual(check_invariants(mid), [])
        audited(self, mid)

    def test_every_preflight_mode_gives_the_same_result(self):
        for answer in ANSWERS:
            with self.subTest(answer=answer):
                self.assertEqual(len({snap(play(ring_board(TR35), answer, mode)) for mode in PREFLIGHT_MODES}), 1)


class BoundaryTest(unittest.TestCase):
    def test_one_moltres_has_the_same_log_as_the_previous_set(self):
        """境界: ファイヤーが 1 匹（ベンチはワンリキー）なら、1 つ前の集合（TR34）・既定の集合と同じログで、記録はない。"""
        for answer in ("decline_all", "first_only"):
            with self.subTest(answer=answer):
                logs = []
                for key in (TR35, TR34, C.DEFAULT_SET):
                    state = ring_board(key, them_bench=[{"card": H.MACHOP, "damage": 50}, H.MACHOP])
                    plan = [()] if answer == "decline_all" else [(state.players[1].active.card,)]
                    state = apply_kernel(state, UseAttack(0, 0))
                    while state.decision is not None:
                        d = state.decision
                        state = apply_kernel(state, ResolveDecision(d.player, d.id, plan.pop(0) if d.kind == POST_KNOCKOUT_POWER else (d.options[0],)))
                    logs.append([dict(e) for e in state.log])
                self.assertEqual(logs[0], logs[1])
                self.assertEqual(logs[0], logs[2])
                self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])


class OtherStopsTest(unittest.TestCase):
    def test_other_owner_still_stops(self):
        """持ち主の違う候補（ワザを使ったプレイヤーのベンチのファイヤーも「ウォーターリング」できぜつする）は、TR35 でも P32 で止まる。"""
        for them_bench in ([{"card": MOLTRES, "damage": 50}, H.MACHOP], [H.MACHOP]):
            with self.subTest(them=len(them_bench)):
                T34.stops(self, ring_board(TR35, them_bench=them_bench, own_bench=[{"card": MOLTRES, "damage": 50}]), UseAttack(0, 0), P32)


class IntegrityTest(unittest.TestCase):
    def waiting(self):
        mid = apply_kernel(ring_board(TR35), UseAttack(0, 0))
        while mid.decision.kind != POST_KNOCKOUT_POWER:
            mid = apply_kernel(mid, ResolveDecision(mid.decision.player, mid.decision.id, (mid.decision.options[0],)))
        return mid

    def test_order_decision_needs_the_convention_and_matching_options(self):
        from dataclasses import replace
        mid = self.waiting()
        self.assertEqual(check_invariants(mid), [])
        strict = mid.clone()
        strict.conventions = C.registered_identity(TR34)
        self.assertNotEqual(check_invariants(strict), [])
        for label, change in (("options", lambda d: replace(d, options=d.options[:1])), ("max", lambda d: replace(d, max_choices=2)),
                              ("player", lambda d: replace(d, player=0))):
            with self.subTest(label=label):
                bad = mid.clone()
                bad.decision = change(bad.decision)
                self.assertNotEqual(check_invariants(bad), [])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr35(self):
        game = A.HostedGame(ring_board(TR35).clone())
        self.assertEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        game = A.HostedGame(ring_board(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_the_record_and_the_waiting_decision(self):
        done = play(ring_board(TR35), "both_second")
        mid = IntegrityTest().waiting()
        for state in (done, mid):
            report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
            self.assertEqual(report.status, "restored")
            self.assertEqual(report.state.conventions, C.registered_identity(TR35))
            self.assertEqual(snap(report.state), snap(state))
            self.assertEqual(len(records(report.state)), 1)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(mid)))
        d = report.state.decision
        after = apply_kernel(report.state, ResolveDecision(d.player, d.id, (d.options[1],)))
        self.assertEqual(after.decision.options, (d.options[0],))


class AuditTest(unittest.TestCase):
    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for answer in ANSWERS:
            done = play(ring_board(TR35), answer)
            self.assertEqual(s2a_problems(done), [])
            for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_cards", lambda log, i: log[i].pop("cards")),
                                  ("one_card", lambda log, i: log[i].update(cards=log[i]["cards"][:1])),
                                  ("same_card", lambda log, i: log[i].update(cards=[log[i]["cards"][0]] * 2)),
                                  ("wrong_card", lambda log, i: log[i].update(cards=[log[i]["cards"][0], 99])),
                                  ("bad_player", lambda log, i: log[i].update(player=2)), ("other_player", lambda log, i: log[i].update(player=0)),
                                  ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_TRANSPARENCY_COIN_ORDER", code="UNRESOLVED_TRANSPARENCY_COIN_ORDER")),
                                  ("wrong_version", lambda log, i: log[i].update(version=2)),
                                  ("no_knock_out", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "knock_out"]),
                                  ("no_answer", lambda log, i: log.pop(i + 1)),
                                  ("removed", lambda log, i: log.pop(i)), ("twice", lambda log, i: log.insert(i, dict(log[i])))):
                with self.subTest(answer=answer, label=label):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = play(ring_board(TR35))
        done.conventions = C.registered_identity(TR34)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = play(ring_board(TR35))
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr35-v0.284.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr35-v0.284.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR35[0], 1, C.PINNED_SET_DIGESTS[TR35], len(C.SETS[TR35].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["site"] for s in data["not_covered"]}, {"other_owner"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR35@1", P32, data["convention"]["digest"], data["set"]["digest"], "2026-12-20", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr35-v0.284.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
