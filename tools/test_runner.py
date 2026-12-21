#!/usr/bin/env python3
"""Run unittest with module/fixture and individual-test timings (Python 3.11+).

With --jobs N (N > 1) the discovered modules run in N worker processes. Each
module (a run of consecutive tests from one module, as unittest groups them)
stays in one process, so setUpModule/setUpClass and their teardown run there
exactly as in a serial run. Workers are forked after discovery, so they run the
very test objects that discovery collected. Fork is required (Linux, macOS).
"""

import argparse
import io
import json
import multiprocessing
import os
import sys
import time
import unittest
from concurrent.futures import ProcessPoolExecutor, as_completed
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class TimedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.test_times = []
        self.module_times = []

    def startTest(self, test):
        super().startTest(test)
        self._started = time.perf_counter()

    def stopTest(self, test):
        self.test_times.append({"id": test.id(), "seconds": time.perf_counter() - self._started})
        super().stopTest(test)


class TimedModuleSuite(unittest.TestSuite):
    def __init__(self, name, tests):
        super().__init__(tests)
        self.name = name

    def run(self, result, debug=False):
        started = time.perf_counter()
        try:
            return super().run(result, debug=debug)
        finally:
            result.module_times.append({"module": self.name, "seconds": time.perf_counter() - started})


class ModuleSuite(unittest.TestSuite):
    def run(self, result, debug=False):
        # Each module runs as a top-level unittest suite so its timer includes
        # teardown. Clear unittest's previous-class pointer after that teardown;
        # otherwise the next suite would tear down that class a second time.
        for suite in self:
            if result.shouldStop:
                break
            try:
                suite.run(result, debug=debug)
            finally:
                result._previousTestClass = None
        return result


