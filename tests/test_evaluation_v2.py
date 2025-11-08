import json
import unittest
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from dividendos.application.decision_presentation import (
    decision_label,
    investment_state,
    priority_index,
)
from dividendos.application.evaluation_v2 import company_quality, evaluate_company
from dividendos.domain import (
    CanonicalDataset,
    Company,
    CompanyEvaluation,
    DataState,
    FinancialFact,
    FinancialStatement,
    PriceHistory,
    PricePoint,
    RiskWarning,
    ScoreResult,
    SourceReference,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config" / "scoring.json").read_text(encoding="utf-8"))
SOURCE = SourceReference("test", "test")
EVIDENCE = {
    "planned_delisting": {"status": "not_triggered", "reason": "test evidence"},
    "going_concern_uncertainty": {
        "status": "not_triggered",
        "reason": "test evidence",
    },
    "serious_accounting_fraud": {
        "status": "not_triggered",
        "reason": "test evidence",
    },
    "serious_accounting_problem": {
        "status": "not_triggered",
        "reason": "test evidence",
    },
}


def _facts(year):
    multiplier = Decimal(str(year - 2019))
    values = {
        "revenue": Decimal("1000000000") * multiplier,
        "operating_income": Decimal("200000000") * multiplier,
        "net_income": Decimal("120000000") * multiplier,
        "eps": Decimal("100") * multiplier,
        "total_assets": Decimal("2000000000") * multiplier,
        "equity": Decimal("1200000000") * multiplier,
        "equity_ratio": Decimal("0.6"),
        "bps": Decimal("1000") * multiplier,
        "operating_cash_flow": Decimal("180000000") * multiplier,
        "investing_cash_flow": Decimal("-40000000") * multiplier,
        "cash_and_equivalents": Decimal("400000000") * multiplier,
        "dividend_per_share_annual": Decimal("40") * multiplier,
        "total_dividend_paid_annual": Decimal("40000000") * multiplier,
        "payout_ratio_annual": Decimal("0.4"),
        "forecast_dividend_per_share_annual": Decimal("44") * multiplier,
        "forecast_payout_ratio_annual": Decimal("0.4"),
        "forecast_eps": Decimal("110") * multiplier,
        "shares_outstanding_including_treasury": Decimal("1000000"),
        "treasury_shares": Decimal("0"),
        "retrospective_restatement": Decimal("0"),
    }
    return tuple(
        FinancialFact(name, value, "test", DataState.VALID)
        for name, value in values.items()
    )


def _statement(year):
    return FinancialStatement(
        company_id="1234",
        period_end=date(year, 3, 31),
        filing_date=date(year, 5, 10),
        accounting_standard="test",
        currency="JPY",
        facts=_facts(year),
        source=SourceReference("test", f"F-{year}"),
        disclosed_at=datetime(year, 5, 10, tzinfo=timezone.utc),
        disclosure_number=f"F-{year}",
        document_type="FY",
        period_type="FY",
        consolidation_scope="consolidated",
    )


def _dataset(*, forecast_zero=False):
    company = Company(
        "1234",
        "1234",
        "評価式v2テスト会社",
        date(2025, 11, 5),
        SOURCE,
        market="プライム",
        sector_code="3650",
    )
    statements = [_statement(2021), _statement(2022), _statement(2023)]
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
    points = []
    cursor = date(2021, 5, 11)
    while len(points) < 800:
        if cursor.weekday() < 5:
            sequence = Decimal(len(points))
            cycle = Decimal(len(points) % 80)
            close = Decimal("1800") + sequence / Decimal("20") - cycle
            points.append(
                PricePoint(
                    cursor,
                    close,
                    close + Decimal("10"),
                    close - Decimal("10"),
                    close,
                    Decimal("10000"),
                    SourceReference("test", f"P-{cursor.isoformat()}"),
                )
            )
        cursor += timedelta(days=1)
    return CanonicalDataset(
        companies=(company,),
        price_histories=(
            PriceHistory("1234", "JPY", tuple(points), DataState.VALID),
        ),
        financial_statements=tuple(statements),
    )


class EvaluationV2Tests(unittest.TestCase):
    def test_config_weights_and_components_match_constitution(self):
        quality = CONFIG["company_quality"]
        opportunity = CONFIG["buying_opportunity"]
        self.assertEqual(quality["maximum"], 600)
        self.assertEqual(sum(item["weight"] for item in quality["metrics"]), 600)
        self.assertEqual(
            sum(item["maximum"] for item in quality["components"]),
            600,
        )
        self.assertEqual(opportunity["maximum"], 400)
        self.assertEqual(
            sum(item["weight"] for item in opportunity["metrics"]),
            400,
        )
        self.assertEqual(
            sum(item["maximum"] for item in opportunity["components"]),
            400,
        )

    def test_v2_is_deterministic_calculable_and_has_fair_value_range(self):
        canonical = _dataset()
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
        self.assertTrue(first.eligible)
        self.assertEqual(first.valuation.status, "calculated")
        self.assertGreaterEqual(len(first.valuation.methods), 2)
        self.assertLessEqual(first.company_quality.total, Decimal("600"))
        self.assertLessEqual(first.buying_opportunity.total, Decimal("400"))
        self.assertEqual(
            priority_index(first, CONFIG),
            (first.arithmetic_total / Decimal("10")).quantize(Decimal("0.1")),
        )

    def test_hard_exclusion_still_precedes_complete_scores(self):
        canonical = _dataset(forecast_zero=True)
        result = evaluate_company(
            canonical,
            canonical.companies[0],
            as_of=date(2025, 11, 5),
            scoring_config=CONFIG,
            exclusion_evidence=EVIDENCE,
        )
        self.assertFalse(result.eligible)
        self.assertIn("planned_zero_dividend", result.eligibility_reason)
        self.assertEqual(investment_state(result, CONFIG), "hard_excluded")

    def test_unknown_hard_exclusion_is_ranked_but_labeled_for_review(self):
        canonical = _dataset()
        result = evaluate_company(
            canonical,
            canonical.companies[0],
            as_of=date(2025, 11, 5),
            scoring_config=CONFIG,
            exclusion_evidence={},
        )
        self.assertTrue(result.eligible)
        self.assertIsNotNone(priority_index(result, CONFIG))
        self.assertEqual(investment_state(result, CONFIG), "evidence_required")
        self.assertIn("risk evidence unresolved", result.eligibility_reason)

    def test_missing_metrics_are_provisionally_normalized_not_zero_filled(self):
        canonical = _dataset()
        changed_statements = []
        for statement in canonical.financial_statements:
            facts = tuple(
                fact
                for fact in statement.facts
                if fact.name != "dividend_per_share_annual"
            )
            changed_statements.append(
                FinancialStatement(**{**statement.__dict__, "facts": facts})
            )
        score = company_quality(
            canonical.companies[0],
            tuple(changed_statements),
            CONFIG,
        )
        self.assertEqual(score.status, "provisional")
        self.assertIsNotNone(score.total)
        missing = [metric for metric in score.metrics if metric.points is None]
        self.assertTrue(missing)
        self.assertTrue(all(metric.status == "missing" for metric in missing))
        available = [metric for metric in score.metrics if metric.points is not None]
        expected = (
            sum(metric.points for metric in available)
            / sum(metric.maximum for metric in available)
            * score.maximum
        ).quantize(Decimal("0.01"))
        self.assertEqual(score.total, expected)

    def test_high_risk_holds_without_subtracting_priority_index(self):
        score_quality = ScoreResult(
            "company_quality",
            "calculated",
            Decimal("500"),
            Decimal("600"),
            (),
        )
        score_opportunity = ScoreResult(
            "buying_opportunity",
            "calculated",
            Decimal("300"),
            Decimal("400"),
            (),
        )
        result = CompanyEvaluation(
            company_id="1234",
            company_name="Test",
            rule_version=CONFIG["rule_version"],
            as_of=date(2025, 11, 5),
            eligible=True,
            eligibility_reason="eligible",
            hard_exclusions=(),
            company_quality=score_quality,
            buying_opportunity=score_opportunity,
            risks=(
                RiskWarning("test_high", "high", "test warning"),
            ),
        )
        self.assertEqual(priority_index(result, CONFIG), Decimal("80.0"))
        self.assertEqual(investment_state(result, CONFIG), "investment_hold")
        self.assertEqual(decision_label(result, CONFIG), ("investment_hold", "投資保留"))
        self.assertEqual(result.arithmetic_total, Decimal("800"))

    def test_missing_history_is_not_replaced_with_zero(self):
        canonical = _dataset()
        canonical = CanonicalDataset(
            companies=canonical.companies,
            financial_statements=canonical.financial_statements,
        )
        result = evaluate_company(
            canonical,
            canonical.companies[0],
            as_of=date(2025, 11, 5),
            scoring_config=CONFIG,
            exclusion_evidence=EVIDENCE,
        )
        self.assertIsNone(result.buying_opportunity.total)
        self.assertIsNone(priority_index(result, CONFIG))
        self.assertFalse(result.eligible)


if __name__ == "__main__":
    unittest.main()
