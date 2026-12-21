"""The timing wrapper must retain failures, fixture handling and test order."""

import io
import json
import multiprocessing
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

from tools.test_runner import (TimedResult, iter_tests, merge, module_groups, print_unittest_summary,
                               run_parallel, schedule, timed_suite)


class TimingRunnerTest(unittest.TestCase):
    def test_module_fixtures_and_explicit_test_order_match_unittest(self):
        events = []
        modules = {}
        classes = []
        for name in ("timing_fixture_a", "timing_fixture_b"):
            module = ModuleType(name)
            module.setUpModule = lambda name=name: events.append((name, "setup"))
            module.tearDownModule = lambda name=name: events.append((name, "teardown"))
            modules[name] = module
            classes.append(type("Example", (unittest.TestCase,), {
                "__module__": name,
                "test_example": lambda self, name=name: events.append((name, "test")),
            }))

        def suite():
            return unittest.TestSuite(cls("test_example") for cls in (classes[0], classes[1], classes[0]))

        with patch.dict(sys.modules, modules):
            standard = unittest.TextTestRunner(stream=io.StringIO()).run(suite())
            expected = events[:]
            events.clear()
            measured = unittest.TextTestRunner(stream=io.StringIO(), resultclass=TimedResult).run(timed_suite(suite()))
        self.assertTrue(standard.wasSuccessful() and measured.wasSuccessful())
        self.assertEqual(events, expected)
        self.assertEqual(len(measured.module_times), 3)

    def test_shared_fixtures_run_once_and_teardown_is_included(self):
        events = []

        class Example(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                events.append("setup")

            def test_a(self):
                events.append("a")

            def test_b(self):
                events.append("b")

            @classmethod
            def tearDownClass(cls):
                events.append("teardown")

        suite = unittest.TestLoader().loadTestsFromTestCase(Example)
        expected_ids = [test.id() for test in iter_tests(suite)]
        wrapped = timed_suite(suite)
        self.assertEqual([test.id() for test in iter_tests(wrapped)], expected_ids)
        result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=TimedResult).run(wrapped)
        self.assertTrue(result.wasSuccessful())
        self.assertEqual(events, ["setup", "a", "b", "teardown"])
        self.assertEqual(len(result.test_times), 2)
        self.assertEqual(len(result.module_times), 1)
        self.assertGreaterEqual(result.module_times[0]["seconds"], sum(t["seconds"] for t in result.test_times))

    def test_fixture_error_is_a_failure_even_when_no_test_starts(self):
        class Broken(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                raise RuntimeError("fixture failed")

            def test_unreachable(self):
                self.fail("must not run")

        result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=TimedResult).run(
            timed_suite(unittest.TestLoader().loadTestsFromTestCase(Broken)))
        self.assertFalse(result.wasSuccessful())
        self.assertEqual((result.testsRun, len(result.errors)), (0, 1))
        self.assertEqual(len(result.module_times), 1)

    def test_failure_skip_and_subtest_results_are_preserved(self):
        class Example(unittest.TestCase):
            def test_failure(self):
                with self.subTest(value=1):
                    self.fail("expected failure in the runner's own fixture")

            @unittest.skip("test fixture")
            def test_skip(self):
                pass

        result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=TimedResult).run(
            timed_suite(unittest.TestLoader().loadTestsFromTestCase(Example)))
        self.assertFalse(result.wasSuccessful())
        self.assertEqual((result.testsRun, len(result.failures), len(result.skipped)), (2, 1, 1))
        self.assertEqual(len(result.test_times), 2)


