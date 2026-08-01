import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_data import DATA_PATH, validate_company, validate_dataset


def score(dimension, maximum, total):
    return {
        "dimension": dimension,
        "status": "calculated" if total is not None else "not_calculable",
        "total": total,
        "maximum": maximum,
        "metrics": (
            [{"metric_id": "fixture", "points": total, "maximum": maximum}]
            if total is not None
            else []
        ),
    }


def company(ticker="0000"):
    return {
        "ticker": ticker,
        "name": "Fixture",
        "company_quality": score("company_quality", 600, 500),
        "buying_opportunity": score("buying_opportunity", 400, 300),
        "risk_engine": {"level": "none_detected", "flags": []},
        "hard_exclusions": [
            {"rule": "planned_delisting", "status": "unknown", "triggered": False}
        ],
        "market": {"annual_dividend_per_share": None},
    }


class ValidationTests(unittest.TestCase):
    def test_checked_in_public_status_is_valid_and_has_no_companies(self):
        self.assertEqual(validate_dataset(DATA_PATH), [])
        self.assertEqual(
            json.loads(DATA_PATH.read_text(encoding="utf-8"))["companies"],
            [],
        )

    def test_quality_over_600_is_rejected(self):
        value = company()
        value["company_quality"] = score("company_quality", 600, 601)
        self.assertTrue(
            any("between 0 and 600" in error for error in validate_company(value))
        )

    def test_opportunity_over_400_is_rejected(self):
        value = company()
        value["buying_opportunity"] = score("buying_opportunity", 400, 401)
        self.assertTrue(
            any("between 0 and 400" in error for error in validate_company(value))
        )

    def test_duplicate_ticker_is_rejected(self):
        dataset = {
            "source": "private-real",
            "as_of": "2025-11-05",
            "companies": [company(), company()],
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "app.json"
            path.write_text(json.dumps(dataset), encoding="utf-8")
            self.assertTrue(
                any("Duplicate ticker" in error for error in validate_dataset(path))
            )

    def test_missing_scores_return_errors_without_crashing(self):
        errors = validate_company({})
        self.assertTrue(errors)
        self.assertTrue(any("Company Quality" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
