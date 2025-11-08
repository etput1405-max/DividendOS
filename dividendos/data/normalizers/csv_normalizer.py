"""Normalize the canonical five-file CSV bundle into immutable schemas."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from dividendos.domain import (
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

from ..providers import ProviderSnapshot

FINANCIAL_FACT_NAMES = (
    "revenue",
    "operating_income",
    "net_income",
    "total_assets",
    "equity",
    "interest_bearing_debt",
    "operating_cash_flow",
    "investing_cash_flow",
    "dividends_paid",
    "shares_outstanding",
)


def _text(record: Mapping[str, Any], key: str) -> str:
    value = record.get(key)
    return "" if value is None else str(value).strip()


def _decimal(value: str) -> Decimal | None:
    normalized = value.replace(",", "").strip()
    if not normalized:
        return None
    try:
        return Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError(f"invalid decimal value for canonical field: {value}") from exc


def _date(value: str, field_name: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"invalid ISO date in {field_name}") from exc


def _source(
    snapshot: ProviderSnapshot,
    record: Mapping[str, Any],
) -> SourceReference:
    provider_id = _text(record, "source_name") or snapshot.provider_id
    return SourceReference(
        provider_id=provider_id,
        source_record_id=_text(record, "source_record_id"),
        retrieved_at=snapshot.retrieved_at,
    )


class CSVNormalizer:
    schema_version = CANONICAL_SCHEMA_VERSION

    def normalize(self, snapshot: ProviderSnapshot) -> CanonicalDataset:
        warnings = [
            DataQualityWarning(
                code=notice.code,
                message=notice.message,
                dataset=notice.dataset_id or "provider",
                state=DataState.MISSING,
                provider_id=snapshot.provider_id,
            )
            for notice in snapshot.notices
        ]
        companies = self._companies(snapshot, warnings)
        price_histories = self._prices(snapshot, warnings)
        dividend_histories = self._dividends(snapshot, warnings)
        financial_statements = self._financials(snapshot, warnings)
        corporate_actions = self._corporate_actions(snapshot, warnings)
        return CanonicalDataset(
            schema_version=self.schema_version,
            companies=tuple(sorted(companies, key=lambda item: item.company_id)),
            price_histories=tuple(
                sorted(price_histories, key=lambda item: (item.company_id, item.currency))
            ),
            dividend_histories=tuple(
                sorted(dividend_histories, key=lambda item: item.company_id)
            ),
            financial_statements=tuple(
                sorted(
                    financial_statements,
                    key=lambda item: (item.company_id, item.period_end),
                )
            ),
            corporate_actions=tuple(
                sorted(
                    corporate_actions,
                    key=lambda item: (item.company_id, item.effective_date),
                )
            ),
            warnings=tuple(warnings),
        )

    @staticmethod
    def _row_warning(
        warnings: list[DataQualityWarning],
        snapshot: ProviderSnapshot,
        dataset: str,
        row_number: int,
        error: ValueError,
        company_id: str | None = None,
    ) -> None:
        warnings.append(
            DataQualityWarning(
                code="CSV_ROW_INVALID",
                message=f"{dataset} row {row_number}: {error}",
                dataset=dataset,
                state=DataState.INVALID,
                provider_id=snapshot.provider_id,
                company_id=company_id,
            )
        )

    def _companies(
        self,
        snapshot: ProviderSnapshot,
        warnings: list[DataQualityWarning],
    ) -> list[Company]:
        result: list[Company] = []
        for row_number, record in enumerate(
            snapshot.records_for("listed_companies"),
            start=2,
        ):
            company_id = _text(record, "security_code")
            try:
                if not company_id or not _text(record, "company_name"):
                    raise ValueError("security_code and company_name are required")
                result.append(
                    Company(
                        company_id=company_id,
                        security_code=company_id,
                        name=_text(record, "company_name"),
                        market=_text(record, "market") or None,
                        sector=_text(record, "sector") or None,
                        as_of=_date(_text(record, "as_of"), "as_of"),
                        source=_source(snapshot, record),
                    )
                )
            except ValueError as exc:
                self._row_warning(
                    warnings,
                    snapshot,
                    "listed_companies",
                    row_number,
                    exc,
                    company_id or None,
                )
        return result

    def _prices(
        self,
        snapshot: ProviderSnapshot,
        warnings: list[DataQualityWarning],
    ) -> list[PriceHistory]:
        grouped: dict[tuple[str, str], list[PricePoint]] = defaultdict(list)
        for row_number, record in enumerate(
            snapshot.records_for("daily_prices"),
            start=2,
        ):
            company_id = _text(record, "security_code")
            currency = _text(record, "currency")
            try:
                if not company_id or not currency:
                    raise ValueError("security_code and currency are required")
                grouped[(company_id, currency)].append(
                    PricePoint(
                        date=_date(_text(record, "date"), "date"),
                        open=_decimal(_text(record, "open")),
                        high=_decimal(_text(record, "high")),
                        low=_decimal(_text(record, "low")),
                        close=_decimal(_text(record, "close")),
                        volume=_decimal(_text(record, "volume")),
                        source=_source(snapshot, record),
                    )
                )
            except ValueError as exc:
                self._row_warning(
                    warnings,
                    snapshot,
                    "daily_prices",
                    row_number,
                    exc,
                    company_id or None,
                )
        return [
            PriceHistory(
                company_id=company_id,
                currency=currency,
                points=tuple(sorted(points, key=lambda item: item.date)),
                state=DataState.VALID,
            )
            for (company_id, currency), points in grouped.items()
        ]

    def _dividends(
        self,
        snapshot: ProviderSnapshot,
        warnings: list[DataQualityWarning],
    ) -> list[DividendHistory]:
        grouped: dict[str, list[DividendEvent]] = defaultdict(list)
        for row_number, record in enumerate(
            snapshot.records_for("dividends"),
            start=2,
        ):
            company_id = _text(record, "security_code")
            try:
                if not company_id:
                    raise ValueError("security_code is required")
                payment_text = _text(record, "payment_date")
                grouped[company_id].append(
                    DividendEvent(
                        record_date=_date(
                            _text(record, "record_date"),
                            "record_date",
                        ),
                        payment_date=(
                            _date(payment_text, "payment_date")
                            if payment_text
                            else None
                        ),
                        dividend_per_share=_decimal(
                            _text(record, "dividend_per_share")
                        ),
                        currency=_text(record, "currency"),
                        status=_text(record, "status"),
                        source=_source(snapshot, record),
                    )
                )
            except ValueError as exc:
                self._row_warning(
                    warnings,
                    snapshot,
                    "dividends",
                    row_number,
                    exc,
                    company_id or None,
                )
        return [
            DividendHistory(
                company_id=company_id,
                events=tuple(sorted(events, key=lambda item: item.record_date)),
                state=DataState.VALID,
            )
            for company_id, events in grouped.items()
        ]

    def _financials(
        self,
        snapshot: ProviderSnapshot,
        warnings: list[DataQualityWarning],
    ) -> list[FinancialStatement]:
        result: list[FinancialStatement] = []
        for row_number, record in enumerate(
            snapshot.records_for("financials"),
            start=2,
        ):
            company_id = _text(record, "security_code")
            try:
                if not company_id:
                    raise ValueError("security_code is required")
                facts = tuple(
                    FinancialFact(
                        name=name,
                        value=_decimal(_text(record, name)),
                        unit=(
                            "shares"
                            if name == "shares_outstanding"
                            else _text(record, "currency")
                        ),
                        state=(
                            DataState.VALID
                            if _text(record, name)
                            else DataState.MISSING
                        ),
                    )
                    for name in FINANCIAL_FACT_NAMES
                )
                result.append(
                    FinancialStatement(
                        company_id=company_id,
                        period_end=_date(
                            _text(record, "period_end"),
                            "period_end",
                        ),
                        filing_date=_date(
                            _text(record, "filing_date"),
                            "filing_date",
                        ),
                        accounting_standard=_text(
                            record,
                            "accounting_standard",
                        ),
                        currency=_text(record, "currency"),
                        facts=facts,
                        source=_source(snapshot, record),
                    )
                )
            except ValueError as exc:
                self._row_warning(
                    warnings,
                    snapshot,
                    "financials",
                    row_number,
                    exc,
                    company_id or None,
                )
        return result

    def _corporate_actions(
        self,
        snapshot: ProviderSnapshot,
        warnings: list[DataQualityWarning],
    ) -> list[CorporateAction]:
        result: list[CorporateAction] = []
        for row_number, record in enumerate(
            snapshot.records_for("corporate_actions"),
            start=2,
        ):
            company_id = _text(record, "security_code")
            try:
                if not company_id:
                    raise ValueError("security_code is required")
                result.append(
                    CorporateAction(
                        company_id=company_id,
                        effective_date=_date(
                            _text(record, "effective_date"),
                            "effective_date",
                        ),
                        action_type=_text(record, "action_type"),
                        ratio_numerator=_decimal(
                            _text(record, "ratio_numerator")
                        ),
                        ratio_denominator=_decimal(
                            _text(record, "ratio_denominator")
                        ),
                        source=_source(snapshot, record),
                    )
                )
            except ValueError as exc:
                self._row_warning(
                    warnings,
                    snapshot,
                    "corporate_actions",
                    row_number,
                    exc,
                    company_id or None,
                )
        return result
