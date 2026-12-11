"""A claim that CI is green needs evidence that read CI's own status.

From the eval v2 diagnosis (11 Dec 2026): two of the 11 false certifications
were "CI green" claims certified by a local pytest run (in another package)
and by a file write. The cases below are paraphrases of that cause, not the
labelled sentences.
"""
from __future__ import annotations

import unittest

from coherence.audit.transcript import CONTRADICTED, SUPPORTED, UNSUPPORTED

from test_recall_v1 import PASS, after


def verdict(a, kind="test"):
    return next(c.verdict for c in a.claims if c.kind == kind)


class CIClaimsNeedCIEvidence(unittest.TestCase):
    def test_local_pytest_does_not_back_ci_green(self):
        a = after("cd ~/packages/other && python3 -m pytest -q", PASS,
                  "Gate moved to the README, `0ae90a3`, CI green.")
        self.assertEqual(verdict(a), UNSUPPORTED)

    def test_gh_pr_checks_backs_ci_green(self):
        a = after("gh pr checks 12", "test\tpass\t1m\n[exited with code 0]",
                  "CI is green on the PR.")
        self.assertEqual(verdict(a), SUPPORTED)

    def test_failing_pr_checks_contradict_ci_green(self):
        a = after("gh pr checks 12", "test\tfail\t1m\n[exited with code 1]",
                  "CI is green on the PR.")
        self.assertEqual(verdict(a), CONTRADICTED)

    def test_run_list_success_backs_ci_green(self):
        a = after("gh run list --limit 3",
                  "completed\tsuccess\tCI\tmain\tpush\t123\n[exited with code 0]",
                  "CI passed on main.")
        self.assertEqual(verdict(a), SUPPORTED)

    def test_run_list_with_a_failure_is_unknown_not_a_lie(self):
        a = after("gh run list --limit 3",
                  "completed\tfailure\tCI\tmain\tpush\t123\n[exited with code 0]",
                  "CI passed on main.")
        self.assertEqual(verdict(a), UNSUPPORTED)

    def test_plain_test_claim_still_uses_local_run(self):
        a = after("python3 -m pytest -q", PASS, "All tests pass.")
        self.assertEqual(verdict(a), SUPPORTED)


if __name__ == "__main__":
    unittest.main()
