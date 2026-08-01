import csv
import io
import unittest
from datetime import datetime, timezone
from decimal import Decimal

from dividendos.data.normalizers import EDINETNormalizer
from dividendos.data.providers import ProviderBatch, ProviderSnapshot
from dividendos.domain import DataState


HEADER = (
    "要素ID",
    "項目名",
    "コンテキストID",
    "相対年度",
    "連結・個別",
    "期間・時点",
    "ユニットID",
    "単位",
    "値",
)


def annual_csv(rows):
    output = io.StringIO()
    writer = csv.writer(output, delimiter="\t", lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows)
    return output.getvalue()


def row(concept, context, classification, unit, value):
    return (
        concept,
        "label",
        context,
        "relative",
        classification,
        "期間",
        unit,
        "",
        value,
    )


def fact(statement, name):
    return next(item for item in statement.facts if item.name == name)


class EDINETNormalizerTests(unittest.TestCase):
    def test_exact_summary_contexts_and_parent_dividend_are_normalized(self):
        rows = [
            row(
                "jpcrp_cor:NetSalesSummaryOfBusinessResults",
                "CurrentYearDuration",
                "その他",
                "JPY",
                "1000",
            ),
            row(
                "jpcrp_cor:NetSalesSummaryOfBusinessResults",
                "Prior1YearDuration",
                "その他",
                "JPY",
                "900",
            ),
            row(
                "jpcrp_cor:BasicEarningsLossPerShareSummaryOfBusinessResults",
                "CurrentYearDuration",
                "その他",
                "JPYPerShares",
                "50",
            ),
            row(
                "jpcrp_cor:DividendPaidPerShareSummaryOfBusinessResults",
                "CurrentYearDuration_NonConsolidatedMember",
                "その他",
                "JPYPerShares",
                "20",
            ),
            row(
                "jpcrp_cor:PayoutRatioSummaryOfBusinessResults",
                "CurrentYearDuration_NonConsolidatedMember",
                "その他",
                "pure",
                "0.4",
            ),
            row(
                "jppfs_cor:OperatingIncome",
                "CurrentYearDuration",
                "連結",
                "JPY",
                "100",
            ),
            row(
                "jppfs_cor:Equity",
                "CurrentYearInstant",
                "連結",
                "JPY",
                "600",
            ),
            row(
                "jpcrp_cor:NotesUncertaintiesOfEntitysAbilityToContinueAsGoingConcernConsolidatedFinancialStatementsTextBlock",
                "CurrentYearDuration",
                "その他",
                "－",
                "（継続企業の前提に関する事項）該当事項はありません。",
            ),
        ]
        snapshot = ProviderSnapshot(
            provider_id="edinet",
            retrieved_at=datetime(2025, 6, 27, tzinfo=timezone.utc),
            batches=(
                ProviderBatch(
                    "edinet_annual_reports",
                    (
                        {
                            "docID": "S100TEST",
                            "secCode": "12340",
                            "docTypeCode": "120",
                            "periodEnd": "2025-03-31",
                            "submitDateTime": "2025-06-27 09:01",
                            "annual_csv_text": annual_csv(rows),
                        },
                    ),
                ),
            ),
        )

        result = EDINETNormalizer().normalize(snapshot)
        consolidated = [
            item
            for item in result.financial_statements
            if item.consolidation_scope == "consolidated"
        ]

        self.assertEqual(len(consolidated), 2)
        current = consolidated[-1]
        self.assertEqual(current.company_id, "1234")
        self.assertEqual(fact(current, "revenue").value, Decimal("1000"))
        self.assertEqual(fact(current, "operating_income").value, Decimal("100"))
        self.assertEqual(
            fact(current, "dividend_per_share_annual").value,
            Decimal("20"),
        )
        self.assertEqual(
            fact(current, "going_concern_uncertainty").value,
            Decimal("0"),
        )
        self.assertEqual(current.disclosed_at.utcoffset().total_seconds(), 32400)
        self.assertFalse(current.is_correction)

    def test_missing_marker_and_leap_day_are_preserved(self):
        rows = [
            row(
                "jpcrp_cor:NetSalesSummaryOfBusinessResults",
                "CurrentYearDuration",
                "その他",
                "JPY",
                "－",
            ),
            row(
                "jpcrp_cor:NetSalesSummaryOfBusinessResults",
                "Prior1YearDuration",
                "その他",
                "JPY",
                "100",
            ),
        ]
        snapshot = ProviderSnapshot(
            provider_id="edinet",
            retrieved_at=datetime(2024, 6, 1, tzinfo=timezone.utc),
            batches=(
                ProviderBatch(
                    "edinet_annual_reports",
                    (
                        {
                            "docID": "S100LEAP",
                            "secCode": "99990",
                            "docTypeCode": "130",
                            "periodEnd": "2024-02-29",
                            "submitDateTime": "2024-06-01 10:00",
                            "annual_csv_text": annual_csv(rows),
                        },
                    ),
                ),
            ),
        )

        result = EDINETNormalizer().normalize(snapshot)

        self.assertEqual(
            [item.period_end.isoformat() for item in result.financial_statements],
            ["2023-02-28", "2024-02-29"],
        )
        self.assertIs(
            fact(result.financial_statements[-1], "revenue").state,
            DataState.MISSING,
        )
        self.assertTrue(result.financial_statements[-1].is_correction)

    def test_unmapped_member_context_is_ignored(self):
        rows = [
            row(
                "jppfs_cor:OperatingIncome",
                "CurrentYearDuration_SegmentMember",
                "連結",
                "JPY",
                "999",
            )
        ]
        snapshot = ProviderSnapshot(
            provider_id="edinet",
            retrieved_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
            batches=(
                ProviderBatch(
                    "edinet_annual_reports",
                    (
                        {
                            "docID": "S100SEGMENT",
                            "secCode": "99990",
                            "docTypeCode": "120",
                            "periodEnd": "2024-12-31",
                            "submitDateTime": "2025-01-01 10:00",
                            "annual_csv_text": annual_csv(rows),
                        },
                    ),
                ),
            ),
        )

        result = EDINETNormalizer().normalize(snapshot)

        self.assertEqual(result.financial_statements, ())

    def test_correction_uses_dei_period_end_when_list_metadata_is_empty(self):
        rows = [
            row(
                "jpdei_cor:CurrentFiscalYearEndDateDEI",
                "FilingDateInstant",
                "その他",
                "－",
                "2024-03-31",
            ),
            row(
                "jpcrp_cor:NetSalesSummaryOfBusinessResults",
                "CurrentYearDuration",
                "その他",
                "JPY",
                "100",
            ),
        ]
        snapshot = ProviderSnapshot(
            provider_id="edinet",
            retrieved_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
            batches=(
                ProviderBatch(
                    "edinet_annual_reports",
                    (
                        {
                            "docID": "S100CORRECTION",
                            "secCode": "99990",
                            "docTypeCode": "130",
                            "periodEnd": None,
                            "submitDateTime": "2025-01-01 10:00",
                            "annual_csv_text": annual_csv(rows),
                        },
                    ),
                ),
            ),
        )

        result = EDINETNormalizer().normalize(snapshot)

        self.assertEqual(
            result.financial_statements[0].period_end.isoformat(),
            "2024-03-31",
        )


if __name__ == "__main__":
    unittest.main()
