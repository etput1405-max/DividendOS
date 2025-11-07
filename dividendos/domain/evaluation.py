"""Immutable outputs of the deterministic investment evaluation engine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass(frozen=True)
class MetricResult:
    metric_id: str
    status: str
    raw_value: Decimal | None
    points: Decimal | None
    maximum: Decimal
    reason: str | None = None


@dataclass(frozen=True)
class ScoreResult:
    dimension: str
    status: str
    total: Decimal | None
    maximum: Decimal
    metrics: tuple[MetricResult, ...]
    reason: str | None = None
    history_start: date | None = None
    history_end: date | None = None
    observation_count: int = 0


@dataclass(frozen=True)
class ExclusionRuleResult:
    rule_id: str
    status: str
    reason: str
    source_reference: str | None = None


@dataclass(frozen=True)
class RiskWarning:
    rule_id: str
    level: str
    message: str
    observed_value: Decimal | int | bool | None = None
    category: str | None = None
    observed_at: date | datetime | None = None
    source_reference: str | None = None
    active: bool = True


@dataclass(frozen=True)
class ValuationMethod:
    method_id: str
    value: Decimal
    evidence_value: Decimal
    evidence_label: str


@dataclass(frozen=True)
class ValuationRange:
    status: str
    currency: str
    conservative: Decimal | None
    standard: Decimal | None
    optimistic: Decimal | None
    buy_reference: Decimal | None
    strong_buy_reference: Decimal | None
    margin_of_safety: Decimal | None
    methods: tuple[ValuationMethod, ...]
    reason: str | None = None


@dataclass(frozen=True)
class CompanyEvaluation:
    company_id: str
    company_name: str
    rule_version: str
    as_of: date
    eligible: bool
    eligibility_reason: str
    hard_exclusions: tuple[ExclusionRuleResult, ...]
    company_quality: ScoreResult
    buying_opportunity: ScoreResult
    risks: tuple[RiskWarning, ...]
    latest_price_date: date | None = None
    latest_financial_disclosed_at: datetime | None = None
    valuation: ValuationRange | None = None

    @property
    def arithmetic_total(self) -> Decimal | None:
        if self.company_quality.total is None or self.buying_opportunity.total is None:
            return None
        return self.company_quality.total + self.buying_opportunity.total
