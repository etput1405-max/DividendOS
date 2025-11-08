"""Immutable, provider-neutral data schemas consumed by analysis."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum

CANONICAL_SCHEMA_VERSION = "0.3.0"


class DataState(str, Enum):
    VALID = "valid"
    NOT_APPLICABLE = "not_applicable"
    MISSING = "missing"
    STALE = "stale"
    INVALID = "invalid"
    PROVIDER_FAILURE = "provider_failure"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class SourceReference:
    provider_id: str
    source_record_id: str
    retrieved_at: datetime | None = None


@dataclass(frozen=True)
class DataQualityWarning:
    code: str
    message: str
    dataset: str
    state: DataState
    provider_id: str | None = None
    company_id: str | None = None


@dataclass(frozen=True)
class Company:
    company_id: str
    security_code: str
    name: str
    as_of: date
    source: SourceReference
    market: str | None = None
    sector: str | None = None
    sector_code: str | None = None


@dataclass(frozen=True)
class PricePoint:
    date: date
    open: Decimal | None
    high: Decimal | None
    low: Decimal | None
    close: Decimal | None
    volume: Decimal | None
    source: SourceReference


@dataclass(frozen=True)
class PriceHistory:
    company_id: str
    currency: str
    points: tuple[PricePoint, ...]
    state: DataState


@dataclass(frozen=True)
class DividendEvent:
    record_date: date
    payment_date: date | None
    dividend_per_share: Decimal | None
    currency: str
    status: str
    source: SourceReference


@dataclass(frozen=True)
class DividendHistory:
    company_id: str
    events: tuple[DividendEvent, ...]
    state: DataState


@dataclass(frozen=True)
class FinancialFact:
    name: str
    value: Decimal | None
    unit: str
    state: DataState


@dataclass(frozen=True)
class FinancialStatement:
    company_id: str
    period_end: date
    filing_date: date
    accounting_standard: str
    currency: str
    facts: tuple[FinancialFact, ...]
    source: SourceReference
    disclosed_at: datetime | None = None
    disclosure_number: str | None = None
    document_type: str | None = None
    period_type: str | None = None
    consolidation_scope: str = "unknown"
    is_correction: bool | None = None


@dataclass(frozen=True)
class CorporateAction:
    company_id: str
    effective_date: date
    action_type: str
    ratio_numerator: Decimal | None
    ratio_denominator: Decimal | None
    source: SourceReference


@dataclass(frozen=True)
class CanonicalDataset:
    schema_version: str = CANONICAL_SCHEMA_VERSION
    companies: tuple[Company, ...] = ()
    price_histories: tuple[PriceHistory, ...] = ()
    dividend_histories: tuple[DividendHistory, ...] = ()
    financial_statements: tuple[FinancialStatement, ...] = ()
    corporate_actions: tuple[CorporateAction, ...] = ()
    warnings: tuple[DataQualityWarning, ...] = ()
