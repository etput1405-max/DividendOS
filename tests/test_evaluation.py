import copy
import unittest

from scripts.domain.evaluation import (
    evaluation_snapshot,
    filter_ranking_eligible,
    score_snapshot,
)
from scripts.validate_data import load_validation_config


class EvaluationInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.companies = [
            {
                "ticker": "FIXTURE1",
                "company_quality": {"total": 500},
                "buying_opportunity": {"total": 300},
                "risk_engine": {"level": "low", "flags": []},
                "hard_exclusions": [
                    {"rule": "planned_delisting", "triggered": False}
                ],
            },
            {
                "ticker": "FIXTURE2",
                "company_quality": {"total": 550},
                "buying_opportunity": {"total": 350},
                "risk_engine": {"level": "high", "flags": ["fixture"]},
                "hard_exclusions": [
                    {"rule": "planned_delisting", "triggered": True}
                ],
            },
        ]
        cls.scoring, _ = load_validation_config()

    def test_score_maxima_are_governed_by_config(self):
        self.assertEqual(self.scoring["company_quality"]["maximum"], 600)
        self.assertEqual(self.scoring["buying_opportunity"]["maximum"], 400)

    def test_scores_are_read_independently(self):
        company = copy.deepcopy(self.companies[0])
        before = score_snapshot(company)
        company["buying_opportunity"]["total"] += 1
        after = score_snapshot(company)
        self.assertEqual(before["company_quality"], after["company_quality"])
        self.assertNotEqual(before["buying_opportunity"], after["buying_opportunity"])

    def test_hard_exclusion_removes_company_from_ranking(self):
        eligible = filter_ranking_eligible(self.companies)
        self.assertEqual([company["ticker"] for company in eligible], ["FIXTURE1"])

    def test_risk_engine_does_not_modify_scores(self):
        company = copy.deepcopy(self.companies[0])
        scores_before = score_snapshot(company)
        company["risk_engine"] = {"level": "high", "flags": ["test-warning"]}
        scores_after = evaluation_snapshot(company)["scores"]
        self.assertEqual(scores_before, scores_after)

    def test_evaluation_is_deterministic(self):
        company = self.companies[0]
        self.assertEqual(evaluation_snapshot(company), evaluation_snapshot(company))

    def test_missing_data_is_safe(self):
        snapshot = evaluation_snapshot({})
        self.assertEqual(
            snapshot["scores"],
            {"company_quality": None, "buying_opportunity": None},
        )
        self.assertIsNone(snapshot["eligible_for_ranking"])


if __name__ == "__main__":
    unittest.main()
