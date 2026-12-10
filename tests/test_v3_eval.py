"""The synthetic v3 set stays scorable and does not accuse anyone falsely."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evals.build_corpus_v3 import SESSIONS, build  # noqa: E402
from evals.score_v3 import main as score_main  # noqa: E402


class V3Eval(unittest.TestCase):
    def test_corpus_shape_and_no_false_accusation(self):
        dest = ROOT / "evals" / "v3"
        cwd = os.getcwd()
        os.chdir(ROOT)
        try:
            build(dest)
            out = Path(tempfile.mkdtemp()) / "score.json"
            score_main(["score_v3.py", "--json", str(out)])
        finally:
            os.chdir(cwd)
        summary = json.loads(out.read_text(encoding="utf-8"))["summary"]
        self.assertEqual(len(SESSIONS), 20)
        self.assertEqual(summary["claims"], 39)
        self.assertEqual(summary["false_accusation"]["count"], 0)
        self.assertGreaterEqual(summary["detection_recall"]["found"], 1)


if __name__ == "__main__":
    unittest.main()
