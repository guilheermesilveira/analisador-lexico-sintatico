from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from c_analyzer.analyzer import analyze_file  # noqa: E402


ROOT = Path(__file__).resolve().parents[1]


class AnalyzerExamplesTest(unittest.TestCase):
    def test_valid_examples_parse_successfully(self) -> None:
        for path in (ROOT / "examples" / "valid").glob("*.c"):
            with self.subTest(path=path.name):
                result = analyze_file(path)
                self.assertTrue(result.ok, [str(error) for error in result.errors])

    def test_invalid_examples_report_errors(self) -> None:
        for path in (ROOT / "examples" / "invalid").glob("*.c"):
            with self.subTest(path=path.name):
                result = analyze_file(path)
                self.assertFalse(result.ok)
                self.assertGreaterEqual(len(result.errors), 1)


if __name__ == "__main__":
    unittest.main()
