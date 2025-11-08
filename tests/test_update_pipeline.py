import json
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

from dividendos.application.update_pipeline import (
    ProviderBinding,
    run_update_pipeline,
)
from dividendos.data.normalizers import CSVNormalizer
from dividendos.data.providers import (
    ProviderBatch,
    ProviderError,
    ProviderRequest,
    ProviderSnapshot,
)
from dividendos.update_cli import _private_path, ROOT


class FinancialProvider:
    provider_id = "financial-fixture"

    def __init__(self):
        self.retrieved_at = datetime(2025, 11, 4, tzinfo=timezone.utc)

    def fetch(self, request):
        return ProviderSnapshot(
            provider_id=self.provider_id,
            retrieved_at=self.retrieved_at,
            batches=(
                ProviderBatch(
                    "financials",
                    (
                        {
                            "security_code": "00000",
                            "period_end": "2025-03-31",
                            "filing_date": "2025-06-20",
                            "accounting_standard": "JGAAP",
                            "currency": "JPY",
                            "revenue": "100",
                            "operating_income": "10",
                            "net_income": "7",
                            "total_assets": "200",
                            "equity": "120",
                            "interest_bearing_debt": "10",
                            "operating_cash_flow": "9",
                            "investing_cash_flow": "-3",
                            "dividends_paid": "2",
                            "shares_outstanding": "10",
                            "source_name": "test",
                            "source_record_id": "financial-1",
                        },
                    ),
                ),
            ),
        )


class FailingProvider:
    provider_id = "failing"

    def fetch(self, request):
        raise ProviderError("synthetic provider failure")


class WarningProvider(FinancialProvider):
    def fetch(self, request):
        snapshot = super().fetch(request)
        from dividendos.data.providers import ProviderNotice

        return ProviderSnapshot(
            provider_id=snapshot.provider_id,
            retrieved_at=snapshot.retrieved_at,
            batches=snapshot.batches,
            notices=(
                ProviderNotice(
                    code="TEMPORARY_NOTICE",
                    message="A temporary provider notice",
                    dataset_id="financials",
                ),
            ),
        )


class UpdatePipelineTests(unittest.TestCase):
    def test_update_cli_rejects_public_real_data_output(self):
        with self.assertRaises(ValueError):
            _private_path(ROOT / "data" / "canonical-real.json")

    def _paths(self, directory):
        root = Path(directory)
        return (
            root / "canonical.json",
            root / "ranking.json",
            root / "report.json",
        )

    def test_identical_facts_are_unchanged_despite_retrieval_time(self):
        provider = FinancialProvider()
        with tempfile.TemporaryDirectory() as temporary:
            canonical, ranking, report = self._paths(temporary)
            first = run_update_pipeline(
                bindings=(ProviderBinding(provider, CSVNormalizer()),),
                request=ProviderRequest(as_of=date(2025, 11, 4)),
                rule_version="unapproved",
                canonical_output=canonical,
                ranking_output=ranking,
                report_output=report,
            )
            provider.retrieved_at = datetime(2025, 11, 5, tzinfo=timezone.utc)
            second = run_update_pipeline(
                bindings=(ProviderBinding(provider, CSVNormalizer()),),
                request=ProviderRequest(as_of=date(2025, 11, 4)),
                rule_version="unapproved",
                canonical_output=canonical,
                ranking_output=ranking,
                report_output=report,
            )

            self.assertEqual(first.canonical_store.status, "updated")
            self.assertEqual(second.canonical_store.status, "unchanged")
            self.assertEqual(second.ranking.status, "skipped")
            self.assertNotIn(
                "CANONICAL_SOURCE_CONFLICT",
                {warning.code for warning in second.warnings},
            )
            self.assertFalse(ranking.exists())
            self.assertTrue(report.exists())

    def test_resolved_warning_refreshes_metadata_without_fact_change(self):
        warning_provider = WarningProvider()
        clean_provider = FinancialProvider()
        with tempfile.TemporaryDirectory() as temporary:
            canonical, ranking, report = self._paths(temporary)
            first = run_update_pipeline(
                bindings=(ProviderBinding(warning_provider, CSVNormalizer()),),
                request=ProviderRequest(as_of=date(2025, 11, 4)),
                rule_version="unapproved",
                canonical_output=canonical,
                ranking_output=ranking,
                report_output=report,
            )
            second = run_update_pipeline(
                bindings=(ProviderBinding(clean_provider, CSVNormalizer()),),
                request=ProviderRequest(as_of=date(2025, 11, 4)),
                rule_version="unapproved",
                canonical_output=canonical,
                ranking_output=ranking,
                report_output=report,
            )
            stored = json.loads(canonical.read_text(encoding="utf-8"))

            self.assertEqual(first.canonical_store.status, "updated")
            self.assertEqual(second.canonical_store.status, "metadata_updated")
            self.assertNotIn(
                "TEMPORARY_NOTICE",
                {
                    warning["code"]
                    for warning in stored["canonical"]["warnings"]
                },
            )

    def test_provider_failure_becomes_warning_and_preserves_no_data(self):
        with tempfile.TemporaryDirectory() as temporary:
            canonical, ranking, report = self._paths(temporary)
            result = run_update_pipeline(
                bindings=(ProviderBinding(FailingProvider(), CSVNormalizer()),),
                request=ProviderRequest(as_of=date(2025, 11, 4)),
                rule_version="unapproved",
                canonical_output=canonical,
                ranking_output=ranking,
                report_output=report,
            )
            report_value = json.loads(report.read_text(encoding="utf-8"))

            self.assertEqual(result.status, "completed_with_warnings")
            self.assertEqual(result.canonical_store.status, "no_data_preserved")
            self.assertIn(
                "PROVIDER_UPDATE_FAILED",
                {warning.code for warning in result.warnings},
            )
            self.assertEqual(
                report_value["providers"][0]["status"],
                "failed_with_warning",
            )
            self.assertFalse(canonical.exists())


if __name__ == "__main__":
    unittest.main()
