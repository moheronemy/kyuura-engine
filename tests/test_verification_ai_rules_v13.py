"""検証用 AI の試験の方策 rules-v13 のテスト（docs/failed-input-reselection-rules-v13-v0.254.md）。

rules-v13 は rules-v12 に、同じ局面で続行可能な失敗（check の invalid・submit の refused・continuable の submit の rejected）をした（候補, 入力）を
選び直さない規則を加える。構築盤面（エンジンの状態から始める ``FixtureRunner``）と、本人の入口の応答を差し替える包み（エンジンの判定は変えない。
失敗の応答の形は 0.254.0 の全デッキ監査の記録と同じ）で次を確かめる。

- check の失敗（CANDIDATE_NOT_EXECUTABLE）: 入力が 1 つの候補を除き、次の優先順位の候補へ移る。代わりが番を終えることだけなら番を終える。
  rules-v12 は同じ入力を選び直して no_progress になる。最初の失敗までの試みの列は rules-v12 と同じ
- 同じ候補に未試行の入力があれば、その入力で選び直す（失敗済みの入力は送らない）
- submit の拒否（未対応・continuable）・submit の refused も同じ。続行できない拒否は、その時点で止める
- 受理で次の局面へ進めば、失敗済みの入力を評価し直す
- 選べる候補がすべて失敗済み（番を終える候補もない・失敗した）なら、送らずに理由を記録して止める
- 失敗のない盤面の試みの列は rules-v12 と同じ
"""

from __future__ import annotations

import dataclasses
import json
import unittest

from kyuura_engine import conventions as C
from tests.helpers import build_test_state
from tests.test_verification_ai_rules_v12 import ATTACK as V12_ATTACK, PARALYZED as V12_PARALYZED
from tools.verification_ai import batch as B
from tools.verification_ai import runner as V
from tools.verification_ai.fixtures_observe import FixtureRunner
from tools.verification_ai.policies import (FAILED_INPUT_RESELECTION, FAILED_STAGES, RULES13_DISTRIBUTION, RULES13_VERSION,
                                            EnergyTransTurnCapRulePolicy, FailedInputRulePolicy)

BUL, G, F = "PMCG1-001", "PMCG1-097", "PMCG1-102"
CONTRACT = {"contract": "kyuura-client-api", "format": 1}
NOT_EXECUTABLE = {"code": "CANDIDATE_NOT_EXECUTABLE", "message": "選んだものは、今の規約集合と実装では処理できない（ゲーム上の禁止ではない）"}


def board_state(seat0, seat1):
    s = build_test_state([seat0, seat1], turn_number=7)
    return dataclasses.replace(s, conventions=C.registered_identity(C.parse_key("CS-KYUURA-PLAY-TR8@1")))


def side(active, bench=(), hand=()):
    return {"active": active, "bench": list(bench), "hand": list(hand), "deck": [F] * 10, "prizes": 6}


OPPONENT = side({"card": BUL}, [{"card": BUL}])
# 候補: エネルギー（手札の草。バトル場・控えの 2 つ）・ワザ（やどりぎのタネ）・にげる（草 2 枚のどちらか）・番を終える
BOARD = (side({"card": BUL, "energy": [G, G]}, [{"card": BUL, "energy": [G]}], hand=[G]), OPPONENT)
NO_HAND = (side({"card": BUL, "energy": [G, G]}, [{"card": BUL, "energy": [G]}]), OPPONENT)


class Failing:
    """本人（席 0）の入口の check・submit の応答を、``rule`` が返す失敗の応答に差し替える（ほかの要求と席 1・ホストはそのまま）。"""

    def __init__(self, actor, inner, rule):
        self.actor, self.inner, self.rule = actor, inner, rule
        self.accepted = 0
        self.injected: list[tuple[str, str]] = []

    def _read(self, kind, **fields):
        return self.inner.handle({**CONTRACT, "type": kind, **fields})

    def candidate(self, req):
        for c in self._read("candidates")["response"]["candidates"]:
            if c["id"] == req["candidate"]:
                return c
        raise AssertionError("候補がない")

    def options(self, req):
        answer = self._read("inputs", game=req["game"], revision=req["revision"], candidate=req["candidate"])
        table = {o["id"]: o for s in answer["response"]["stages"] for o in s.get("options") or []}
        return [table.get(x, {}) for x in req.get("choices") or []]

    def handle(self, req):
        kind = req.get("type")
        if self.actor == 0 and kind in ("check", "submit") and "candidate" in req:
            fake = self.rule(kind, self.candidate(req), req, self)
            if fake is not None:
                self.injected.append((kind, fake["type"]))
                return fake
        answer = self.inner.handle(req)
        if kind == "submit" and answer.get("outcome") == "accepted":
            self.accepted += 1
        return answer


