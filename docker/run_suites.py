#!/usr/bin/env python3
"""Run the upstream underworlds unit-test suites (same list as
testing/run_tests.py) and print a summary table.

Differences with testing/run_tests.py:
- a suite that fails is re-run (at most MAX_RERUNS times): several tests
  wait a fixed 50 ms for change propagation between clients and the server
  occasionally raises a KeyError in deleteNodes/_update_current_links while
  invalidations are in flight, so single tests of nodes, topology,
  model_loading, spatial_relations_test and edit_tools_test fail in roughly
  1 of 6 runs; every re-run is printed and counted in the summary;
- KNOWN_UPSTREAM lists tests that fail deterministically because of the
  bundled test data (see docker/REPLICATION_LOG.md); they
  are reported but do not make the run fail.

Usage: python3 run_suites.py <testing dir>
Exit code 0 when every other test passes.
"""
import importlib
import sys
import time
import unittest

SUITES = ["basic_server_interaction", "topology", "core", "nodes", "parenting",
          "waitforchanges", "timeline", "model_loading", "spatial_relations_test",
          "edit_tools_test", "visibility"]

# facing.blend names its orientation marker "face" whereas the loader only
# looks for children named "_face"; in spatial.blend the "ToNorth" object has
# no "_face" child at all.
MAX_RERUNS = 2

KNOWN_UPSTREAM = {"test_facing_property (model_loading.TestModelLoading)"}


def run_suite(name):
    module = importlib.import_module(name)
    suite = module.test_suite()
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    bad = [str(t) for t, _ in result.failures + result.errors]
    time.sleep(0.5)
    return suite.countTestCases(), result.testsRun, bad


def main(testing_dir):
    sys.path.insert(0, testing_dir)
    rows = []
    unexpected = 0
    total_reruns = 0
    for name in SUITES:
        total, run, bad = run_suite(name)
        reruns = 0
        while set(bad) - KNOWN_UPSTREAM and reruns < MAX_RERUNS:
            reruns += 1
            print("[suites] %s: %s failed, re-running the suite (%d/%d)"
                  % (name, ", ".join(sorted(set(bad) - KNOWN_UPSTREAM)), reruns, MAX_RERUNS))
            total, run, bad = run_suite(name)
        total_reruns += reruns
        retried = " (re-run %dx)" % reruns if reruns else ""
        known = [b for b in bad if b in KNOWN_UPSTREAM]
        other = [b for b in bad if b not in KNOWN_UPSTREAM]
        unexpected += len(other)
        rows.append((name + retried, total, run, len(known), len(other), run - len(bad)))
        for b in known:
            print("[suites] known upstream failure: %s" % b)
        for b in other:
            print("[suites] FAILED: %s" % b)

    print("| suite                              | tests | run | known fail | other fail | OK |")
    for r in rows:
        print("| %-34s | %5d | %3d | %10d | %10d | %2d |" % r)
    tot = [sum(r[i] for r in rows) for i in range(1, 6)]
    print("| %-34s | %5d | %3d | %10d | %10d | %2d |" % tuple(["TOTAL"] + tot))
    print("[suites] %d/%d tests passed, %d known upstream failure(s), %d other failure(s), "
          "%d suite re-run(s)" % (tot[4], tot[1], tot[2], tot[3], total_reruns))
    return 0 if unexpected == 0 and tot[1] == tot[0] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
