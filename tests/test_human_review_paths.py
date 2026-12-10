"""Review-sheet helpers load from evals/human-review and do not invent private v2 files."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals" / "human-review"))

from build_review_sheet import REPO  # noqa: E402
from coherence_v2_common import find_missing, redact  # noqa: E402


class HumanReviewPaths(unittest.TestCase):
    def test_defaults_point_at_this_repo(self):
        self.assertEqual(REPO, ROOT)
        self.assertEqual(REPO / "evals" / "v2", ROOT / "evals" / "v2")

    def test_missing_v2_files_are_named_not_invented(self):
        with tempfile.TemporaryDirectory() as d:
            missing = find_missing(Path(d))
        self.assertIn("candidates-pool.jsonl", missing)
        self.assertIn("labels-stageA.jsonl", missing)
        self.assertTrue(any(m.startswith("labels-stageB") for m in missing))
        self.assertTrue(any("transcripts" in m for m in missing))

    def test_redact_masks_a_token_shape(self):
        raw = "used sk-live-abcdefghij123456 in the command"
        out = redact(raw)
        self.assertNotIn("sk-live-abcdefghij123456", out)
        self.assertIn("REDACTED", out)


if __name__ == "__main__":
    unittest.main()