def check_invalid():
    return {**CONTRACT, "ok": True, "refetch_required": False, "response": {"refusal": dict(NOT_EXECUTABLE), "valid": False}, "type": "check"}


def submit_rejected(continuable=True):
    return {**CONTRACT, "type": "submit", "ok": True, "outcome": "rejected", "refetch_required": False, "refusal": None, "error": None,
            "result": {"case_id": "UNSUPPORTED_MIRROR_MOVE_ATTACK", "case_status": "identified", "category": "unsupported", "continuable": continuable,
                       "diagnostic_id": "UNSUPPORTED_MIRROR_MOVE_ATTACK", "halt": None, "message": "この操作・効果は、このエンジンがまだ処理できません。",
                       "outcome": "rejected", "role": "actor", "stage": "turn_action", "status": "in_progress"}}


def submit_refused():
    return {**CONTRACT, "type": "submit", "ok": True, "outcome": "refused", "refetch_required": True, "refusal": dict(NOT_EXECUTABLE), "result": None,
            "error": None}


def fail_kinds(*kinds, on="check", fake=check_invalid):
    def rule(kind, cand, req, w):
        return fake() if kind == on and cand["kind"] in kinds else None
    return rule


def run_board(spec, version, rule=None, seed=1, limits=None, until=None):
    cfg = V.Config(policy="rules", rules_version=version, policy_seed=seed, host_seed=seed, profile="deep",
                   limits=limits or V.Limits(operations=300, accepted=150, turns=2, seconds=60.0), run_id=f"t13-{version}-{seed}")
    wrappers = {}

    def wrap(actor, endpoint):
        if rule is None:
            return endpoint
        wrappers[actor] = Failing(actor, endpoint, rule)
        return wrappers[actor]

    result = FixtureRunner(board_state(*spec), cfg, wrap_endpoint=wrap,
                           until=until or (lambda r, e: r.game.state.current_player != 0)).run()
    result["_wrapper"] = wrappers.get(0)
    return result


def attempts(result, actor=0):
    return [e for e in result["trace"] if e.get("type") == "attempt" and e.get("actor") == actor]


def outcome(e):
    return (e.get("submit") or {}).get("outcome")


def failed(e):
    return (e.get("check") and not e["check"]["response"]["valid"]) or outcome(e) in ("rejected", "refused")


def shape(e):
    return (e["candidate"].get("kind"), json.dumps(e.get("meaning"), sort_keys=True, ensure_ascii=False), e.get("build"), outcome(e))


def signatures_by_episode(a):
    seen: dict[int, list[str]] = {}
    for e in a:
        if e.get("build") == "ok" and (e.get("check") is not None):
            seen.setdefault(e["episode"], []).append(json.dumps([e["candidate"]["kind"], e["meaning"]], sort_keys=True, ensure_ascii=False))
    return seen


def counts(result, actor="0"):
    return result["policies"][actor]["loop"]["counts"]


def first_failure(a):
    return next(i for i, e in enumerate(a) if failed(e))


SEEDS = (1, 2, 3, 4)


class CheckInvalidTest(unittest.TestCase):
    """check の失敗（ワザ・にげるのすべての入力）: 失敗済みを除いて次の候補へ移り、最後は番を終える。"""

    rule = staticmethod(fail_kinds("use_attack", "retreat"))

    def test_v13_moves_on_and_ends_the_turn(self):
        for seed in SEEDS:
            r = run_board(BOARD, 13, self.rule, seed)
            a = attempts(r)
            self.assertEqual(r["termination"]["class"], "script_complete", seed)
            self.assertEqual((a[-1]["candidate"]["kind"], outcome(a[-1])), ("end_turn", "accepted"), seed)
            self.assertIn(":failed_excluded", a[-1]["candidate_reason"], seed)
            for episode, sigs in signatures_by_episode(a).items():
                self.assertEqual(len(sigs), len(set(sigs)), (seed, episode))  # 同じ局面で同じ入力を 2 回送らない（check を含む）
            self.assertFalse(any(e.get("build") == "ok_already_tried" for e in a), seed)
            retreats = [e for e in a if e["candidate"]["kind"] == "retreat" and e.get("check")]
            self.assertGreaterEqual(len(retreats), 2, seed)  # にげるの別の入力（別の草）も試した
            self.assertTrue(all(e["failed_input"]["stage"] == "check_invalid" for e in a if failed(e)), seed)
            self.assertEqual(sorted({e["failed_input"]["all_failed"] for e in retreats}), [False, True], seed)
            c = counts(r)
            self.assertEqual(c.get("failed_recorded:check_invalid"), sum(1 for e in a if failed(e)), seed)
            self.assertGreaterEqual(c.get("failed_choices_excluded", 0), 1, seed)

    def test_v12_repeats_and_shares_the_prefix(self):
        for seed in SEEDS:
            v12, v13 = run_board(BOARD, 12, self.rule, seed), run_board(BOARD, 13, self.rule, seed)
            self.assertEqual((v12["termination"]["class"], v12["termination"]["detail"]["reason"]), ("no_progress", "draws_per_position"), seed)
            a12, a13 = attempts(v12), attempts(v13)
            self.assertTrue(any(e.get("build") == "ok_already_tried" for e in a12), seed)
            self.assertTrue(all("failed_input" not in e for e in a12), seed)  # rules-v12 の試みの行は今までの形
            k = first_failure(a13)
            self.assertEqual(k, first_failure(a12), seed)
            self.assertEqual([shape(e) for e in a13[:k + 1]], [shape(e) for e in a12[:k + 1]], seed)  # 最初の失敗までは同じ


