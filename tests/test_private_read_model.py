import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from dividendos.application.private_read_model import build_private_read_model
from dividendos.domain import CanonicalDataset, Company, SourceReference


class PrivateReadModelTests(unittest.TestCase):
    def test_decimal_score_strings_become_browser_numbers(self):
        canonical = CanonicalDataset(
            companies=(
                Company(
                    company_id="0000",
                    security_code="0000",
                    name="Fixture",
                    as_of=date(2025, 11, 5),
                    source=SourceReference("fixture", "company:0000"),
                ),
            )
        )
        score = {
            "dimension": "company_quality",
            "status": "calculated",
            "total": str(Decimal("500.5")),
            "maximum": "600",
            "metrics": [
                {
                    "metric_id": "fixture",
                    "status": "calculated",
                    "raw_value": "1.2",
                    "points": "500.5",
                    "maximum": "600",
                }
            ],
            "reason": None,
            "history_start": None,
            "history_end": None,
            "observation_count": 3,
        }
        opportunity = dict(score)
        opportunity.update(
            dimension="buying_opportunity",
            total="300",
            maximum="400",
            metrics=[
                {
                    "metric_id": "fixture",
                    "status": "calculated",
                    "raw_value": "1",
                    "points": "300",
                    "maximum": "400",
                }
            ],
        )
        ranking = {
            "rule_version": "dividendos-evaluation-v1.0.0",
            "as_of": "2025-11-05",
            "status": "completed",
            "evaluated_count": 1,
            "eligible_count": 1,
            "evaluations": [
                {
                    "company_id": "0000",
                    "eligible": True,
                    "eligibility_reason": "Eligible",
                    "hard_exclusions": [],
                    "company_quality": score,
                    "buying_opportunity": opportunity,
                    "risks": [],
                    "latest_financial_disclosed_at": None,
                }
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            private = Path(directory) / "data" / "private"
            private.mkdir(parents=True)
            ranking_path = private / "ranking.json"
            output_path = private / "app.json"
            ranking_path.write_text(json.dumps(ranking), encoding="utf-8")

            build_private_read_model(
                canonical,
                ranking_path=ranking_path,
                output_path=output_path,
            )
            result = json.loads(output_path.read_text(encoding="utf-8"))

        company = result["companies"][0]
        self.assertEqual(company["company_quality"]["total"], 500.5)
        self.assertEqual(company["company_quality"]["maximum"], 600)
        self.assertEqual(company["buying_opportunity"]["total"], 300)


if __name__ == "__main__":
    unittest.main()
