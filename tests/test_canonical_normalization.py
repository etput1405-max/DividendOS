import unittest
from datetime import datetime, timezone
from decimal import Decimal

from dividendos.application.evaluation_planner import plan_evaluation
from dividendos.data.normalizers import CSVNormalizer
from dividendos.data.providers import ProviderBatch, ProviderSnapshot
from dividendos.domain import DataState


class CanonicalNormalizationTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = ProviderSnapshot(
            provider_id="owner-csv",
            retrieved_at=datetime(2025, 11, 4, tzinfo=timezone.utc),
            batches=(
                ProviderBatch(
                    "listed_companies",
                    (
                        {
                            "security_code": "00000",
                            "company_name": "Synthetic",
                            "market": "Synthetic Market",
                            "sector": "Synthetic Sector",
                            "source_name": "test",
                            "source_record_id": "company-1",
                            "as_of": "2025-11-04",
                        },
                    ),
                ),
                ProviderBatch(
                    "daily_prices",
                    (
                        {
                            "security_code": "00000",
                            "date": "2025-11-04",
                            "open": "100",
                            "high": "110",
                            "low": "90",
                            "close": "105",
                            "volume": "1000",
                            "currency": "JPY",
                            "source_name": "test",
                            "source_record_id": "price-1",
                        },
                    ),
                ),
                ProviderBatch(
                    "dividends",
                    (
                        {
                            "security_code": "00000",
                            "record_date": "2025-09-30",
                            "payment_date": "2025-12-01",
                            "dividend_per_share": "25.5",
                            "currency": "JPY",
                            "status": "actual",
                            "source_name": "test",
                            "source_record_id": "dividend-1",
                        },
                    ),
                ),
                ProviderBatch(
                    "financials",
                    (
                        {
                            "security_code": "00000",
                            "period_end": "2025-03-31",
                            "filing_date": "2025-06-20",
                            "accounting_standard": "JGAAP",
                            "currency": "JPY",
                            "revenue": "1000000",
                            "operating_income": "100000",
                            "net_income": "70000",
                            "total_assets": "2000000",
                            "equity": "1200000",
                            "interest_bearing_debt": "100000",
                            "operating_cash_flow": "90000",
                            "investing_cash_flow": "-30000",
                            "dividends_paid": "20000",
                            "shares_outstanding": "10000",
                            "source_name": "test",
                            "source_record_id": "financial-1",
                        },
                    ),
                ),
                ProviderBatch(
                    "corporate_actions",
                    (
                        {
                            "security_code": "00000",
                            "effective_date": "2025-01-01",
                            "action_type": "split",
                            "ratio_numerator": "2",
                            "ratio_denominator": "1",
                            "source_name": "test",
                            "source_record_id": "action-1",
                        },
                    ),
                ),
            ),
        )

    def test_csv_normalizer_builds_provider_neutral_immutable_schemas(self):
        dataset = CSVNormalizer().normalize(self.snapshot)

        self.assertEqual(dataset.companies[0].company_id, "00000")
        self.assertEqual(dataset.price_histories[0].points[0].close, Decimal("105"))
        self.assertEqual(
            dataset.dividend_histories[0].events[0].dividend_per_share,
            Decimal("25.5"),
        )
        self.assertEqual(
            dataset.financial_statements[0].facts[0].state,
            DataState.VALID,
        )
        self.assertEqual(dataset.corporate_actions[0].action_type, "split")
        with self.assertRaises(AttributeError):
            dataset.companies[0].name = "Changed"

    def test_unapproved_rules_skip_execution_even_when_data_exists(self):
        plan = plan_evaluation(
            CSVNormalizer().normalize(self.snapshot),
            "unapproved",
        )

        self.assertEqual(plan.company_quality.data_status, "available")
        self.assertEqual(plan.company_quality.execution_status, "skipped")
        self.assertEqual(plan.buying_opportunity.data_status, "available")
        self.assertEqual(plan.buying_opportunity.execution_status, "skipped")

    def test_missing_price_data_skips_only_buying_opportunity_inputs(self):
        financial_only = ProviderSnapshot(
            provider_id=self.snapshot.provider_id,
            retrieved_at=self.snapshot.retrieved_at,
            batches=tuple(
                batch
                for batch in self.snapshot.batches
                if batch.dataset_id in ("listed_companies", "financials")
            ),
        )
        plan = plan_evaluation(
            CSVNormalizer().normalize(financial_only),
            "approved-test-rule",
        )

        self.assertEqual(plan.company_quality.execution_status, "ready")
        self.assertEqual(plan.buying_opportunity.execution_status, "skipped")
        self.assertEqual(
            plan.buying_opportunity.reason,
            "Price history is missing",
        )


if __name__ == "__main__":
    unittest.main()