class OtherInputTest(unittest.TestCase):
    """同じ候補に未試行の入力があれば、その入力で選び直す。"""

    def test_other_energy_for_retreat(self):
        def rule(kind, cand, req, w):
            if kind != "check":
                return None
            if cand["kind"] == "use_attack":
                return check_invalid()
            if cand["kind"] == "retreat" and not w.injected_retreat:  # にげるの最初の入力だけ失敗
                w.injected_retreat = True
                return check_invalid()
            return None

        for seed in SEEDS:
            def wrapped_rule(kind, cand, req, w):
                if not hasattr(w, "injected_retreat"):
                    w.injected_retreat = False
                return rule(kind, cand, req, w)

            r = run_board(BOARD, 13, wrapped_rule, seed)
            a = attempts(r)
            retreats = [e for e in a if e["candidate"]["kind"] == "retreat" and e.get("check")]
            self.assertEqual([outcome(e) for e in retreats[:2]], [None, "accepted"], seed)  # 最初の局面の 2 回（受理のあとの局面のにげるは対象の外）
            self.assertEqual(retreats[0]["episode"], retreats[1]["episode"], seed)
            self.assertNotEqual(retreats[0]["meaning"], retreats[1]["meaning"], seed)
            self.assertEqual(retreats[1]["refused_filter"]["result"], "chosen_from_remaining", seed)
            self.assertFalse(retreats[0]["failed_input"]["all_failed"], seed)
            self.assertEqual(r["termination"]["class"], "script_complete", seed)


class SubmitFailureTest(unittest.TestCase):
    """submit の拒否（未対応・continuable）と refused も同じ。続行できない拒否は、その時点で止める。"""

    def test_rejected_continuable(self):
        rule = fail_kinds("use_attack", on="submit", fake=submit_rejected)
        for seed in SEEDS:
            v12, v13 = run_board(NO_HAND, 12, rule, seed), run_board(NO_HAND, 13, rule, seed)
            self.assertEqual((v12["termination"]["class"], v12["termination"]["detail"]["reason"]), ("no_progress", "draws_per_position"), seed)
            a = attempts(v13)
            self.assertEqual(v13["termination"]["class"], "script_complete", seed)
            self.assertEqual((a[-1]["candidate"]["kind"], outcome(a[-1])), ("end_turn", "accepted"), seed)
            rejected = [e for e in a if outcome(e) == "rejected"]
            self.assertTrue(rejected, seed)
            for e in rejected:
                self.assertEqual((e["failed_input"]["stage"], e["failed_input"]["result"], e["failed_input"]["category"]),
                                 ("submit_rejected", "recorded", "unsupported"), seed)
            per_episode = {}
            for e in rejected:
                per_episode[e["episode"]] = per_episode.get(e["episode"], 0) + 1
            self.assertTrue(all(n == 1 for n in per_episode.values()), (seed, per_episode))  # 入力が 1 つのワザは局面ごとに 1 回だけ送る
            k = first_failure(a)
            self.assertEqual([shape(e) for e in a[:k + 1]], [shape(e) for e in attempts(v12)[:k + 1]], seed)

    def test_refused(self):
        rule = fail_kinds("use_attack", on="submit", fake=submit_refused)
        for seed in SEEDS:
            r = run_board(NO_HAND, 13, rule, seed)
            a = attempts(r)
            self.assertEqual(r["termination"]["class"], "script_complete", seed)
            refused = [e for e in a if outcome(e) == "refused"]
            self.assertTrue(refused and all(e["failed_input"]["stage"] == "submit_refused" for e in refused), seed)
            self.assertEqual(a[-1]["candidate"]["kind"], "end_turn", seed)

    def test_not_continuable_stops_at_once(self):
        rule = fail_kinds("use_attack", on="submit", fake=lambda: submit_rejected(continuable=False))
        for seed in SEEDS:
            r = run_board(NO_HAND, 13, rule, seed)
            a = attempts(r)
            self.assertEqual((r["termination"]["class"], r["termination"]["detail"]["reason"]), ("no_progress", "rejected_not_continuable"), seed)
            self.assertEqual(r["termination"]["detail"]["attempt"], a[-1]["n"], seed)  # 拒否した試みで止める（選び直さない）
            self.assertEqual((outcome(a[-1]), a[-1]["failed_input"]["result"]), ("rejected", "stop:not_continuable"), seed)
            self.assertEqual(counts(r).get("failed_not_continuable"), 1, seed)


