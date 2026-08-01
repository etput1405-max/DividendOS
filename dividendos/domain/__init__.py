"""Provider-neutral DividendOS domain contracts."""

from .canonical import (
    CANONICAL_SCHEMA_VERSION,
    CanonicalDataset,
    Company,
    CorporateAction,
    DataQualityWarning,
    DataState,
    DividendEvent,
    DividendHistory,
    FinancialFact,
    FinancialStatement,
    PriceHistory,
    PricePoint,
    SourceReference,
)
from .evaluation import (
    CompanyEvaluation,
    ExclusionRuleResult,
    MetricResult,
    RiskWarning,
    ScoreResult,
    ValuationMethod,
    ValuationRange,
)

__all__ = [
    "CANONICAL_SCHEMA_VERSION",
    "CanonicalDataset",
    "Company",
    "CorporateAction",
    "DataQualityWarning",
    "DataState",
    "DividendEvent",
    "DividendHistory",
    "FinancialFact",
    "FinancialStatement",
    "PriceHistory",
    "PricePoint",
    "SourceReference",
    "CompanyEvaluation",
    "ExclusionRuleResult",
    "MetricResult",
    "RiskWarning",
    "ScoreResult",
    "ValuationMethod",
    "ValuationRange",
]