@unittest.skipUnless("fork" in multiprocessing.get_all_start_methods(), "--jobs needs fork")
class ParallelRunnerTest(unittest.TestCase):
    """--jobs must give the same outcomes as the serial runner, module fixtures included."""

    def fixture_modules(self, log):
        def note(*words):
            with open(log, "a", encoding="utf-8") as f:
                f.write(" ".join((str(os.getpid()),) + words) + "\n")

        modules, classes = {}, []
        for name in ("par_fixture_a", "par_fixture_b", "par_fixture_c"):
            module = ModuleType(name)
            module.setUpModule = lambda name=name: note(name, "setup")
            module.tearDownModule = lambda name=name: note(name, "teardown")
            modules[name] = module

        def passing(self):
            note(type(self).__module__, "test")

        def failing(self):
            self.fail("expected failure in the runner's own fixture")

        def broken_setup(cls):
            raise RuntimeError("fixture failed")

        classes.append(type("Pass", (unittest.TestCase,), {"__module__": "par_fixture_a", "test_one": passing,
                                                             "test_two": passing,
                                                             "test_skip": unittest.skip("fixture")(passing)}))
        classes.append(type("Fail", (unittest.TestCase,), {"__module__": "par_fixture_b", "test_fail": failing,
                                                             "test_pass": passing}))
        classes.append(type("Broken", (unittest.TestCase,), {"__module__": "par_fixture_c",
                                                               "setUpClass": classmethod(broken_setup),
                                                               "test_unreachable": failing}))
        return modules, classes

    def suite(self, classes):
        loader = unittest.TestLoader()
        return unittest.TestSuite(loader.loadTestsFromTestCase(cls) for cls in classes)

    def test_parallel_outcomes_match_serial(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "events.log"
            modules, classes = self.fixture_modules(log)
            with patch.dict(sys.modules, modules):
                serial = unittest.TextTestRunner(stream=io.StringIO(), resultclass=TimedResult).run(
                    timed_suite(self.suite(classes)))
                log.unlink()
                done, _ = run_parallel(self.suite(classes), jobs=3)
            lines = [line.split() for line in log.read_text(encoding="utf-8").splitlines()]
        merged = merge(done)
        self.assertEqual([entry["module"] for entry in done], ["par_fixture_a", "par_fixture_b", "par_fixture_c"])
        self.assertEqual(merged["tests"], serial.testsRun)
        self.assertEqual(sorted(o["id"] for o in merged["failures"]), sorted(t.id() for t, _ in serial.failures))
        self.assertEqual(sorted(o["id"] for o in merged["errors"]), sorted(t.id() for t, _ in serial.errors))
        self.assertEqual(sorted(o["id"] for o in merged["skipped"]), sorted(t.id() for t, _ in serial.skipped))
        self.assertEqual((merged["tests"], len(merged["failures"]), len(merged["errors"]), len(merged["skipped"])),
                         (5, 1, 1, 1))
        # Each module's fixtures run once, in one worker, around its own tests; none in this process.
        for name in modules:
            events = [(pid, word) for pid, module, word in lines if module == name]
            self.assertEqual(events[0][1], "setup")
            self.assertEqual(events[-1][1], "teardown")
            self.assertEqual([word for _, word in events].count("setup"), 1)
            self.assertEqual(len({pid for pid, _ in events}), 1)
            self.assertNotEqual(events[0][0], str(os.getpid()))
        self.assertEqual(len(merged["module_times"]), 3)

    def test_summary_lines_match_unittest(self):
        with tempfile.TemporaryDirectory() as tmp:
            modules, classes = self.fixture_modules(Path(tmp) / "events.log")
            with patch.dict(sys.modules, modules):
                done, _ = run_parallel(self.suite(classes), jobs=2)
        stream = io.StringIO()
        self.assertFalse(print_unittest_summary(merge(done), 1.0, stream=stream))
        text = stream.getvalue()
        self.assertIn("Ran 5 tests in 1.000s", text)
        self.assertTrue(text.rstrip().endswith("FAILED (failures=1, errors=1, skipped=1)"))
        self.assertIn("FAIL: par_fixture_b.Fail.test_fail", text)
        self.assertIn("RuntimeError: fixture failed", text)

    def test_ok_summary(self):
        stream = io.StringIO()
        merged = {"tests": 2, "failures": [], "errors": [], "skipped": [{"id": "x", "text": "r"}],
                  "expected_failures": 0, "unexpected_successes": []}
        self.assertTrue(print_unittest_summary(merged, 0.5, stream=stream))
        self.assertTrue(stream.getvalue().rstrip().endswith("OK (skipped=1)"))

    def test_groups_keep_discovery_order_and_split_interleaved_modules(self):
        classes = [type(f"C{i}", (unittest.TestCase,), {"__module__": module, "test_x": lambda self: None})
                   for i, module in enumerate(("m1", "m2", "m1"))]
        groups = module_groups(unittest.TestSuite(cls("test_x") for cls in classes))
        self.assertEqual([name for name, _ in groups], ["m1", "m2", "m1"])

    def test_schedule_starts_unknown_then_slowest_modules(self):
        groups = [("fast", []), ("new", []), ("slow", []), ("mid", [])]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            path.write_text(json.dumps({"modules": [{"module": "fast", "seconds": 1.0},
                                                    {"module": "slow", "seconds": 30.0},
                                                    {"module": "mid", "seconds": 5.0}]}), encoding="utf-8")
            self.assertEqual(schedule(groups, path), [1, 2, 3, 0])
        self.assertEqual(schedule(groups, None), [0, 1, 2, 3])


if __name__ == "__main__":
    unittest.main()