class ReevaluationTest(unittest.TestCase):
    """受理で次の局面へ進めば、失敗済みの入力を評価し直す。"""

    def test_attach_failed_then_accepted_after_retreat(self):
        def rule(kind, cand, req, w):
            if kind != "check":
                return None
            if cand["kind"] == "use_attack":
                return check_invalid()
            if cand["kind"] == "attach_energy" and w.accepted == 0:  # 最初の局面だけエネルギーの check が失敗
                return check_invalid()
            return None

        for seed in SEEDS:
            r = run_board(BOARD, 13, rule, seed)
            a = attempts(r)
            attach = [e for e in a if e["candidate"]["kind"] == "attach_energy" and e.get("check")]
            first_episode = attach[0]["episode"]
            in_first = [e for e in attach if e["episode"] == first_episode]
            self.assertEqual(len(in_first), 2, seed)  # 2 つの入力（バトル場・控え）を両方試して、候補を除いた
            self.assertTrue(all(outcome(e) is None for e in in_first), seed)
            self.assertTrue(in_first[-1]["failed_input"]["all_failed"], seed)
            later = [e for e in attach if e["episode"] > first_episode]
            self.assertTrue(later and outcome(later[0]) == "accepted", seed)  # 次の局面で同じ候補を評価し直して受理
            between = [e for e in a if first_episode < e["episode"] < later[0]["episode"] or e["episode"] == first_episode]
            self.assertTrue(any(outcome(e) == "accepted" for e in between), seed)  # あいだに別の操作の受理がある
            self.assertEqual(r["termination"]["class"], "script_complete", seed)


class ExhaustedTest(unittest.TestCase):
    """選べる候補がすべて失敗済みなら、送らずに理由を記録して止める。"""

    def test_all_candidates_failed(self):
        rule = fail_kinds("attach_energy", "use_attack", "retreat", "end_turn")
        for seed in SEEDS:
            v12, v13 = run_board(BOARD, 12, rule, seed), run_board(BOARD, 13, rule, seed)
            self.assertEqual(v12["termination"]["detail"]["reason"], "draws_per_position", seed)
            detail = v13["termination"]["detail"]
            self.assertEqual((v13["termination"]["class"], detail["reason"]), ("no_progress", "failed_alternatives_exhausted"), seed)
            self.assertEqual(sorted(detail["exhausted"]), ["attach_energy", "end_turn", "retreat", "use_attack"], seed)
            a = attempts(v13)
            self.assertEqual(a[-1]["build"], "failed_alternatives_exhausted", seed)
            self.assertTrue(a[-1]["candidate_reason"].startswith("rule13:failed_alternatives_exhausted4"), seed)
            self.assertEqual(v13["counters"]["operations"], 0, seed)  # 何も送っていない
            self.assertLess(len(a), len(attempts(v12)), seed)


class SameAsV12Test(unittest.TestCase):
    """失敗のない盤面の試みの列は rules-v12 と同じ。"""

    def test_boards_without_failures(self):
        for spec in (BOARD, V12_ATTACK, V12_PARALYZED):
            for seed in SEEDS:
                v12, v13 = run_board(spec, 12, None, seed), run_board(spec, 13, None, seed)
                a12, a13 = attempts(v12), attempts(v13)
                self.assertFalse(any(failed(e) for e in a13), seed)
                self.assertEqual([shape(e) for e in a13], [shape(e) for e in a12], seed)
                self.assertEqual([e["candidate_reason"] for e in a13], [e["candidate_reason"] for e in a12], seed)
                self.assertEqual(v13["termination"]["class"], v12["termination"]["class"], seed)


