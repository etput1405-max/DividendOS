"""Build the local-only browser read model from canonical real data."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from dividendos.data.provenance import atomic_write_json
from dividendos.domain import CanonicalDataset, FinancialStatement

from .alerts import build_active_alerts


@dataclass(frozen=True)
class PrivateReadModelResult:
    status: str
    company_count: int
    output: str


def _fact(statement: FinancialStatement | None, name: str) -> Decimal | None:
    if statement is None:
        return None
    for fact in statement.facts:
        if fact.name == name and fact.state.value == "valid":
            return fact.value
    return None


def _number(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


def _json_number(value: Any) -> float | int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return int(number) if number.is_integer() else number


def _score_for_ui(score: dict[str, Any]) -> dict[str, Any]:
    result = dict(score)
    result["total"] = _json_number(score.get("total"))
    result["maximum"] = _json_number(score.get("maximum"))
    metrics = []
    for metric in score.get("metrics", []):
        item = dict(metric)
        item["raw_value"] = _json_number(metric.get("raw_value"))
        item["points"] = _json_number(metric.get("points"))
        item["maximum"] = _json_number(metric.get("maximum"))
        metrics.append(item)
    result["metrics"] = metrics
    return result


def _facets_for_ui(facets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for facet in facets:
        item = dict(facet)
        item["points"] = _json_number(facet.get("points"))
        item["maximum"] = _json_number(facet.get("maximum"))
        item["available_maximum"] = _json_number(
            facet.get("available_maximum")
        )
        item["coverage"] = _json_number(facet.get("coverage"))
        result.append(item)
    return result


def _valuation_for_ui(value: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {
            "status": "not_calculable",
            "currency": "JPY",
            "conservative": None,
            "standard": None,
            "optimistic": None,
            "buy_reference": None,
            "strong_buy_reference": None,
            "margin_of_safety": None,
            "methods": [],
            "reason": "Valuation evidence is unavailable",
        }
    result = dict(value)
    for key in (
        "conservative",
        "standard",
        "optimistic",
        "buy_reference",
        "strong_buy_reference",
        "margin_of_safety",
    ):
        result[key] = _json_number(value.get(key))
    methods = []
    for method in value.get("methods", []):
        item = dict(method)
        item["value"] = _json_number(method.get("value"))
        item["evidence_value"] = _json_number(method.get("evidence_value"))
        methods.append(item)
    result["methods"] = methods
    return result


def _latest_statements(
    canonical: CanonicalDataset,
    as_of: date,
) -> dict[str, FinancialStatement]:
    grouped: dict[str, list[FinancialStatement]] = defaultdict(list)
    for statement in canonical.financial_statements:
        disclosed = (
            statement.disclosed_at.date()
            if statement.disclosed_at is not None
            else statement.filing_date
        )
        if disclosed <= as_of:
            grouped[statement.company_id].append(statement)
    return {
        company_id: max(
            statements,
            key=lambda item: (
                item.disclosed_at
                or datetime.combine(
                    item.filing_date,
                    datetime.min.time(),
                    tzinfo=timezone.utc,
                ),
                item.period_end,
                item.consolidation_scope == "consolidated",
            ),
        )
        for company_id, statements in grouped.items()
    }


def _full_year_dividend_summaries(
    canonical: CanonicalDataset,
    as_of: date,
) -> dict[str, dict[str, Any]]:
    grouped: dict[str, dict[date, FinancialStatement]] = defaultdict(dict)
    for statement in canonical.financial_statements:
        disclosed = (
            statement.disclosed_at.date()
            if statement.disclosed_at is not None
            else statement.filing_date
        )
        if disclosed > as_of or (statement.period_type or "").upper() != "FY":
            continue
        existing = grouped[statement.company_id].get(statement.period_end)
        if existing is None or (
            statement.disclosed_at or datetime.min.replace(tzinfo=timezone.utc)
        ) > (
            existing.disclosed_at or datetime.min.replace(tzinfo=timezone.utc)
        ):
            grouped[statement.company_id][statement.period_end] = statement
    summaries: dict[str, dict[str, Any]] = {}
    for company_id, periods in grouped.items():
        history = []
        for period_end, statement in sorted(periods.items()):
            dividend = _fact(statement, "dividend_per_share_annual")
            if dividend is not None:
                history.append(
                    {
                        "period_end": period_end.isoformat(),
                        "dividend_per_share": _number(dividend),
                        "source": statement.source.provider_id,
                    }
                )
        values = [
            Decimal(str(item["dividend_per_share"]))
            for item in history
            if item["dividend_per_share"] is not None
        ]
        consecutive_growth = 0
        for previous, current in reversed(list(zip(values, values[1:]))):
            if current <= previous:
                break
            consecutive_growth += 1
        consecutive_non_decrease = 0
        for previous, current in reversed(list(zip(values, values[1:]))):
            if current < previous:
                break
            consecutive_non_decrease += 1
        summaries[company_id] = {
            "history": history,
            "consecutive_growth_years": consecutive_growth,
            "consecutive_non_decrease_years": consecutive_non_decrease,
            "cut_count": sum(
                1 for previous, current in zip(values, values[1:])
                if current < previous
            ),
            "special_dividend_classification": "unavailable",
        }
    return summaries


def build_private_read_model(
    canonical: CanonicalDataset,
    *,
    ranking_path: Path,
    output_path: Path,
) -> PrivateReadModelResult:
    """Write real-data UI input under data/private only."""
    if "private" not in {part.lower() for part in output_path.resolve().parts}:
        raise ValueError("Private read model output must stay under data/private")
    try:
        ranking = json.loads(ranking_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("Formal ranking artifact is unavailable") from exc
    as_of = date.fromisoformat(ranking["as_of"])
    generated_at = datetime.now(timezone.utc)
    evaluations = {
        item["company_id"]: item for item in ranking.get("evaluations", [])
    }
    ranked = {
        item["company_id"]: item for item in ranking.get("ranking", [])
    }
    latest_statements = _latest_statements(canonical, as_of)
    dividend_summaries = _full_year_dividend_summaries(canonical, as_of)
    price_histories = {
        history.company_id: history
        for history in canonical.price_histories
        if history.points
    }
    companies: list[dict[str, Any]] = []
    for company in canonical.companies:
        evaluation = evaluations.get(company.company_id)
        if evaluation is None:
            continue
        statement = latest_statements.get(company.company_id)
        rank_record = ranked.get(company.company_id, {})
        history = price_histories.get(company.company_id)
        evaluation_price_date = evaluation.get("latest_price_date")
        price = next(
            (
                point
                for point in (history.points if history is not None else ())
                if point.date.isoformat() == evaluation_price_date
            ),
            None,
        )
        forecast_dividend = _fact(
            statement,
            "forecast_dividend_per_share_annual",
        )
        actual_dividend = _fact(statement, "dividend_per_share_annual")
        dividend = (
            forecast_dividend
            if forecast_dividend is not None
            else actual_dividend
        )
        dividend_basis = (
            "company_forecast"
            if forecast_dividend is not None
            else "latest_actual"
            if actual_dividend is not None
            else "unavailable"
        )
        close = price.close if price is not None else None
        dividend_yield = (
            dividend / close
            if dividend is not None and close is not None and close > 0
            else None
        )
        payout_ratio = _fact(statement, "payout_ratio_annual")
        cfo = _fact(statement, "operating_cash_flow")
        cfi = _fact(statement, "investing_cash_flow")
        fcf = cfo + cfi if cfo is not None and cfi is not None else None
        total_dividend = _fact(statement, "total_dividend_paid_annual")
        fcf_payout_ratio = (
            total_dividend / fcf
            if total_dividend is not None and fcf is not None and fcf > 0
            else None
        )
        risk_levels = {
            str(item.get("level", "unknown"))
            for item in evaluation.get("risks", [])
        }
        risk_order = ("critical", "high", "medium", "low")
        risk_level = next(
            (level for level in risk_order if level in risk_levels),
            "none_detected",
        )
        hard_exclusions = [
            {
                "rule": item["rule_id"],
                "status": item["status"],
                "triggered": item["status"] == "triggered",
                "reason": item["reason"],
                "source_reference": item.get("source_reference"),
            }
            for item in evaluation.get("hard_exclusions", [])
        ]
        companies.append(
            {
                "ticker": company.security_code,
                "name": company.name,
                "market_name": company.market,
                "sector": company.sector,
                "currency": "JPY",
                "rank": rank_record.get("rank"),
                "previous_rank": rank_record.get("previous_rank"),
                "rank_change": rank_record.get("rank_change"),
                "priority_index": _json_number(
                    evaluation.get("priority_index")
                ),
                "decision_label_id": evaluation.get("decision_label_id"),
                "decision_label": evaluation.get("decision_label"),
                "investment_state": evaluation.get("investment_state"),
                "data_confidence": _json_number(
                    evaluation.get("data_confidence")
                ),
                "data_confidence_label": evaluation.get(
                    "data_confidence_label"
                ),
                "market": {
                    "price": _number(close),
                    "price_date": price.date.isoformat() if price else None,
                    "annual_dividend_per_share": _number(dividend),
                    "dividend_basis": dividend_basis,
                    "dividend_yield": _number(dividend_yield),
                    "payout_ratio": _number(payout_ratio),
                    "fcf_payout_ratio": _number(fcf_payout_ratio),
                },
                "company_quality": _score_for_ui(
                    evaluation["company_quality"]
                ),
                "buying_opportunity": _score_for_ui(
                    evaluation["buying_opportunity"]
                ),
                "facets": {
                    "company_quality": _facets_for_ui(
                        evaluation.get("facets", {}).get(
                            "company_quality",
                            [],
                        )
                    ),
                    "buying_opportunity": _facets_for_ui(
                        evaluation.get("facets", {}).get(
                            "buying_opportunity",
                            [],
                        )
                    ),
                },
                "valuation": _valuation_for_ui(
                    evaluation.get("valuation")
                ),
                "dividend_history": dividend_summaries.get(
                    company.company_id,
                    {
                        "history": [],
                        "consecutive_growth_years": None,
                        "consecutive_non_decrease_years": None,
                        "cut_count": None,
                        "special_dividend_classification": "unavailable",
                    },
                ),
                "risk_engine": {
                    "level": risk_level,
                    "flags": [
                        item["rule_id"]
                        for item in evaluation.get("risks", [])
                    ],
                    "warnings": evaluation.get("risks", []),
                },
                "hard_exclusions": hard_exclusions,
                "eligible": evaluation["eligible"],
                "eligibility_reason": evaluation["eligibility_reason"],
                "explanation": evaluation["eligibility_reason"],
                "data_freshness": {
                    "company_as_of": company.as_of.isoformat(),
                    "latest_price_date": (
                        price.date.isoformat() if price else None
                    ),
                    "price_lag_days": (
                        (as_of - price.date).days if price else None
                    ),
                    "latest_financial_disclosed_at": evaluation.get(
                        "latest_financial_disclosed_at"
                    ),
                    "read_model_generated_at": generated_at.isoformat(),
                },
                "sources": {
                    "company": {
                        "provider": company.source.provider_id,
                        "record_id": company.source.source_record_id,
                        "retrieved_at": (
                            company.source.retrieved_at.isoformat()
                            if company.source.retrieved_at
                            else None
                        ),
                    },
                    "price": {
                        "provider": (
                            price.source.provider_id if price is not None else None
                        ),
                        "record_id": (
                            price.source.source_record_id if price is not None else None
                        ),
                        "retrieved_at": (
                            price.source.retrieved_at.isoformat()
                            if price is not None and price.source.retrieved_at
                            else None
                        ),
                    },
                    "financial": {
                        "provider": (
                            statement.source.provider_id
                            if statement is not None
                            else None
                        ),
                        "record_id": (
                            statement.source.source_record_id
                            if statement is not None
                            else None
                        ),
                        "retrieved_at": (
                            statement.source.retrieved_at.isoformat()
                            if statement is not None
                            and statement.source.retrieved_at
                            else None
                        ),
                    },
                },
            }
        )
    warning_counts = Counter(warning.code for warning in canonical.warnings)
    alerts = build_active_alerts(
        companies,
        rule_version=ranking["rule_version"],
        as_of=as_of.isoformat(),
    )
    payload = {
        "schema_version": 2,
        "as_of": as_of.isoformat(),
        "generated_at": generated_at.isoformat(),
        "source": "private-real",
        "rule_version": ranking["rule_version"],
        "ranking_status": ranking["status"],
        "evaluated_count": ranking["evaluated_count"],
        "eligible_count": ranking["eligible_count"],
        "ineligible_reason_counts": ranking.get("ineligible_reason_counts", {}),
        "data_quality": {
            "warning_count": len(canonical.warnings),
            "warning_codes": dict(sorted(warning_counts.items())),
        },
        "alerts": alerts,
        "companies": companies,
    }
    atomic_write_json(output_path, payload)
    return PrivateReadModelResult(
        status="updated",
        company_count=len(companies),
        output=str(output_path),
    )
