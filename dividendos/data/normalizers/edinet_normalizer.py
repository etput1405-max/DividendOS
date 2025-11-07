"""Normalize exact EDINET annual-report CSV concepts into canonical facts."""

from __future__ import annotations

import calendar
import csv
import io
import re
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from dividendos.domain import (
    CANONICAL_SCHEMA_VERSION,
    CanonicalDataset,
    DataQualityWarning,
    DataState,
    FinancialFact,
    FinancialStatement,
    SourceReference,
)

from ..providers import ProviderSnapshot

JST = timezone(timedelta(hours=9))
MISSING_VALUES = {"", "-", "－", "―", "—", "null", "None"}
ANNUAL_HEADER = (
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
SUMMARY_CONTEXT = re.compile(
    r"^(CurrentYear|Prior([1-4])Year)(Duration|Instant)"
    r"(_NonConsolidatedMember)?$"
)
DETAIL_CONTEXT = re.compile(
    r"^(CurrentYear|Prior1Year)(Duration|Instant)$"
)

# Exact, audited mapping. Similar-looking concepts are intentionally excluded.
SUMMARY_FACTS: dict[str, tuple[str, str]] = {
    "jpcrp_cor:NetSalesSummaryOfBusinessResults": ("revenue", "JPY"),
    "jpcrp_cor:ProfitLossAttributableToOwnersOfParentSummaryOfBusinessResults": (
        "net_income",
        "JPY",
    ),
    "jpcrp_cor:NetIncomeLossSummaryOfBusinessResults": ("net_income", "JPY"),
    "jpcrp_cor:TotalAssetsSummaryOfBusinessResults": ("total_assets", "JPY"),
    "jpcrp_cor:NetAssetsSummaryOfBusinessResults": ("net_assets", "JPY"),
    "jpcrp_cor:NetAssetsPerShareSummaryOfBusinessResults": (
        "bps",
        "JPYPerShares",
    ),
    "jpcrp_cor:BasicEarningsLossPerShareSummaryOfBusinessResults": (
        "eps",
        "JPYPerShares",
    ),
    "jpcrp_cor:EquityToAssetRatioSummaryOfBusinessResults": (
        "equity_ratio",
        "pure",
    ),
    "jpcrp_cor:RateOfReturnOnEquitySummaryOfBusinessResults": ("roe", "pure"),
    "jpcrp_cor:NetCashProvidedByUsedInOperatingActivitiesSummaryOfBusinessResults": (
        "operating_cash_flow",
        "JPY",
    ),
    "jpcrp_cor:NetCashProvidedByUsedInInvestingActivitiesSummaryOfBusinessResults": (
        "investing_cash_flow",
        "JPY",
    ),
    "jpcrp_cor:CashAndCashEquivalentsSummaryOfBusinessResults": (
        "cash_and_equivalents",
        "JPY",
    ),
    "jpcrp_cor:DividendPaidPerShareSummaryOfBusinessResults": (
        "dividend_per_share_annual",
        "JPYPerShares",
    ),
    "jpcrp_cor:PayoutRatioSummaryOfBusinessResults": (
        "payout_ratio_annual",
        "pure",
    ),
}
DETAIL_FACTS: dict[str, tuple[str, str]] = {
    "jppfs_cor:OperatingIncome": ("operating_income", "JPY"),
    "jppfs_cor:Equity": ("equity", "JPY"),
    "jppfs_cor:NetSales": ("revenue", "JPY"),
}
PARENT_DISTRIBUTION_FACTS = {
    "dividend_per_share_annual",
    "payout_ratio_annual",
}
ISSUED_SHARES_CONCEPT = (
    "jpcrp_cor:"
    "NumberOfIssuedSharesAsOfFiscalYearEndIssuedSharesTotalNumberOfSharesEtc"
)
TREASURY_SHARES_CONCEPT = (
    "jpcrp_cor:TotalNumberOfSharesHeldTreasurySharesEtc"
)
GOING_CONCERN_CONCEPTS = {
    "jpcrp_cor:NotesUncertaintiesOfEntitysAbilityToContinueAsGoingConcernConsolidatedFinancialStatementsTextBlock": "consolidated",
    "jpcrp_cor:NotesUncertaintiesOfEntitysAbilityToContinueAsGoingConcernFinancialStatementsTextBlock": "non_consolidated",
}
NO_APPLICABLE_MATTER = (
    "該当事項はありません",
    "該当事項なし",
    "該当ありません",
)


def _text(record: Mapping[str, Any], key: str) -> str:
    value = record.get(key)
    return "" if value is None else str(value).strip()


def _decimal(value: str) -> Decimal | None:
    normalized = value.replace(",", "").strip()
    if normalized in MISSING_VALUES:
        return None
    try:
        return Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError("EDINET fact has an invalid decimal value") from exc


def _period_end(current: date, offset: int) -> date:
    year = current.year - offset
    day = min(current.day, calendar.monthrange(year, current.month)[1])
    return date(year, current.month, day)


def _submitted_at(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("EDINET submitDateTime is invalid") from exc
    return parsed.replace(tzinfo=parsed.tzinfo or JST)


def _is_correction(record: Mapping[str, Any]) -> bool:
    return (
        _text(record, "docTypeCode") == "130"
        or bool(_text(record, "parentDocID"))
        or _text(record, "docInfoEditStatus") not in {"", "0"}
    )


def _accounting_standard(rows: list[dict[str, str]]) -> str:
    for row in rows:
        if row["要素ID"] == "jpdei_cor:AccountingStandardsDEI":
            value = row["値"].strip()
            if value not in MISSING_VALUES:
                return value
    return "unknown"


def _fact(
    name: str,
    value: Decimal | None,
    unit: str,
) -> FinancialFact:
    canonical_unit = {
        "JPY": "JPY",
        "JPYPerShares": "JPY_per_share",
        "pure": "ratio",
        "shares": "shares",
        "flag": "flag",
    }[unit]
    return FinancialFact(
        name=name,
        value=value,
        unit=canonical_unit,
        state=DataState.VALID if value is not None else DataState.MISSING,
    )


def _upsert(
    target: dict[str, FinancialFact],
    *,
    name: str,
    value: Decimal | None,
    unit: str,
) -> None:
    candidate = _fact(name, value, unit)
    existing = target.get(name)
    if existing is None or (
        existing.state is DataState.MISSING
        and candidate.state is DataState.VALID
    ):
        target[name] = candidate


def _annual_rows(csv_text: str) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(csv_text), delimiter="\t")
    if tuple(reader.fieldnames or ()) != ANNUAL_HEADER:
        raise ValueError("EDINET annual-report CSV header is unsupported")
    return [dict(row) for row in reader]


def _normalize_report(
    snapshot: ProviderSnapshot,
    record: Mapping[str, Any],
) -> list[FinancialStatement]:
    company_id = _text(record, "secCode")
    if len(company_id) == 5 and company_id.endswith("0"):
        company_id = company_id[:4]
    if not company_id:
        raise ValueError("EDINET annual report has no security code")
    rows = _annual_rows(_text(record, "annual_csv_text"))
    period_text = _text(record, "periodEnd")
    if not period_text:
        period_text = next(
            (
                row["値"].strip()
                for row in rows
                if row["要素ID"].strip()
                == "jpdei_cor:CurrentFiscalYearEndDateDEI"
                and row["値"].strip() not in MISSING_VALUES
            ),
            "",
        )
    try:
        current_period_end = date.fromisoformat(period_text)
    except ValueError as exc:
        raise ValueError("EDINET annual report has an invalid periodEnd") from exc
    disclosed_at = _submitted_at(_text(record, "submitDateTime"))
    document_id = _text(record, "docID")
    if not document_id:
        raise ValueError("EDINET annual report has no document ID")
    standard = _accounting_standard(rows)
    has_consolidated = any(
        row["連結・個別"].strip() == "連結"
        for row in rows
    )
    grouped: dict[tuple[str, date], dict[str, FinancialFact]] = defaultdict(dict)

    for row in rows:
        concept = row["要素ID"].strip()
        context = row["コンテキストID"].strip()
        summary = SUMMARY_CONTEXT.fullmatch(context)
        mapping = SUMMARY_FACTS.get(concept)
        if summary and mapping:
            offset = 0 if summary.group(1) == "CurrentYear" else int(summary.group(2))
            scope = (
                "non_consolidated"
                if summary.group(4)
                else "consolidated"
                if has_consolidated
                else "non_consolidated"
            )
            if (
                concept
                == "jpcrp_cor:NetIncomeLossSummaryOfBusinessResults"
                and scope != "non_consolidated"
            ):
                continue
            name, expected_unit = mapping
            if row["ユニットID"].strip() != expected_unit:
                continue
            _upsert(
                grouped[(scope, _period_end(current_period_end, offset))],
                name=name,
                value=_decimal(row["値"]),
                unit=expected_unit,
            )
            continue

        detail = DETAIL_CONTEXT.fullmatch(context)
        mapping = DETAIL_FACTS.get(concept)
        if detail and mapping:
            classification = row["連結・個別"].strip()
            scope = (
                "consolidated"
                if classification == "連結"
                else "non_consolidated"
                if classification == "個別"
                else None
            )
            if scope is None:
                continue
            offset = 0 if detail.group(1) == "CurrentYear" else 1
            name, expected_unit = mapping
            if row["ユニットID"].strip() != expected_unit:
                continue
            _upsert(
                grouped[(scope, _period_end(current_period_end, offset))],
                name=name,
                value=_decimal(row["値"]),
                unit=expected_unit,
            )

    current_scope = "consolidated" if has_consolidated else "non_consolidated"
    for row in rows:
        concept = row["要素ID"].strip()
        context = row["コンテキストID"].strip()
        if (
            concept == ISSUED_SHARES_CONCEPT
            and context == "FilingDateInstant"
            and row["ユニットID"].strip() == "shares"
        ):
            _upsert(
                grouped[(current_scope, current_period_end)],
                name="shares_outstanding_including_treasury",
                value=_decimal(row["値"]),
                unit="shares",
            )
        elif (
            concept == TREASURY_SHARES_CONCEPT
            and context == "CurrentYearInstant"
            and row["ユニットID"].strip() == "shares"
        ):
            _upsert(
                grouped[(current_scope, current_period_end)],
                name="treasury_shares",
                value=_decimal(row["値"]),
                unit="shares",
            )

    for row in rows:
        concept = row["要素ID"].strip()
        scope = GOING_CONCERN_CONCEPTS.get(concept)
        if scope is None or not row["コンテキストID"].startswith("CurrentYear"):
            continue
        note = row["値"].strip()
        value = (
            None
            if note in MISSING_VALUES
            else Decimal("0")
            if any(marker in note for marker in NO_APPLICABLE_MATTER)
            else Decimal("1")
        )
        _upsert(
            grouped[(scope, current_period_end)],
            name="going_concern_uncertainty",
            value=value,
            unit="flag",
        )

    # Shareholder distributions are parent-company facts but are evaluated
    # against consolidated cash generation. Preserve the exact fact meaning
    # while projecting it into the group evaluation statement.
    if has_consolidated:
        for (scope, period), facts in tuple(grouped.items()):
            if scope != "non_consolidated":
                continue
            consolidated = grouped[("consolidated", period)]
            for name in PARENT_DISTRIBUTION_FACTS:
                if name in facts and name not in consolidated:
                    consolidated[name] = facts[name]

    source = SourceReference(
        provider_id=snapshot.provider_id,
        source_record_id=document_id,
        retrieved_at=snapshot.retrieved_at,
    )
    return [
        FinancialStatement(
            company_id=company_id,
            period_end=period,
            filing_date=disclosed_at.date(),
            disclosed_at=disclosed_at,
            disclosure_number=document_id,
            document_type=_text(record, "docTypeCode") or None,
            period_type="FY",
            consolidation_scope=scope,
            is_correction=_is_correction(record),
            accounting_standard=standard,
            currency="JPY",
            facts=tuple(sorted(facts.values(), key=lambda item: item.name)),
            source=source,
        )
        for (scope, period), facts in sorted(
            grouped.items(),
            key=lambda item: (item[0][0], item[0][1]),
        )
        if facts
    ]


class EDINETNormalizer:
    schema_version = CANONICAL_SCHEMA_VERSION

    def normalize(self, snapshot: ProviderSnapshot) -> CanonicalDataset:
        warnings = [
            DataQualityWarning(
                code=notice.code,
                message=notice.message,
                dataset=notice.dataset_id or "edinet",
                state=DataState.MISSING,
                provider_id=snapshot.provider_id,
            )
            for notice in snapshot.notices
        ]
        statements: list[FinancialStatement] = []
        for record in snapshot.records_for("edinet_annual_reports"):
            company_id = _text(record, "secCode")
            if len(company_id) == 5 and company_id.endswith("0"):
                company_id = company_id[:4]
            try:
                statements.extend(_normalize_report(snapshot, record))
            except ValueError as exc:
                warnings.append(
                    DataQualityWarning(
                        code="EDINET_ANNUAL_REPORT_ROW_INVALID",
                        message=(
                            f"{_text(record, 'docID') or 'unknown document'}: {exc}"
                        ),
                        dataset="financial_statements",
                        state=DataState.INVALID,
                        provider_id=snapshot.provider_id,
                        company_id=company_id or None,
                    )
                )
        return CanonicalDataset(
            schema_version=self.schema_version,
            financial_statements=tuple(
                sorted(
                    statements,
                    key=lambda item: (
                        item.company_id,
                        item.period_end,
                        item.consolidation_scope,
                        item.disclosed_at or item.filing_date,
                    ),
                )
            ),
            warnings=tuple(warnings),
        )