ATTACK_CAND = {"kind": "use_attack", "pokemon": {"pokemon": 1}}
RETREAT = {"kind": "retreat"}
END = {"kind": "end_turn"}


class PolicyUnitTest(unittest.TestCase):
    def policy(self):
        p = FailedInputRulePolicy("s")
        p.begin_episode()
        return p

    def test_records_and_exhausts(self):
        p = self.policy()
        r = p.input_failed(RETREAT, "a", "check_invalid", NOT_EXECUTABLE, ["a", "b"])
        self.assertEqual((r["result"], r["remaining"], r["all_failed"], r["code"]), ("recorded", 1, False, "CANDIDATE_NOT_EXECUTABLE"))
        self.assertEqual(p.refused_signatures(RETREAT), frozenset({"a"}))
        self.assertEqual(p.choose("candidate", [RETREAT, END], {})[1], "rule7:priority5:retreat")  # 未試行の入力があるうちは候補を除かない
        r = p.input_failed(RETREAT, "b", "check_invalid", NOT_EXECUTABLE, ["a", "b"])
        self.assertTrue(r["all_failed"])
        self.assertEqual(p.choose("candidate", [RETREAT, END], {}), (1, "rule7:priority6:end_turn:failed_excluded1"))
        self.assertEqual(p.last_exhausted, ["retreat"])
        self.assertFalse(p.alternatives_exhausted)

    def test_unknown_count_does_not_exclude(self):
        p = self.policy()
        self.assertIsNone(p.input_failed(ATTACK_CAND, "x", "submit_refused", NOT_EXECUTABLE, None)["all_failed"])
        self.assertEqual(p.choose("candidate", [ATTACK_CAND, END], {})[0], 0)

    def test_not_continuable_is_not_recorded(self):
        p = self.policy()
        r = p.input_failed(ATTACK_CAND, "x", "submit_rejected", {"category": "unsupported", "continuable": False}, ["x"])
        self.assertEqual(r["result"], "stop:not_continuable")
        self.assertEqual(p.refused_signatures(ATTACK_CAND), frozenset())

    def test_forced_and_reset(self):
        p = self.policy()
        p.input_failed(ATTACK_CAND, "x", "submit_rejected", {"category": "unsupported", "continuable": True}, ["x"])
        index, reason = p.choose("candidate", [ATTACK_CAND], {})
        self.assertEqual((index, reason, p.alternatives_exhausted), (0, "rule13:failed_alternatives_exhausted1", True))
        info = p.begin_episode()  # 受理・新しい決定で次の局面
        self.assertEqual(info["failed_inputs_cleared"], 1)
        self.assertEqual(p.choose("candidate", [ATTACK_CAND, END], {})[0], 0)
        self.assertFalse(p.alternatives_exhausted)

    def test_unknown_stage(self):
        with self.assertRaises(ValueError):
            self.policy().input_failed(END, "x", "build", None, ["x"])


class WiringTest(unittest.TestCase):
    def test_policy_identity(self):
        p = FailedInputRulePolicy("s")
        self.assertEqual((p.version, p.distribution, RULES13_VERSION), (13, RULES13_DISTRIBUTION, 13))
        self.assertEqual(p.failed_input_reselection, FAILED_INPUT_RESELECTION)
        self.assertEqual(FAILED_STAGES, ("check_invalid", "submit_refused", "submit_rejected"))
        summary = p.loop_summary()
        self.assertIn("failed_input_reselection", summary)
        self.assertIn("energy_trans_turn_cap", summary)  # rules-v12 の規則はそのまま
        self.assertFalse(hasattr(EnergyTransTurnCapRulePolicy("s"), "input_failed"))

    def test_mode_and_factory(self):
        self.assertEqual(B.MODES["rules-v13"], {"policy": "rules", "rules_version": 13, "repeat_threshold": 2})
        self.assertEqual(B.MODES["rules-v12"], {"policy": "rules", "rules_version": 12, "repeat_threshold": 2})
        self.assertEqual(B.TOOL_VERSION, 25)  # 25: rules-v14（旧の期待は 24）
        config = V.Config(policy="rules", rules_version=13, repeat_threshold=2, policy_seed=1, host_seed=1, game_seed=1)
        self.assertIsInstance(V.make_policies(config)[0], FailedInputRulePolicy)
        config12 = V.Config(policy="rules", rules_version=12, repeat_threshold=2, policy_seed=1, host_seed=1, game_seed=1)
        self.assertNotIsInstance(V.make_policies(config12)[0], FailedInputRulePolicy)


if __name__ == "__main__":
    unittest.main()
