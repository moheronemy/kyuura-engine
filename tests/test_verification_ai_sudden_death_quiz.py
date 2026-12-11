"""検証用 AI の道具の 2 つの修正（docs/vai-sudden-death-quiz-v0.250.md）。製品のコード・カードデータ・版は変えない。

- LogRangeTest: 観測の照合のログの位置を（区間の番号, 区間の中の位置）の組で比べ、区間の切り替え（サドンデスの始まり）を認め、欠け・重なり・逆行・区間の飛び越し・
  前後の位置との不一致は今までどおり view_entry_log_range にすること
- RecordTest: 本物の短い対戦の記録で、照合に問題がないこと・閲覧用記録の出来事を除く／重ねる／入れかえると view_entry_log_range になること・保存した記録の
  照らし直し（reverify_saved）が局の終わりの要約と同じ状態になること
- QuizValueTest: 範囲に上限のない quiz_height_answer の段だけ、100 cm の 1 つを作ること（段ごとの方式・組の列挙の両方）。ほかの決定の種類・100 を含まない範囲・
  小さな範囲は今までどおり
- QuizEngineTest: ［カツラのクイズ その1］の本物の盤面で、答える側の公開の入力契約から 100 cm を作り、check が valid・submit が受理されること
- DocumentTest: 文書の記録（修正・結果・seed の値を書かないこと）
"""

from __future__ import annotations

import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from kyuura_engine import adapter as A
from kyuura_engine.client_api import ClientHub
from kyuura_engine.decisions import QUIZ_HEIGHT_ANSWER
from tests.test_blaines_quiz_heights_v0_129 import HITMONCHAN, placed, quiz_board
from tests.test_verification_ai_observation import run
from tools.verification_ai import actions as B
from tools.verification_ai import observe as O
from tools.verification_ai.policies import UniformPolicy

REQ = {"contract": "kyuura-client-api", "format": 1}
BIG = 9007199254740991  # API の値の範囲の上限（上限のない答え）


def ev(segment, index):
    return {"segment": segment, "log_index": index}


def run_of(segment, start, stop):
    return [ev(segment, i) for i in range(start, stop)]


class LogRangeTest(unittest.TestCase):
    def test_accepted_shapes(self):
        cases = {
            "same_segment": ([0, 5], run_of(0, 5, 9), [0, 9]),
            "no_events": ([0, 5], [], [0, 5]),
            "sudden_death_start": ([0, 475], run_of(1, 0, 5), [1, 5]),  # 監査の 12 局の形（前の区間は 474 で尽き、新しい区間の 0〜4）
            "old_tail_then_new": ([0, 470], run_of(0, 470, 475) + run_of(1, 0, 3), [1, 3]),
            "old_tail_only": ([0, 470], run_of(0, 470, 475), [1, 0]),  # 新しい区間のログがまだない（今までも認めた形）
        }
        for name, (before, events, after) in cases.items():
            with self.subTest(name):
                self.assertTrue(O.log_range_ok(before, events, after))

    def test_rejected_shapes(self):
        cases = {
            "gap": ([0, 5], [ev(0, 5), ev(0, 7)], [0, 8]),
            "duplicate": ([0, 5], [ev(0, 5), ev(0, 5), ev(0, 6)], [0, 7]),
            "backward": ([0, 5], [ev(0, 5), ev(0, 4)], [0, 5]),
            "late_start": ([0, 5], run_of(0, 6, 8), [0, 8]),
            "early_start": ([0, 5], run_of(0, 4, 8), [0, 8]),
            "skip_segment": ([0, 5], run_of(2, 0, 3), [2, 3]),
            "new_segment_not_from_zero": ([0, 5], run_of(1, 1, 3), [1, 3]),
            "back_to_old_segment": ([1, 3], [ev(1, 3), ev(0, 0)], [0, 1]),
            "end_short": ([0, 5], run_of(0, 5, 8), [0, 9]),
            "end_long": ([0, 5], run_of(0, 5, 8), [0, 7]),
            "gap_inside_new_segment": ([0, 475], [ev(1, 0), ev(1, 2)], [1, 3]),
            "no_events_moved": ([0, 5], [], [0, 6]),
            "no_events_segment_change": ([0, 5], [], [1, 0]),  # 出来事のない項目で区間だけ変わる形は認めない（今までと同じ）
            "after_two_segments_ahead": ([0, 5], run_of(0, 5, 7), [2, 0]),
        }
        for name, (before, events, after) in cases.items():
            with self.subTest(name):
                self.assertFalse(O.log_range_ok(before, events, after))


class RecordTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="vai-sdq-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def parts(self, name="search"):
        _result, rec, _files = run(name)
        rows = json.loads(json.dumps(rec.rows))
        records = {k: json.loads(json.dumps(rec._records[k].data)) for k in ("0", "1", "spectator")}
        expected = {O.viewer_key(v): rec._entries[v] for v in O.VIEWERS}
        return rec, rows, records, expected

    def test_real_record_has_no_problems(self):
        rec, rows, records, expected = self.parts()
        self.assertEqual(O.verify_view_records(rows, records, expected)["problems"], [])
        self.assertEqual(rec.summary()["status"], O.COMPLETE)

    def update_entry(self, records, key="spectator"):
        """出来事が 3 つ以上ある更新の項目（閲覧者の鍵の記録の中の番号）。"""
        entries = records[key]["entries"]
        return next(i for i, e in enumerate(entries) if e["kind"] == O.KIND_UPDATE and len(e["events"]) >= 3)

    def test_tampered_events_are_detected(self):
        changes = {
            "drop_middle": lambda evs: evs.pop(1),
            "repeat_first": lambda evs: evs.insert(1, copy.deepcopy(evs[0])),
            "swap": lambda evs: evs.__setitem__(slice(0, 2), [evs[1], evs[0]]),
        }
        for name, change in changes.items():
            with self.subTest(name):
                _rec, rows, records, expected = self.parts()
                change(records["spectator"]["entries"][self.update_entry(records)]["events"])
                problems = O.verify_view_records(rows, records, expected)["problems"]
                self.assertEqual([(p["code"], p["viewer"]) for p in problems],  # 閲覧用記録の形の検査も、出来事の番号の並びの崩れを別に数える
                                 [("view_entry_log_range", "spectator"), ("view_record_structure", "spectator")])

    def test_reverify_saved_matches_the_game_end_summary(self):
        _result, rec, files = run("search")
        adir = self.tmp / "attempt-001"
        for name, data in files.items():
            (adir / name).parent.mkdir(parents=True, exist_ok=True)
            (adir / name).write_bytes(data)
        got = O.reverify_saved(adir)
        self.assertEqual((got["saved_status"], got["status"], got["problems_total"]), (O.COMPLETE, O.COMPLETE, 0))
        self.assertEqual(got["problem_codes"], rec.summary()["problem_codes"])

    def test_reverify_saved_reports_a_real_gap(self):
        _result, _rec, files = run("search")
        adir = self.tmp / "attempt-002"
        for name, data in files.items():
            (adir / name).parent.mkdir(parents=True, exist_ok=True)
            (adir / name).write_bytes(data)
        path = adir / "observe" / "view-0.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        entry = self.update_entry({"0": data}, "0")
        data["entries"][entry]["events"].pop(1)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        got = O.reverify_saved(adir)
        self.assertEqual((got["status"], got["problem_codes"]), (O.INCONSISTENT, {"inconsistent:view_entry_log_range": 1, "inconsistent:view_record_structure": 1}))


def quiz_stage(**range_):
    return {"stage": 1, "input": "choose_value", "meaning": "value", "decision_kind": QUIZ_HEIGHT_ANSWER, "name": "ポリゴン2", "order": "not_applicable",
            "count": {"min": 1, "max": 1}, "range": {"min": 1, "max": BIG, "unit": "cm", **range_}}


