"""Plan safe partial analysis from canonical coverage only."""

from __future__ import annotations

from dataclasses import dataclass

from dividendos.domain import CanonicalDataset


@dataclass(frozen=True)
class EvaluationCapability:
    capability: str
    data_status: str
    execution_status: str
    reason: str


@dataclass(frozen=True)
class EvaluationPlan:
    company_quality: EvaluationCapability
    buying_opportunity: EvaluationCapability
    risk_engine: EvaluationCapability
    hard_exclusion: EvaluationCapability


def _capability(
    name: str,
    available: bool,
    rule_version: str,
    missing_reason: str,
) -> EvaluationCapability:
    if not available:
        return EvaluationCapability(
            capability=name,
            data_status="missing",
            execution_status="skipped",
            reason=missing_reason,
        )
    if rule_version == "unapproved":
        return EvaluationCapability(
            capability=name,
            data_status="available",
            execution_status="skipped",
            reason="Production rules are unapproved",
        )
    return EvaluationCapability(
        capability=name,
        data_status="available",
        execution_status="ready",
        reason=(
            "The rule engine can execute; company-level evidence sufficiency "
            "is decided separately"
        ),
    )


def plan_evaluation(
    dataset: CanonicalDataset,
    rule_version: str,
) -> EvaluationPlan:
    has_financials = bool(dataset.financial_statements)
    has_prices = bool(dataset.price_histories)
    has_dividends = bool(dataset.dividend_histories)
    return EvaluationPlan(
        company_quality=_capability(
            "company_quality",
            has_financials,
            rule_version,
            "Financial statements are missing",
        ),
        buying_opportunity=_capability(
            "buying_opportunity",
            has_prices,
            rule_version,
            "Price history is missing",
        ),
        risk_engine=_capability(
            "risk_engine",
            has_financials or has_dividends,
            rule_version,
            "Financial and dividend evidence are missing",
        ),
        hard_exclusion=_capability(
            "hard_exclusion",
            has_financials or has_dividends,
            rule_version,
            "Required exclusion evidence is missing",
        ),
    )
