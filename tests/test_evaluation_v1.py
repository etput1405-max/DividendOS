import json
import unittest
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from dividendos.application.evaluation_v1 import evaluate_company
from dividendos.domain import (
    CanonicalDataset,
    Company,
    DataState,
    FinancialFact,
    FinancialStatement,
    PriceHistory,
    PricePoint,
    SourceReference,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads(
    (ROOT / "config" / "scoring_v1.json").read_text(encoding="utf-8")
)
SOURCE = SourceReference("test", "test")


def facts(year):
    multiplier = Decimal(str(year - 2019))
    values = {
        "revenue": Decimal("1000") * multiplier,
        "operating_income": Decimal("200") * multiplier,
        "net_income": Decimal("120") * multiplier,
        "eps": Decimal("100") * multiplier,
        "total_assets": Decimal("2000") * multiplier,
        "equity": Decimal("1200") * multiplier,
        "equity_ratio": Decimal("0.6"),
        "bps": Decimal("1000") * multiplier,
        "operating_cash_flow": Decimal("180") * multiplier,
        "investing_cash_flow": Decimal("-40") * multiplier,
        "cash_and_equivalents": Decimal("400") * multiplier,
        "dividend_per_share_annual": Decimal("50") * multiplier,
        "payout_ratio_annual": Decimal("0.5"),
        "forecast_dividend_per_share_annual": Decimal("55") * multiplier,
        "forecast_eps": Decimal("110") * multiplier,
        "shares_outstanding_including_treasury": Decimal("1000000"),
        "treasury_shares": Decimal("10000"),
        "retrospective_restatement": Decimal("0"),
    }
    return tuple(
        FinancialFact(name, value, "test", DataState.VALID)
        for name, value in values.items()
    )


def statement(year, *, disclosed_year=None):
    disclosed_year = disclosed_year or year
    return FinancialStatement(
        company_id="1234",
        period_end=date(year, 3, 31),
        filing_date=date(disclosed_year, 5, 10),
        accounting_standard="test",
        currency="JPY",
        facts=facts(year),
        source=SourceReference("test", f"F-{year}"),
        disclosed_at=datetime(disclosed_year, 5, 10, tzinfo=timezone.utc),
        disclosure_number=f"F-{year}",
        document_type="FY",
        period_type="FY",
        consolidation_scope="consolidated",
    )


def dataset(forecast_zero=False, add_future=False):
    company = Company(
        "1234",
        "1234",
        "代表計算テスト会社",
        date(2025, 11, 5),
        SOURCE,
        sector_code="3650",
    )
    statements = [statement(2021), statement(2022), statement(2023)]
    if forecast_zero:
        latest = statements[-1]
        changed = tuple(
            FinancialFact(
                fact.name,
                Decimal("0")
                if fact.name == "forecast_dividend_per_share_annual"
                else fact.value,
                fact.unit,
                fact.state,
            )
            for fact in latest.facts
        )
        statements[-1] = FinancialStatement(
            **{**latest.__dict__, "facts": changed}
        )
    if add_future:
        statements.append(statement(2026, disclosed_year=2026))
    points = []
    start = date(2021, 5, 11)
    cursor = start
    while len(points) < 800:
        if cursor.weekday() < 5:
            points.append(
                PricePoint(
                    cursor,
                    Decimal("1000"),
                    Decimal("1010"),
                    Decimal("990"),
                    Decimal("1000") + Decimal(len(points) % 100),
                    Decimal("10000"),
                    SourceReference("test", f"P-{cursor.isoformat()}"),
                )
            )
        cursor += timedelta(days=1)
    return CanonicalDataset(
        companies=(company,),
        price_histories=(PriceHistory("1234", "JPY", tuple(points), DataState.VALID),),
        financial_statements=tuple(statements),
    )


EVIDENCE = {
    "planned_delisting": {"status": "not_triggered", "reason": "test evidence"},
    "going_concern_uncertainty": {"status": "not_triggered", "reason": "test evidence"},
    "serious_accounting_fraud": {"status": "not_triggered", "reason": "test evidence"},
    "serious_accounting_problem": {"status": "not_triggered", "reason": "test evidence"},
}


class EvaluationV1Tests(unittest.TestCase):
    def test_configured_maxima_and_weights_are_exact(self):
        self.assertEqual(CONFIG["company_quality"]["maximum"], 600)
        self.assertEqual(
            sum(item["weight"] for item in CONFIG["company_quality"]["metrics"]),
            600,
        )
        self.assertEqual(CONFIG["buying_opportunity"]["maximum"], 400)
        self.assertEqual(
            sum(item["weight"] for item in CONFIG["buying_opportunity"]["metrics"]),
            400,
        )

    def test_scores_are_separate_deterministic_and_bounded(self):
        canonical = dataset()
        first = evaluate_company(
            canonical,
            canonical.companies[0],
            as_of=date(2025, 11, 5),
            scoring_config=CONFIG,
            exclusion_evidence=EVIDENCE,
        )
        second = evaluate_company(
            canonical,
            canonical.companies[0],
            as_of=date(2025, 11, 5),
            scoring_config=CONFIG,
            exclusion_evidence=EVIDENCE,
        )

        self.assertEqual(first, second)
        self.assertEqual(first.company_quality.status, "calculated")
        self.assertEqual(first.buying_opportunity.status, "calculated")
        self.assertLessEqual(first.company_quality.total, Decimal("600"))
        self.assertLessEqual(first.buying_opportunity.total, Decimal("400"))

    def test_hard_exclusion_precedes_calculated_scores(self):
        canonical = dataset(forecast_zero=True)
        result = evaluate_company(
            canonical,
            canonical.companies[0],
            as_of=date(2025, 11, 5),
            scoring_config=CONFIG,
            exclusion_evidence=EVIDENCE,
        )

        self.assertFalse(result.eligible)
        self.assertIn("planned_zero_dividend", result.eligibility_reason)

    def test_future_disclosure_does_not_change_as_of_result(self):
        baseline = dataset()
        with_future = dataset(add_future=True)
        first = evaluate_company(
            baseline,
            baseline.companies[0],
            as_of=date(2025, 11, 5),
            scoring_config=CONFIG,
            exclusion_evidence=EVIDENCE,
        )
        second = evaluate_company(
            with_future,
            with_future.companies[0],
            as_of=date(2025, 11, 5),
            scoring_config=CONFIG,
            exclusion_evidence=EVIDENCE,
        )
        self.assertEqual(first.company_quality, second.company_quality)
        self.assertEqual(first.buying_opportunity, second.buying_opportunity)

    def test_missing_qualitative_evidence_blocks_ranking_without_fake_safe_value(self):
        canonical = dataset()
        result = evaluate_company(
            canonical,
            canonical.companies[0],
            as_of=date(2025, 11, 5),
            scoring_config=CONFIG,
            exclusion_evidence={},
        )
        self.assertFalse(result.eligible)
        self.assertIn("Hard Exclusion unresolved", result.eligibility_reason)


if __name__ == "__main__":
    unittest.main()