class QuizValueTest(unittest.TestCase):
    def build(self, stages):
        return B.build_choices(stages, UniformPolicy("quiz"), {"candidate": {"kind": "answer_decision"}}, B.DEEP_PROCESSABILITY)

    def test_unbounded_height_answer_is_100(self):
        choices, picks, meaning = self.build([quiz_stage()])
        self.assertEqual((choices, meaning, [p["items"] for p in picks]), ([100], [{"stage": 1, "value": 100}], [1]))
        self.assertEqual(B.enumerate_inputs([quiz_stage()], kind="answer_decision"), [([100], [{"stage": 1, "value": 100}])])

    def test_other_large_ranges_stay_unbuildable(self):
        cases = {"other_kind": dict(quiz_stage(), decision_kind="select_counter_count"), "no_kind": {k: v for k, v in quiz_stage().items() if k != "decision_kind"},
                 "100_outside": quiz_stage(min=101)}
        for name, stage in cases.items():
            with self.subTest(name):
                with self.assertRaises(B.Unbuildable) as built:
                    self.build([stage])
                self.assertEqual(built.exception.reason, "range_too_large")
                with self.assertRaises(B.Unbuildable) as listed:
                    B.enumerate_inputs([stage], kind="answer_decision")
                self.assertEqual(listed.exception.reason, "range_too_large")

    def test_small_and_empty_ranges_are_unchanged(self):
        small = quiz_stage(max=3)
        self.assertEqual([c for c, _m in B.enumerate_inputs([small], kind="answer_decision")], [[1], [2], [3]])
        self.assertIn(self.build([small])[0], [[1], [2], [3]])
        empty = quiz_stage(min=5, max=4)
        self.assertEqual(B.enumerate_inputs([empty], kind="answer_decision"), [])
        with self.assertRaises(B.Unbuildable) as built:
            self.build([empty])
        self.assertEqual(built.exception.reason, "empty_range")


class QuizEngineTest(unittest.TestCase):
    def test_tool_answer_is_checked_and_accepted(self):
        state = placed(quiz_board(), HITMONCHAN)  # エビワラー（140 cm）を置いた。答えるのはプレイヤー 1
        self.assertEqual((state.decision.kind, state.decision.player), (QUIZ_HEIGHT_ANSWER, 1))
        me = ClientHub(A.HostedGame(state)).player(1)
        cands = me.handle({**REQ, "type": "candidates"})["response"]
        candidate = next(c for c in cands["candidates"] if c["kind"] == "answer_decision")
        handle = {"game": cands["game"], "revision": cands["revision"], "candidate": candidate["id"]}
        stages = me.handle({**REQ, "type": "inputs", **handle})["response"]["stages"]
        self.assertEqual((stages[0]["decision_kind"], stages[0]["range"]["min"]), (QUIZ_HEIGHT_ANSWER, 1))
        choices, _picks, _meaning = B.build_choices(stages, UniformPolicy("quiz"), {"candidate": candidate}, B.DEEP_PROCESSABILITY)
        self.assertEqual(choices, [100])
        checked = me.handle({**REQ, "type": "check", **handle, "choices": choices})["response"]
        self.assertTrue(checked["valid"])
        submitted = me.handle({**REQ, "type": "submit", **handle, "choices": choices, "operation_id": "sdq-quiz-1"})
        self.assertEqual((submitted["ok"], submitted["outcome"], submitted["result"]["outcome"]), (True, "accepted", "accepted"))


class DocumentTest(unittest.TestCase):
    def test_document_records_the_fixes_and_results(self):
        text = (Path(__file__).resolve().parent.parent / "docs" / "vai-sudden-death-quiz-v0.250.md").read_text(encoding="utf-8")
        for phrase in ("log_range_ok", "verify_view_records", "reverify_saved", "LARGE_RANGE_VALUES", "quiz_height_answer", "100 cm", "range_too_large",
                       "view_entry_log_range", "c2c9dfb", "eb29c5a", "vai-sdq250-run", "PYTHONPYCACHEPREFIX", "160 件", "LB1"):
            self.assertIn(phrase, text)
        self.assertEqual(O.log_range_ok.__module__, O.__name__)
        self.assertEqual(B.LARGE_RANGE_VALUES, {QUIZ_HEIGHT_ANSWER: 100})
        self.assertNotRegex(text, r"(?<![0-9a-f])91[0-9]{2}(?![0-9a-f])")  # seed の値を公開の文書に書かない
        self.assertNotIn("\r", text)
        self.assertNotIn("は変わらない", text)


if __name__ == "__main__":
    unittest.main()
