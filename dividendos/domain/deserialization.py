"""Strict deserialization of private canonical store payloads."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Mapping

from .canonical import (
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


def _decimal(value: Any) -> Decimal | None:
    return None if value is None else Decimal(str(value))


def _date(value: Any) -> date:
    return date.fromisoformat(str(value))


def _datetime(value: Any) -> datetime | None:
    return None if value in (None, "") else datetime.fromisoformat(str(value))


def _source(value: Mapping[str, Any]) -> SourceReference:
    return SourceReference(
        provider_id=str(value["provider_id"]),
        source_record_id=str(value["source_record_id"]),
        retrieved_at=_datetime(value.get("retrieved_at")),
    )


def canonical_from_primitive(value: Mapping[str, Any]) -> CanonicalDataset:
    """Build immutable canonical records from a previously written store."""
    companies = tuple(
        Company(
            company_id=str(item["company_id"]),
            security_code=str(item["security_code"]),
            name=str(item["name"]),
            as_of=_date(item["as_of"]),
            source=_source(item["source"]),
            market=item.get("market"),
            sector=item.get("sector"),
            sector_code=item.get("sector_code"),
        )
        for item in value.get("companies", [])
    )
    price_histories = tuple(
        PriceHistory(
            company_id=str(item["company_id"]),
            currency=str(item["currency"]),
            state=DataState(item["state"]),
            points=tuple(
                PricePoint(
                    date=_date(point["date"]),
                    open=_decimal(point.get("open")),
                    high=_decimal(point.get("high")),
                    low=_decimal(point.get("low")),
                    close=_decimal(point.get("close")),
                    volume=_decimal(point.get("volume")),
                    source=_source(point["source"]),
                )
                for point in item.get("points", [])
            ),
        )
        for item in value.get("price_histories", [])
    )
    dividend_histories = tuple(
        DividendHistory(
            company_id=str(item["company_id"]),
            state=DataState(item["state"]),
            events=tuple(
                DividendEvent(
                    record_date=_date(event["record_date"]),
                    payment_date=(
                        _date(event["payment_date"])
                        if event.get("payment_date")
                        else None
                    ),
                    dividend_per_share=_decimal(event.get("dividend_per_share")),
                    currency=str(event["currency"]),
                    status=str(event["status"]),
                    source=_source(event["source"]),
                )
                for event in item.get("events", [])
            ),
        )
        for item in value.get("dividend_histories", [])
    )
    financial_statements = tuple(
        FinancialStatement(
            company_id=str(item["company_id"]),
            period_end=_date(item["period_end"]),
            filing_date=_date(item["filing_date"]),
            accounting_standard=str(item["accounting_standard"]),
            currency=str(item["currency"]),
            facts=tuple(
                FinancialFact(
                    name=str(fact["name"]),
                    value=_decimal(fact.get("value")),
                    unit=str(fact["unit"]),
                    state=DataState(fact["state"]),
                )
                for fact in item.get("facts", [])
            ),
            source=_source(item["source"]),
            disclosed_at=_datetime(item.get("disclosed_at")),
            disclosure_number=item.get("disclosure_number"),
            document_type=item.get("document_type"),
            period_type=item.get("period_type"),
            consolidation_scope=str(item.get("consolidation_scope", "unknown")),
            is_correction=item.get("is_correction"),
        )
        for item in value.get("financial_statements", [])
    )
    corporate_actions = tuple(
        CorporateAction(
            company_id=str(item["company_id"]),
            effective_date=_date(item["effective_date"]),
            action_type=str(item["action_type"]),
            ratio_numerator=_decimal(item.get("ratio_numerator")),
            ratio_denominator=_decimal(item.get("ratio_denominator")),
            source=_source(item["source"]),
        )
        for item in value.get("corporate_actions", [])
    )
    warnings = tuple(
        DataQualityWarning(
            code=str(item["code"]),
            message=str(item["message"]),
            dataset=str(item["dataset"]),
            state=DataState(item["state"]),
            provider_id=item.get("provider_id"),
            company_id=item.get("company_id"),
        )
        for item in value.get("warnings", [])
    )
    return CanonicalDataset(
        schema_version=str(value["schema_version"]),
        companies=companies,
        price_histories=price_histories,
        dividend_histories=dividend_histories,
        financial_statements=financial_statements,
        corporate_actions=corporate_actions,
        warnings=warnings,
    )
