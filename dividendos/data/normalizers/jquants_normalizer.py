"""Normalize verified J-Quants API v2 fields into canonical schemas."""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from dividendos.domain import (
    CANONICAL_SCHEMA_VERSION,
    CanonicalDataset,
    Company,
    DataQualityWarning,
    DataState,
    FinancialFact,
    FinancialStatement,
    PriceHistory,
    PricePoint,
    SourceReference,
)

from ..providers import ProviderSnapshot

JST = timezone(timedelta(hours=9))
MISSING_TEXT = {"", "-", "－", "—", "null", "None"}


def canonical_security_code(value: Any) -> str:
    text = "" if value is None else str(value).strip()
    if re.fullmatch(r"\d{5}", text) and text.endswith("0"):
        return text[:4]
    return text


def _text(record: Mapping[str, Any], key: str) -> str:
    value = record.get(key)
    return "" if value is None else str(value).strip()


def _decimal(record: Mapping[str, Any], key: str) -> Decimal | None:
    text = _text(record, key).replace(",", "")
    if text in MISSING_TEXT:
        return None
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"invalid decimal in J-Quants field {key}") from exc


def _first_decimal(
    record: Mapping[str, Any],
    *keys: str,
) -> Decimal | None:
    for key in keys:
        if key in record:
            return _decimal(record, key)
    return None


def _flag_decimal(record: Mapping[str, Any], key: str) -> Decimal | None:
    text = _text(record, key).lower()
    if text in MISSING_TEXT:
        return None
    if text in {"true", "1", "yes"}:
        return Decimal("1")
    if text in {"false", "0", "no"}:
        return Decimal("0")
    raise ValueError(f"invalid boolean flag in J-Quants field {key}")


def _date(record: Mapping[str, Any], key: str) -> date:
    text = _text(record, key)
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"invalid date in J-Quants field {key}") from exc


def _disclosed_at(record: Mapping[str, Any]) -> datetime:
    day = _date(record, "DiscDate")
    clock_text = _text(record, "DiscTime")
    try:
        clock = time.fromisoformat(clock_text) if clock_text else time.min
    except ValueError as exc:
        raise ValueError("invalid time in J-Quants field DiscTime") from exc
    return datetime.combine(day, clock, tzinfo=JST)


def _source(
    snapshot: ProviderSnapshot,
    record_id: str,
) -> SourceReference:
    return SourceReference(
        provider_id=snapshot.provider_id,
        source_record_id=record_id,
        retrieved_at=snapshot.retrieved_at,
    )


FACT_FIELDS = {
    "revenue": ("Sales", "NCSales", "JPY"),
    "operating_income": ("OP", "NCOP", "JPY"),
    "ordinary_income": ("OdP", "NCOdP", "JPY"),
    "net_income": ("NP", "NCNP", "JPY"),
    "eps": ("EPS", "NCEPS", "JPY_per_share"),
    "diluted_eps": ("DEPS", "", "JPY_per_share"),
    "total_assets": ("TA", "NCTA", "JPY"),
    "equity": ("Eq", "NCEq", "JPY"),
    "equity_ratio": ("EqAR", "NCEqAR", "ratio"),
    "bps": ("BPS", "NCBPS", "JPY_per_share"),
    "operating_cash_flow": ("CFO", "", "JPY"),
    "investing_cash_flow": ("CFI", "", "JPY"),
    "financing_cash_flow": ("CFF", "", "JPY"),
    "cash_and_equivalents": ("CashEq", "", "JPY"),
    "dividend_per_share_annual": ("DivAnn", "", "JPY_per_share"),
    "total_dividend_paid_annual": ("DivTotalAnn", "", "JPY"),
    "payout_ratio_annual": ("PayoutRatioAnn", "", "ratio"),
    "forecast_dividend_per_share_annual": ("FDivAnn", "", "JPY_per_share"),
    "forecast_total_dividend_paid_annual": ("FDivTotalAnn", "", "JPY"),
    "forecast_payout_ratio_annual": ("FPayoutRatioAnn", "", "ratio"),
    "forecast_eps": ("FEPS", "FNCEPS", "JPY_per_share"),
    "shares_outstanding_including_treasury": ("ShOutFY", "", "shares"),
    "treasury_shares": ("TrShFY", "", "shares"),
    "average_shares": ("AvgSh", "", "shares"),
    "retrospective_restatement": ("RetroRst", "", "flag"),
}


