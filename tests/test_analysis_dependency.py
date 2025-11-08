import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class AnalysisDependencyTests(unittest.TestCase):
    def test_analysis_modules_do_not_import_provider_adapters(self):
        analysis_files = (
            ROOT / "dividendos" / "application" / "evaluation_planner.py",
            ROOT / "dividendos" / "application" / "ranking.py",
            ROOT / "scripts" / "domain" / "evaluation.py",
        )

        for path in analysis_files:
            source = path.read_text(encoding="utf-8")
            self.assertNotIn("dividendos.data.providers", source)
            self.assertNotIn("jquants", source.lower())
            self.assertNotIn("edinet", source.lower())


if __name__ == "__main__":
    unittest.main()