def iter_tests(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from iter_tests(item)
        else:
            yield item


def timed_suite(suite):
    """Preserve discovery order; include shared fixture time once per module."""
    modules = groupby(iter_tests(suite), key=lambda test: type(test).__module__)
    return ModuleSuite(TimedModuleSuite(name, list(tests)) for name, tests in modules)


def module_groups(suite):
    """Consecutive tests of one module, in discovery order (unittest's fixture unit)."""
    return [(name, list(tests)) for name, tests in groupby(iter_tests(suite), key=lambda test: type(test).__module__)]


_GROUPS = []  # set before forking; workers read it by index


def _outcomes(pairs):
    return [{"id": test.id(), "text": text} for test, text in pairs]


def run_group(index):
    """Run one module group in this process and return a picklable summary."""
    name, tests = _GROUPS[index]
    runner = unittest.TextTestRunner(stream=io.StringIO(), resultclass=TimedResult, verbosity=0)
    result = runner.run(ModuleSuite([TimedModuleSuite(name, tests)]))
    return {
        "index": index, "module": name, "tests": result.testsRun,
        "failures": _outcomes(result.failures), "errors": _outcomes(result.errors),
        "skipped": _outcomes(result.skipped),
        "expected_failures": len(result.expectedFailures),
        "unexpected_successes": [test.id() for test in result.unexpectedSuccesses],
        "module_times": result.module_times, "test_times": result.test_times,
    }


def schedule(groups, timings_path):
    """Group indices, longest first when an earlier report gives module times."""
    order = list(range(len(groups)))
    if timings_path is None:
        return order
    report = json.loads(timings_path.read_text(encoding="utf-8"))
    seconds = {}
    for entry in report.get("modules", []):
        seconds[entry["module"]] = seconds.get(entry["module"], 0.0) + entry["seconds"]
    # Unknown (new) modules first: they may be slow and nothing says otherwise.
    return sorted(order, key=lambda i: (groups[i][0] in seconds, -seconds.get(groups[i][0], 0.0)))


def run_parallel(suite, jobs, timings_path=None, progress=False):
    global _GROUPS
    _GROUPS = module_groups(suite)
    order = schedule(_GROUPS, timings_path)
    started = time.perf_counter()
    done = []
    context = multiprocessing.get_context("fork")
    with ProcessPoolExecutor(max_workers=jobs, mp_context=context) as pool:
        futures = [pool.submit(run_group, index) for index in order]
        for future in as_completed(futures):
            entry = future.result()
            done.append(entry)
            if progress:
                bad = len(entry["failures"]) + len(entry["errors"])
                mark = "FAIL" if bad else "ok"
                print(f"[{len(done)}/{len(order)}] {mark} {entry['module']} "
                      f"({entry['module_times'][0]['seconds']:.1f}s)", file=sys.stderr, flush=True)
    seconds = time.perf_counter() - started
    done.sort(key=lambda entry: entry["index"])  # report in discovery order
    return done, seconds


def merge(done):
    merged = {"tests": 0, "failures": [], "errors": [], "skipped": [], "expected_failures": 0,
              "unexpected_successes": [], "module_times": [], "test_times": []}
    for entry in done:
        merged["tests"] += entry["tests"]
        merged["expected_failures"] += entry["expected_failures"]
        for key in ("failures", "errors", "skipped", "unexpected_successes", "module_times", "test_times"):
            merged[key].extend(entry[key])
    return merged


def print_unittest_summary(merged, seconds, stream=sys.stderr):
    """The same closing lines and problem listing as unittest's text runner."""
    for flavour in ("ERROR", "FAIL"):
        for outcome in merged["errors" if flavour == "ERROR" else "failures"]:
            print("=" * 70, file=stream)
            print(f"{flavour}: {outcome['id']}", file=stream)
            print("-" * 70, file=stream)
            print(outcome["text"], file=stream)
    print("-" * 70, file=stream)
    print(f"Ran {merged['tests']} test{'s' if merged['tests'] != 1 else ''} in {seconds:.3f}s", file=stream)
    print(file=stream)
    infos = []
    if merged["failures"]:
        infos.append(f"failures={len(merged['failures'])}")
    if merged["errors"]:
        infos.append(f"errors={len(merged['errors'])}")
    if merged["skipped"]:
        infos.append(f"skipped={len(merged['skipped'])}")
    if merged["expected_failures"]:
        infos.append(f"expected failures={merged['expected_failures']}")
    if merged["unexpected_successes"]:
        infos.append(f"unexpected successes={len(merged['unexpected_successes'])}")
    ok = not (merged["failures"] or merged["errors"] or merged["unexpected_successes"])
    print(("OK" if ok else "FAILED") + (f" ({', '.join(infos)})" if infos else ""), file=stream)
    return ok


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="unittest module, class or method names; default: all tests")
    parser.add_argument("--report", type=Path, help="write timing and outcome JSON")
    parser.add_argument("--slowest", type=int, default=10, help="number of slow modules/tests to print")
    parser.add_argument("--jobs", "-j", type=int, default=1,
                        help="worker processes; 1 runs serially (default), 0 means os.cpu_count()")
    parser.add_argument("--timings", type=Path,
                        help="an earlier --report; with --jobs, start the slowest modules first")
    parser.add_argument("--progress", action="store_true", help="with --jobs, print each finished module")
    args = parser.parse_args(argv)
    if args.jobs < 0:
        parser.error("--jobs must be 0 or more")
    jobs = (os.cpu_count() or 1) if args.jobs == 0 else args.jobs
    if jobs > 1 and "fork" not in multiprocessing.get_all_start_methods():
        parser.error("--jobs needs the fork start method (Linux, macOS); run without --jobs")
    loader = unittest.TestLoader()
    collected_at = time.perf_counter()
    if args.names:
        suite = loader.loadTestsFromNames(args.names)
    else:
        suite = loader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    collection_seconds = time.perf_counter() - collected_at
    print(f"Collected {suite.countTestCases()} tests in {collection_seconds:.3f}s", file=sys.stderr)
    if jobs > 1:
        done, seconds = run_parallel(suite, jobs, args.timings, args.progress)
        merged = merge(done)
        successful = print_unittest_summary(merged, seconds)
        report = {
            "tests": merged["tests"], "failures": len(merged["failures"]),
            "errors": len(merged["errors"]), "skipped": len(merged["skipped"]),
            "expected_failures": merged["expected_failures"],
            "unexpected_successes": len(merged["unexpected_successes"]),
            "successful": successful, "seconds": seconds, "jobs": jobs,
            "collection_seconds": collection_seconds,
            "skipped_tests": merged["skipped"],
            "modules": sorted(merged["module_times"], key=lambda x: x["seconds"], reverse=True),
            "test_times": sorted(merged["test_times"], key=lambda x: x["seconds"], reverse=True),
        }
    else:
        started = time.perf_counter()
        result = unittest.TextTestRunner(resultclass=TimedResult).run(timed_suite(suite))
        report = {
            "tests": result.testsRun, "failures": len(result.failures),
            "errors": len(result.errors), "skipped": len(result.skipped),
            "expected_failures": len(result.expectedFailures),
            "unexpected_successes": len(result.unexpectedSuccesses),
            "successful": result.wasSuccessful(), "seconds": time.perf_counter() - started, "jobs": 1,
            "collection_seconds": collection_seconds,
            "skipped_tests": _outcomes(result.skipped),
            "modules": sorted(result.module_times, key=lambda x: x["seconds"], reverse=True),
            "test_times": sorted(result.test_times, key=lambda x: x["seconds"], reverse=True),
        }
    for key, label, name in (("modules", "Slow modules (including fixtures)", "module"),
                             ("test_times", "Slow tests (excluding shared fixtures)", "id")):
        print(label, file=sys.stderr)
        for entry in report[key][:max(0, args.slowest)]:
            print(f"{entry['seconds']:9.3f}s {entry[name]}", file=sys.stderr)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if report["successful"] else 1


if __name__ == "__main__":
    sys.exit(main())
