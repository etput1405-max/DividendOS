"""Deterministic point-in-time DividendOS Evaluation Formula v2."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Mapping

from dividendos.domain import (
    CanonicalDataset,
    Company,
    CompanyEvaluation,
    MetricResult,
    PriceHistory,
    RiskWarning,
    ScoreResult,
    ValuationMethod,
    ValuationRange,
)

from .evaluation_v1 import (
    ONE,
    ZERO,
    _cagr,
    _d,
    _disclosed_at,
    _fact,
    _fact_cagr,
    _full_years,
    _latest_full_year_before,
    _latest_statement_before,
    _metric_values as _metric_values_v1,
    _percentile_score,
    _price_history,
    _round,
    _score_metric,
    _statements_for_company,
    _valuation_snapshot,
    hard_exclusions,
    risk_warnings as risk_warnings_v1,
)

RULE_VERSION = "dividendos-evaluation-v2.0.0"


def _policy_price_history(
    dataset: CanonicalDataset,
    company_id: str,
    as_of: date,
    config: Mapping[str, Any],
) -> PriceHistory | None:
    history = _price_history(dataset, company_id, as_of)
    if history is None:
        return None
    policy = config["market_data_policy"]["jquants"]
    cutoff = as_of - timedelta(days=int(policy["expected_lag_days"]))
    required_prefix = str(policy["required_source_prefix"])
    points = tuple(
        point
        for point in history.points
        if (
            point.source.provider_id != "jquants"
            or (
                point.date <= cutoff
                and point.source.source_record_id.startswith(required_prefix)
            )
        )
    )
    if not points:
        return None
    return PriceHistory(
        company_id=history.company_id,
        currency=history.currency,
        points=points,
        state=history.state,
    )


def _validate_config(config: Mapping[str, Any]) -> None:
    if config.get("rule_version") != RULE_VERSION:
        raise ValueError("Evaluation v2 configuration rule version does not match")
    for dimension in ("company_quality", "buying_opportunity"):
        section = config[dimension]
        maximum = _d(section["maximum"])
        weight_total = sum((_d(rule["weight"]) for rule in section["metrics"]), ZERO)
        if weight_total != maximum:
            raise ValueError(
                f"{dimension} metric weights total {weight_total}, expected {maximum}"
            )
        component_total = sum(
            (_d(component["maximum"]) for component in section["components"]),
            ZERO,
        )
        if component_total != maximum:
            raise ValueError(
                f"{dimension} component maxima total {component_total}, expected {maximum}"
            )
        coverage = _d(
            config["provisional_scoring"]["minimum_coverage"][dimension]
        )
        if coverage <= ZERO or coverage > ONE:
            raise ValueError(
                f"{dimension} provisional coverage must be in (0, 1]"
            )


def _finalize_score(
    dimension: str,
    metrics: tuple[MetricResult, ...],
    maximum: Decimal,
    config: Mapping[str, Any],
    *,
    history_start: date | None,
    history_end: date | None,
    observation_count: int,
) -> ScoreResult:
    missing = tuple(metric.metric_id for metric in metrics if metric.points is None)
    available = tuple(metric for metric in metrics if metric.points is not None)
    if not missing:
        return ScoreResult(
            dimension,
            "calculated",
            _round(sum((metric.points or ZERO) for metric in metrics)),
            maximum,
            metrics,
            None,
            history_start,
            history_end,
            observation_count,
        )
    available_maximum = sum((metric.maximum for metric in available), ZERO)
    coverage_floor = _d(
        config["provisional_scoring"]["minimum_coverage"][dimension]
    )
    coverage = available_maximum / maximum if maximum > ZERO else ZERO
    reason = "Missing required metrics: " + ", ".join(missing)
    if available_maximum <= ZERO or coverage < coverage_floor:
        return ScoreResult(
            dimension,
            "not_calculable",
            None,
            maximum,
            metrics,
            (
                f"{reason}; available weight {available_maximum}/{maximum} "
                f"is below coverage floor {coverage_floor}"
            ),
            history_start,
            history_end,
            observation_count,
        )
    available_points = sum((metric.points or ZERO for metric in available), ZERO)
    normalized = min(
        maximum,
        _round(available_points / available_maximum * maximum),
    )
    return ScoreResult(
        dimension,
        "provisional",
        normalized,
        maximum,
        metrics,
        (
            f"Provisional coverage {available_maximum}/{maximum}; {reason}. "
            "Missing metrics were not assigned zero."
        ),
        history_start,
        history_end,
        observation_count,
    )


def _metric_values(
    full_years: tuple[Any, ...],
    latest_disclosure: Any | None = None,
) -> dict[str, Decimal | None]:
    values = dict(_metric_values_v1(full_years))
    latest = full_years[-1]
    cfo = _fact(latest, "operating_cash_flow")
    cfi = _fact(latest, "investing_cash_flow")
    fcf = cfo + cfi if cfo is not None and cfi is not None else None
    total_dividend = _fact(latest, "total_dividend_paid_annual")
    shares = _fact(latest, "shares_outstanding_including_treasury")
    treasury = _fact(latest, "treasury_shares") or ZERO
    net_shares = shares - treasury if shares is not None else None
    annual_dividend = _fact(latest, "dividend_per_share_annual")
    if (
        total_dividend is None
        and annual_dividend is not None
        and net_shares is not None
        and net_shares > 0
    ):
        total_dividend = annual_dividend * net_shares
    forecast_source = latest_disclosure or latest
    forecast_payout = _fact(
        forecast_source,
        "forecast_payout_ratio_annual",
    )
    forecast_dividend = _fact(
        forecast_source,
        "forecast_dividend_per_share_annual",
    )
    forecast_eps = _fact(forecast_source, "forecast_eps")
    if (
        forecast_payout is None
        and forecast_dividend is not None
        and forecast_eps is not None
        and forecast_eps > 0
    ):
        forecast_payout = forecast_dividend / forecast_eps
    values.update(
        {
            "fcf_payout_ratio": (
                total_dividend / fcf
                if total_dividend is not None
                and total_dividend >= 0
                and fcf is not None
                and fcf > 0
                else None
            ),
            "forecast_payout_ratio": forecast_payout,
            "cfo_cagr": _fact_cagr(full_years, "operating_cash_flow"),
        }
    )
    return values


def company_quality(
    company: Company,
    statements: tuple[Any, ...],
    config: Mapping[str, Any],
) -> ScoreResult:
    rules = config["company_quality"]
    maximum = _d(rules["maximum"])
    if company.market in set(rules.get("unsupported_market_names", ())):
        return ScoreResult(
            "company_quality",
            "unsupported_instrument",
            None,
            maximum,
            (),
            f"Market classification {company.market} is outside the operating-company model",
        )
    if company.sector_code in set(rules["unsupported_sector_33_codes"]):
        return ScoreResult(
            "company_quality",
            "unsupported_model",
            None,
            maximum,
            (),
            f"Sector {company.sector_code} requires a specialized model",
        )
    years = _full_years(statements)
    if len(years) < int(rules["minimum_full_year_observations"]):
        return ScoreResult(
            "company_quality",
            "not_calculable",
            None,
            maximum,
            (),
            "Insufficient full-year financial observations",
            years[0].period_end if years else None,
            years[-1].period_end if years else None,
            len(years),
        )
    span_days = (years[-1].period_end - years[0].period_end).days
    if span_days < int(rules["minimum_span_years"]) * 365:
        return ScoreResult(
            "company_quality",
            "not_calculable",
            None,
            maximum,
            (),
            "Full-year observations do not span the minimum period",
            years[0].period_end,
            years[-1].period_end,
            len(years),
        )
    latest_disclosure = max(statements, key=_disclosed_at)
    values = _metric_values(years, latest_disclosure)
    metrics = tuple(
        _score_metric(values.get(str(rule["id"])), rule)
        for rule in rules["metrics"]
    )
    return _finalize_score(
        "company_quality",
        metrics,
        maximum,
        config,
        history_start=years[0].period_end,
        history_end=years[-1].period_end,
        observation_count=len(years),
    )


def _median(values: list[Decimal]) -> Decimal:
    ordered = sorted(values)
    midpoint = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[midpoint]
    return (ordered[midpoint - 1] + ordered[midpoint]) / Decimal("2")


def _quantile(values: list[Decimal], probability: Decimal) -> Decimal:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = probability * Decimal(len(ordered) - 1)
    lower_index = int(position)
    upper_index = min(lower_index + 1, len(ordered) - 1)
    fraction = position - Decimal(lower_index)
    return (
        ordered[lower_index] * (ONE - fraction)
        + ordered[upper_index] * fraction
    )


def _valuation_inputs(
    close: Decimal,
    latest: Any,
    full_year: Any | None,
) -> dict[str, Decimal | None]:
    forecast_eps = _fact(latest, "forecast_eps")
    eps = (
        forecast_eps
        if forecast_eps is not None and forecast_eps > 0
        else _fact(full_year, "eps")
        if full_year is not None
        else None
    )
    bps = _fact(latest, "bps")
    if bps is None and full_year is not None:
        bps = _fact(full_year, "bps")
    dividend = _fact(latest, "forecast_dividend_per_share_annual")
    if dividend is None and full_year is not None:
        dividend = _fact(full_year, "dividend_per_share_annual")
    shares = _fact(latest, "shares_outstanding_including_treasury")
    treasury = _fact(latest, "treasury_shares") or ZERO
    if shares is None and full_year is not None:
        shares = _fact(full_year, "shares_outstanding_including_treasury")
        treasury = _fact(full_year, "treasury_shares") or ZERO
    net_shares = shares - treasury if shares is not None else None
    cfo = _fact(full_year, "operating_cash_flow") if full_year else None
    cfi = _fact(full_year, "investing_cash_flow") if full_year else None
    fcf = cfo + cfi if cfo is not None and cfi is not None else None
    return {
        "price": close,
        "eps": eps if eps is not None and eps > 0 else None,
        "bps": bps if bps is not None and bps > 0 else None,
        "dividend": (
            dividend if dividend is not None and dividend >= 0 else None
        ),
        "fcf_per_share": (
            fcf / net_shares
            if fcf is not None and net_shares is not None and net_shares > 0
            else None
        ),
    }


def _valuation_range(
    *,
    current: Mapping[str, Decimal | None],
    observations: Mapping[str, list[tuple[date, Decimal]]],
    config: Mapping[str, Any],
) -> ValuationRange:
    methods: list[ValuationMethod] = []
    candidates = (
        ("historical_median_pe", "pe_own_percentile", "eps", "multiply"),
        ("historical_median_pb", "pb_own_percentile", "bps", "multiply"),
        (
            "historical_median_dividend_yield",
            "dividend_yield_own_percentile",
            "dividend",
            "divide",
        ),
        (
            "historical_median_fcf_yield",
            "fcf_yield_own_percentile",
            "fcf_per_share",
            "divide",
        ),
    )
    for method_id, metric_id, input_id, operation in candidates:
        series = observations.get(metric_id, [])
        history = [value for _, value in series[:-1] if value > 0]
        input_value = current.get(input_id)
        if not history or input_value is None or input_value <= 0:
            continue
        evidence = _median(history)
        if evidence <= 0:
            continue
        value = (
            input_value * evidence
            if operation == "multiply"
            else input_value / evidence
        )
        if value > 0:
            methods.append(
                ValuationMethod(
                    method_id=method_id,
                    value=_round(value),
                    evidence_value=evidence,
                    evidence_label=f"own_history_median_{metric_id}",
                )
            )
    fair_config = config["fair_value"]
    minimum = int(fair_config["minimum_method_count"])
    if len(methods) < minimum:
        return ValuationRange(
            status="not_calculable",
            currency="JPY",
            conservative=None,
            standard=None,
            optimistic=None,
            buy_reference=None,
            strong_buy_reference=None,
            margin_of_safety=None,
            methods=tuple(methods),
            reason=f"Only {len(methods)} fair-value methods; {minimum} required",
        )
    method_values = [item.value for item in methods]
    conservative = _round(_quantile(method_values, Decimal("0.25")))
    standard = _round(_quantile(method_values, Decimal("0.5")))
    optimistic = _round(_quantile(method_values, Decimal("0.75")))
    discount = _d(fair_config["strong_buy_discount"])
    strong_buy = _round(conservative * (ONE - discount))
    price = current["price"]
    margin = (
        _round((standard - price) / standard)
        if price is not None and standard > 0
        else None
    )
    return ValuationRange(
        status="calculated",
        currency="JPY",
        conservative=conservative,
        standard=standard,
        optimistic=optimistic,
        buy_reference=conservative,
        strong_buy_reference=strong_buy,
        margin_of_safety=margin,
        methods=tuple(methods),
    )


def _direct_score(
    value: Decimal | None,
    rule: Mapping[str, Any],
) -> MetricResult:
    compatible_rule = dict(rule)
    compatible_rule["mapping"] = rule["method"]
    return _score_metric(value, compatible_rule)


def _rsi_14(closes: list[Decimal]) -> Decimal | None:
    if len(closes) < 15:
        return None
    window = closes[-15:]
    changes = [
        current - previous
        for previous, current in zip(window, window[1:])
    ]
    average_gain = sum((max(change, ZERO) for change in changes), ZERO) / Decimal(
        "14"
    )
    average_loss = sum((max(-change, ZERO) for change in changes), ZERO) / Decimal(
        "14"
    )
    if average_loss == 0:
        return Decimal("100") if average_gain > 0 else Decimal("50")
    relative_strength = average_gain / average_loss
    return Decimal("100") - Decimal("100") / (ONE + relative_strength)


def _timing_values(history: PriceHistory) -> dict[str, Decimal | None]:
    closes = [
        point.close
        for point in history.points
        if point.close is not None and point.close > 0
    ]
    if not closes:
        return {
            "drawdown_52_week": None,
            "ma_200_deviation": None,
            "ma_50_deviation": None,
            "rsi_14": None,
        }
    current = closes[-1]
    recent = closes[-252:]
    high = max(recent) if recent else None
    ma_200 = (
        sum(closes[-200:], ZERO) / Decimal("200")
        if len(closes) >= 200
        else None
    )
    ma_50 = (
        sum(closes[-50:], ZERO) / Decimal("50")
        if len(closes) >= 50
        else None
    )
    return {
        "drawdown_52_week": (
            current / high - ONE if high is not None and high > 0 else None
        ),
        "ma_200_deviation": (
            current / ma_200 - ONE if ma_200 is not None and ma_200 > 0 else None
        ),
        "ma_50_deviation": (
            current / ma_50 - ONE if ma_50 is not None and ma_50 > 0 else None
        ),
        "rsi_14": _rsi_14(closes),
    }


def _unavailable_valuation(reason: str) -> ValuationRange:
    return ValuationRange(
        status="not_calculable",
        currency="JPY",
        conservative=None,
        standard=None,
        optimistic=None,
        buy_reference=None,
        strong_buy_reference=None,
        margin_of_safety=None,
        methods=(),
        reason=reason,
    )


def buying_opportunity(
    history: PriceHistory | None,
    statements: tuple[Any, ...],
    config: Mapping[str, Any],
) -> tuple[ScoreResult, ValuationRange]:
    rules = config["buying_opportunity"]
    maximum = _d(rules["maximum"])
    if history is None or not history.points:
        reason = "Price history is missing"
        return (
            ScoreResult(
                "buying_opportunity",
                "not_calculable",
                None,
                maximum,
                (),
                reason,
            ),
            _unavailable_valuation(reason),
        )
    observations: dict[str, list[tuple[date, Decimal]]] = defaultdict(list)
    disclosure_ids: set[str] = set()
    valid_points = [
        point
        for point in history.points
        if point.close is not None and point.close > 0
    ]
    for point in valid_points:
        latest = _latest_statement_before(statements, point.date)
        if latest is None:
            continue
        full_year = _latest_full_year_before(statements, point.date)
        disclosure_ids.add(latest.disclosure_number or latest.source.source_record_id)
        snapshot = _valuation_snapshot(point.close, latest, full_year)
        for metric_id, value in snapshot.items():
            if value is not None:
                observations[metric_id].append((point.date, value))
    minimum = int(rules["minimum_trading_observations"])
    if len(disclosure_ids) < int(rules["minimum_distinct_disclosures"]):
        reason = "Insufficient distinct point-in-time financial disclosures"
        return (
            ScoreResult(
                "buying_opportunity",
                "not_calculable",
                None,
                maximum,
                (),
                reason,
                history.points[0].date,
                history.points[-1].date,
                len(history.points),
            ),
            _unavailable_valuation(reason),
        )
    current_point = valid_points[-1] if valid_points else None
    current_statement = (
        _latest_statement_before(statements, current_point.date)
        if current_point is not None
        else None
    )
    current_full_year = (
        _latest_full_year_before(statements, current_point.date)
        if current_point is not None
        else None
    )
    current_inputs = (
        _valuation_inputs(
            current_point.close,
            current_statement,
            current_full_year,
        )
        if current_point is not None and current_statement is not None
        else {"price": None}
    )
    valuation = _valuation_range(
        current=current_inputs,
        observations=observations,
        config=config,
    )
    timing = _timing_values(history)
    metric_results: list[MetricResult] = []
    percentile_ids = {
        "pe_own_percentile",
        "pb_own_percentile",
        "dividend_yield_own_percentile",
        "fcf_yield_own_percentile",
    }
    for rule in rules["metrics"]:
        metric_id = str(rule["id"])
        if metric_id in percentile_ids:
            values = observations.get(metric_id, [])
            maximum_metric = _d(rule["weight"])
            if len(values) < minimum:
                metric_results.append(
                    MetricResult(
                        metric_id,
                        "missing",
                        values[-1][1] if values else None,
                        None,
                        maximum_metric,
                        f"Only {len(values)} valid observations; {minimum} required",
                    )
                )
                continue
            current = values[-1][1]
            historical = [value for _, value in values[:-1]]
            if len(historical) < minimum - 1:
                metric_results.append(
                    MetricResult(
                        metric_id,
                        "missing",
                        current,
                        None,
                        maximum_metric,
                        "Historical comparison sample is too short",
                    )
                )
                continue
            fraction = _percentile_score(
                current,
                historical,
                direction=str(rule["direction"]),
            )
            metric_results.append(
                MetricResult(
                    metric_id,
                    "calculated",
                    current,
                    _round(maximum_metric * fraction),
                    maximum_metric,
                )
            )
            continue
        if metric_id == "fair_value_margin_of_safety":
            metric_results.append(_direct_score(valuation.margin_of_safety, rule))
            continue
        metric_results.append(_direct_score(timing.get(metric_id), rule))
    metrics = tuple(metric_results)
    return (
        _finalize_score(
            "buying_opportunity",
            metrics,
            maximum,
            config,
            history_start=history.points[0].date,
            history_end=history.points[-1].date,
            observation_count=len(history.points),
        ),
        valuation,
    )


def risk_warnings(
    statements: tuple[Any, ...],
    history: PriceHistory | None,
    as_of: date,
    buying: ScoreResult,
) -> tuple[RiskWarning, ...]:
    warnings = list(risk_warnings_v1(statements, history, as_of, buying))
    if history is not None:
        timing = _timing_values(history)
        drawdown = timing["drawdown_52_week"]
        if drawdown is not None and drawdown <= Decimal("-0.40"):
            warnings.append(
                RiskWarning(
                    "severe_price_drawdown",
                    "medium",
                    "Price is 40% or more below the 52-week high; cause review required",
                    drawdown,
                    category="market",
                    observed_at=history.points[-1].date,
                    source_reference=(
                        history.points[-1].source.source_record_id
                        if history.points
                        else None
                    ),
                )
            )
    return tuple(warnings)


def evaluate_company(
    dataset: CanonicalDataset,
    company: Company,
    *,
    as_of: date,
    scoring_config: Mapping[str, Any],
    exclusion_evidence: Mapping[str, Any] | None = None,
) -> CompanyEvaluation:
    _validate_config(scoring_config)
    statements = _statements_for_company(dataset, company.company_id, as_of)
    history = _policy_price_history(
        dataset,
        company.company_id,
        as_of,
        scoring_config,
    )
    quality = company_quality(company, statements, scoring_config)
    opportunity, valuation = buying_opportunity(history, statements, scoring_config)
    exclusions = hard_exclusions(statements, exclusion_evidence or {})
    triggered = [item for item in exclusions if item.status == "triggered"]
    unknown = [item for item in exclusions if item.status == "unknown"]
    if triggered:
        eligible = False
        reason = "Hard Exclusion triggered: " + ", ".join(
            item.rule_id for item in triggered
        )
    elif quality.total is None or opportunity.total is None:
        eligible = False
        reason = "Required score dimension is not calculable"
    else:
        eligible = True
        if unknown:
            reason = "Ranking included; risk evidence unresolved: " + ", ".join(
                item.rule_id for item in unknown
            )
        elif "provisional" in {quality.status, opportunity.status}:
            reason = "Ranking included with provisional data coverage"
        else:
            reason = "All v2 ranking conditions are satisfied"
    risks = risk_warnings(statements, history, as_of, opportunity)
    return CompanyEvaluation(
        company_id=company.company_id,
        company_name=company.name,
        rule_version=RULE_VERSION,
        as_of=as_of,
        eligible=eligible,
        eligibility_reason=reason,
        hard_exclusions=exclusions,
        company_quality=quality,
        buying_opportunity=opportunity,
        risks=risks,
        latest_price_date=history.points[-1].date if history and history.points else None,
        latest_financial_disclosed_at=(
            _disclosed_at(statements[-1]) if statements else None
        ),
        valuation=valuation,
    )