class JQuantsNormalizer:
    schema_version = CANONICAL_SCHEMA_VERSION

    def normalize(self, snapshot: ProviderSnapshot) -> CanonicalDataset:
        warnings = [
            DataQualityWarning(
                code=notice.code,
                message=notice.message,
                dataset=notice.dataset_id or "provider",
                state=(
                    DataState.UNSUPPORTED
                    if "UNAVAILABLE" in notice.code
                    else DataState.MISSING
                ),
                provider_id=snapshot.provider_id,
            )
            for notice in snapshot.notices
        ]
        companies = self._companies(snapshot, warnings)
        prices = self._prices(snapshot, warnings)
        financials = self._financials(snapshot, warnings)
        return CanonicalDataset(
            schema_version=self.schema_version,
            companies=tuple(sorted(companies, key=lambda item: item.company_id)),
            price_histories=tuple(
                sorted(prices, key=lambda item: (item.company_id, item.currency))
            ),
            financial_statements=tuple(
                sorted(
                    financials,
                    key=lambda item: (
                        item.company_id,
                        item.period_end,
                        item.disclosed_at or datetime.min.replace(tzinfo=timezone.utc),
                        item.consolidation_scope,
                    ),
                )
            ),
            warnings=tuple(warnings),
        )

    @staticmethod
    def _warn(
        warnings: list[DataQualityWarning],
        snapshot: ProviderSnapshot,
        dataset: str,
        row_number: int,
        error: ValueError,
        company_id: str | None = None,
    ) -> None:
        warnings.append(
            DataQualityWarning(
                code="JQUANTS_ROW_INVALID",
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
            snapshot.records_for("listed_companies"), start=1
        ):
            company_id = canonical_security_code(record.get("Code"))
            try:
                if not company_id or not _text(record, "CoName"):
                    raise ValueError("Code and CoName are required")
                result.append(
                    Company(
                        company_id=company_id,
                        security_code=company_id,
                        name=_text(record, "CoName"),
                        as_of=_date(record, "Date"),
                        market=_text(record, "MktNm") or None,
                        sector=_text(record, "S33Nm") or None,
                        sector_code=_text(record, "S33") or None,
                        source=_source(
                            snapshot,
                            f"master:{_text(record, 'Date')}:{_text(record, 'Code')}",
                        ),
                    )
                )
            except ValueError as exc:
                self._warn(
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
        grouped: dict[str, list[PricePoint]] = defaultdict(list)
        adjusted_fallback_reported = False
        for row_number, record in enumerate(
            snapshot.records_for("daily_prices"), start=1
        ):
            company_id = canonical_security_code(record.get("Code"))
            try:
                if not company_id:
                    raise ValueError("Code is required")
                price_date = _date(record, "Date")
                raw_basis = any(
                    key in record
                    for key in ("O", "H", "L", "C", "Vo", "Open", "Close")
                )
                if raw_basis:
                    open_value = _first_decimal(record, "O", "Open")
                    high_value = _first_decimal(record, "H", "High")
                    low_value = _first_decimal(record, "L", "Low")
                    close_value = _first_decimal(record, "C", "Close")
                    volume_value = _first_decimal(record, "Vo", "Volume")
                    source_prefix = "price-unadjusted"
                else:
                    open_value = _first_decimal(record, "AdjO", "AdjustmentOpen")
                    high_value = _first_decimal(record, "AdjH", "AdjustmentHigh")
                    low_value = _first_decimal(record, "AdjL", "AdjustmentLow")
                    close_value = _first_decimal(record, "AdjC", "AdjustmentClose")
                    volume_value = _first_decimal(record, "AdjVo", "AdjustmentVolume")
                    source_prefix = "price-adjusted-fallback"
                    if not adjusted_fallback_reported:
                        warnings.append(
                            DataQualityWarning(
                                code="JQUANTS_UNADJUSTED_PRICE_MISSING",
                                message=(
                                    "J-Quants response omitted unadjusted OHLC; "
                                    "adjusted fallback is stored but Evaluation v2 rejects it"
                                ),
                                dataset="daily_prices",
                                state=DataState.MISSING,
                                provider_id=snapshot.provider_id,
                            )
                        )
                        adjusted_fallback_reported = True
                grouped[company_id].append(
                    PricePoint(
                        date=price_date,
                        open=open_value,
                        high=high_value,
                        low=low_value,
                        close=close_value,
                        volume=volume_value,
                        source=_source(
                            snapshot,
                            f"{source_prefix}:{_text(record, 'Date')}:{_text(record, 'Code')}",
                        ),
                    )
                )
            except ValueError as exc:
                self._warn(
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
                currency="JPY",
                points=tuple(sorted(points, key=lambda item: item.date)),
                state=DataState.VALID,
            )
            for company_id, points in grouped.items()
        ]

    def _facts(
        self,
        record: Mapping[str, Any],
        *,
        use_non_consolidated: bool,
    ) -> tuple[FinancialFact, ...]:
        result: list[FinancialFact] = []
        for name, (primary, non_consolidated, unit) in FACT_FIELDS.items():
            field = non_consolidated if use_non_consolidated else primary
            value = (
                _flag_decimal(record, field)
                if field and unit == "flag"
                else _decimal(record, field)
                if field
                else None
            )
            if unit == "ratio" and value is not None and value > 1:
                value = value / Decimal("100")
            result.append(
                FinancialFact(
                    name=name,
                    value=value,
                    unit=unit,
                    state=DataState.VALID if value is not None else DataState.MISSING,
                )
            )
        return tuple(result)

    @staticmethod
    def _has_scope_values(
        record: Mapping[str, Any],
        fields: tuple[str, ...],
    ) -> bool:
        return any(_text(record, field) not in MISSING_TEXT for field in fields)

    def _financials(
        self,
        snapshot: ProviderSnapshot,
        warnings: list[DataQualityWarning],
    ) -> list[FinancialStatement]:
        result: list[FinancialStatement] = []
        for row_number, record in enumerate(
            snapshot.records_for("financials"), start=1
        ):
            company_id = canonical_security_code(record.get("Code"))
            try:
                if not company_id:
                    raise ValueError("Code is required")
                disclosed_at = _disclosed_at(record)
                disclosure_number = _text(record, "DiscNo")
                period_end = _date(record, "CurPerEn")
                document_type = _text(record, "DocType")
                primary_scope = (
                    "non_consolidated"
                    if "NonConsolidated" in document_type
                    else "consolidated"
                )
                source_id = (
                    disclosure_number
                    or f"{_text(record, 'DiscDate')}:{_text(record, 'Code')}:{document_type}"
                )
                if self._has_scope_values(record, ("Sales", "NP", "TA", "Eq")):
                    result.append(
                        FinancialStatement(
                            company_id=company_id,
                            period_end=period_end,
                            filing_date=disclosed_at.date(),
                            disclosed_at=disclosed_at,
                            disclosure_number=disclosure_number or None,
                            document_type=document_type or None,
                            period_type=_text(record, "CurPerType") or None,
                            consolidation_scope=primary_scope,
                            is_correction=None,
                            accounting_standard="unknown",
                            currency="JPY",
                            facts=self._facts(
                                record,
                                use_non_consolidated=False,
                            ),
                            source=_source(
                                snapshot,
                                f"{source_id}:{primary_scope}",
                            ),
                        )
                    )
                if (
                    primary_scope != "non_consolidated"
                    and self._has_scope_values(
                        record,
                        ("NCSales", "NCNP", "NCTA", "NCEq"),
                    )
                ):
                    result.append(
                        FinancialStatement(
                            company_id=company_id,
                            period_end=period_end,
                            filing_date=disclosed_at.date(),
                            disclosed_at=disclosed_at,
                            disclosure_number=disclosure_number or None,
                            document_type=document_type or None,
                            period_type=_text(record, "CurPerType") or None,
                            consolidation_scope="non_consolidated",
                            is_correction=None,
                            accounting_standard="unknown",
                            currency="JPY",
                            facts=self._facts(
                                record,
                                use_non_consolidated=True,
                            ),
                            source=_source(
                                snapshot,
                                f"{source_id}:non_consolidated",
                            ),
                        )
                    )
            except ValueError as exc:
                self._warn(
                    warnings,
                    snapshot,
                    "financials",
                    row_number,
                    exc,
                    company_id or None,
                )
        return result
