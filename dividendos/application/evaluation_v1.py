"""Deterministic point-in-time DividendOS evaluation formula v1."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Iterable, Mapping

from dividendos.domain import (
    CanonicalDataset,
    Company,
    CompanyEvaluation,
    ExclusionRuleResult,
    FinancialStatement,
    MetricResult,
    PriceHistory,
    RiskWarning,
    ScoreResult,
)

RULE_VERSION = "dividendos-evaluation-v1.0.0"
ZERO = Decimal("0")
ONE = Decimal("1")
TWO_PLACES = Decimal("0.01")


def _d(value: Any) -> Decimal:
    return Decimal(str(value))


def _round(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def _clamp(value: Decimal, low: Decimal = ZERO, high: Decimal = ONE) -> Decimal:
    return min(high, max(low, value))


def _fact(statement: FinancialStatement, name: str) -> Decimal | None:
    for fact in statement.facts:
        if fact.name == name and fact.value is not None and fact.state.value == "valid":
            return fact.value
    return None


def _disclosed_at(statement: FinancialStatement) -> datetime:
    if statement.disclosed_at is not None:
        return statement.disclosed_at
    return datetime.combine(statement.filing_date, time.min, tzinfo=timezone.utc)


def _statements_for_company(
    dataset: CanonicalDataset,
    company_id: str,
    as_of: date,
) -> tuple[FinancialStatement, ...]:
    candidates = [
        statement
        for statement in dataset.financial_statements
        if statement.company_id == company_id
        and _disclosed_at(statement).date() <= as_of
    ]
    scopes = {statement.consolidation_scope for statement in candidates}
    selected_scope = (
        "consolidated"
        if "consolidated" in scopes
        else "non_consolidated"
        if "non_consolidated" in scopes
        else "unknown"
    )
    candidates = [
        statement
        for statement in candidates
        if statement.consolidation_scope == selected_scope
    ]
    latest_by_period: dict[date, FinancialStatement] = {}
    for statement in sorted(candidates, key=_disclosed_at):
        latest_by_period[statement.period_end] = statement
    return tuple(
        sorted(latest_by_period.values(), key=lambda item: item.period_end)
    )


def _full_years(
    statements: Iterable[FinancialStatement],
) -> tuple[FinancialStatement, ...]:
    return tuple(
        statement
        for statement in statements
        if (statement.period_type or "").upper() == "FY"
    )


def _price_history(
    dataset: CanonicalDataset,
    company_id: str,
    as_of: date,
) -> PriceHistory | None:
    for history in dataset.price_histories:
        if history.company_id == company_id and history.currency == "JPY":
            points = tuple(point for point in history.points if point.date <= as_of)
            if points:
                return PriceHistory(
                    company_id=history.company_id,
                    currency=history.currency,
                    points=points,
                    state=history.state,
                )
    return None


def _cagr(start: Decimal, end: Decimal, years: Decimal) -> Decimal | None:
    if start <= 0 or end <= 0 or years <= 0:
        return None
    return ((end / start).ln() / years).exp() - ONE


def _fact_cagr(
    statements: tuple[FinancialStatement, ...],
    name: str,
) -> Decimal | None:
    observations = [
        (statement.period_end, value)
        for statement in statements
        if (value := _fact(statement, name)) is not None
    ]
    if len(observations) < 2:
        return None
    first_date, first_value = observations[0]
    last_date, last_value = observations[-1]
    years = Decimal(str((last_date - first_date).days)) / Decimal(
        "365.2425"
    )
    return _cagr(first_value, last_value, years)


def _score_metric(value: Decimal | None, rule: Mapping[str, Any]) -> MetricResult:
    maximum = _d(rule["weight"])
    metric_id = str(rule["id"])
    if value is None:
        return MetricResult(
            metric_id=metric_id,
            status="missing",
            raw_value=None,
            points=None,
            maximum=maximum,
            reason="Required canonical input is missing or invalid",
        )
    adjusted = value
    if "winsor_min" in rule:
        adjusted = max(adjusted, _d(rule["winsor_min"]))
    if "winsor_max" in rule:
        adjusted = min(adjusted, _d(rule["winsor_max"]))
    mapping = rule["mapping"]
    if mapping == "linear_high":
        fraction = _clamp(
            (adjusted - _d(rule["zero"]))
            / (_d(rule["full"]) - _d(rule["zero"]))
        )
    elif mapping == "linear_low":
        fraction = _clamp(
            (_d(rule["zero"]) - adjusted)
            / (_d(rule["zero"]) - _d(rule["full"]))
        )
    elif mapping == "band":
        outer_low = _d(rule["outer_low"])
        full_low = _d(rule["full_low"])
        full_high = _d(rule["full_high"])
        outer_high = _d(rule["outer_high"])
        if full_low <= adjusted <= full_high:
            fraction = ONE
        elif adjusted < full_low:
            fraction = _clamp((adjusted - outer_low) / (full_low - outer_low))
        else:
            fraction = _clamp((outer_high - adjusted) / (outer_high - full_high))
    else:
        raise ValueError(f"Unsupported score mapping: {mapping}")
    return MetricResult(
        metric_id=metric_id,
        status="calculated",
        raw_value=value,
        points=_round(maximum * fraction),
        maximum=maximum,
    )


def _metric_values(full_years: tuple[FinancialStatement, ...]) -> dict[str, Decimal | None]:
    latest = full_years[-1]
    earliest = full_years[0]
    years = Decimal(str((latest.period_end - earliest.period_end).days)) / Decimal(
        "365.2425"
    )
    dividends = [_fact(statement, "dividend_per_share_annual") for statement in full_years]
    eps_values = [_fact(statement, "eps") for statement in full_years]
    cfo_values = [_fact(statement, "operating_cash_flow") for statement in full_years]
    revenue = _fact(latest, "revenue")
    operating_income = _fact(latest, "operating_income")
    net_income = _fact(latest, "net_income")
    equity = _fact(latest, "equity")
    assets = _fact(latest, "total_assets")
    cfo = _fact(latest, "operating_cash_flow")
    cfi = _fact(latest, "investing_cash_flow")
    dividend_pairs = list(zip(dividends, dividends[1:]))
    continuity = ZERO
    for value in reversed(dividends):
        if value is None or value <= 0:
            break
        continuity += ONE
    no_cut_ratio = (
        Decimal(
            sum(
                1
                for previous, current in dividend_pairs
                if previous is not None
                and current is not None
                and current >= previous
            )
        )
        / Decimal(len(dividend_pairs))
        if dividend_pairs
        and all(previous is not None and current is not None for previous, current in dividend_pairs)
        else None
    )
    equity_ratio = _fact(latest, "equity_ratio")
    if equity_ratio is None and equity is not None and assets not in (None, ZERO):
        equity_ratio = equity / assets
    payout_ratio = _fact(latest, "payout_ratio_annual")
    latest_dividend = dividends[-1]
    latest_eps = eps_values[-1]
    if (
        payout_ratio is None
        and latest_dividend is not None
        and latest_eps is not None
        and latest_eps > 0
    ):
        payout_ratio = latest_dividend / latest_eps
    fcf = cfo + cfi if cfo is not None and cfi is not None else None
    return {
        "dividend_continuity_years": continuity if all(v is not None for v in dividends) else None,
        "dividend_cagr": (
            _cagr(dividends[0], dividends[-1], years)
            if dividends[0] is not None and dividends[-1] is not None
            else None
        ),
        "dividend_no_cut_ratio": no_cut_ratio,
        "payout_ratio": payout_ratio,
        "roe": (
            net_income / equity
            if net_income is not None and equity is not None and equity > 0
            else _fact(latest, "roe")
        ),
        "operating_margin": (
            operating_income / revenue
            if operating_income is not None and revenue not in (None, ZERO)
            else None
        ),
        "net_margin": (
            net_income / revenue
            if net_income is not None and revenue not in (None, ZERO)
            else None
        ),
        "positive_eps_ratio": (
            Decimal(sum(1 for value in eps_values if value is not None and value > 0))
            / Decimal(len(eps_values))
            if eps_values and all(value is not None for value in eps_values)
            else None
        ),
        "positive_cfo_ratio": (
            Decimal(sum(1 for value in cfo_values if value is not None and value > 0))
            / Decimal(len(cfo_values))
            if cfo_values and all(value is not None for value in cfo_values)
            else None
        ),
        "fcf_margin": (
            fcf / revenue if fcf is not None and revenue not in (None, ZERO) else None
        ),
        "cfo_net_income": (
            cfo / net_income
            if cfo is not None and net_income is not None and net_income > 0
            else None
        ),
        "equity_ratio": equity_ratio,
        "cash_to_assets": (
            _fact(latest, "cash_and_equivalents") / assets
            if _fact(latest, "cash_and_equivalents") is not None
            and assets not in (None, ZERO)
            else None
        ),
        "eps_cagr": _fact_cagr(full_years, "eps"),
        "sales_cagr": _fact_cagr(full_years, "revenue"),
        "operating_income_cagr": _fact_cagr(
            full_years,
            "operating_income",
        ),
    }


def company_quality(
    company: Company,
    statements: tuple[FinancialStatement, ...],
    config: Mapping[str, Any],
) -> ScoreResult:
    rules = config["company_quality"]
    maximum = _d(rules["maximum"])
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
    values = _metric_values(years)
    metrics = tuple(
        _score_metric(values.get(str(rule["id"])), rule)
        for rule in rules["metrics"]
    )
    missing = tuple(metric.metric_id for metric in metrics if metric.points is None)
    if missing:
        return ScoreResult(
            "company_quality",
            "not_calculable",
            None,
            maximum,
            metrics,
            "Missing required metrics: " + ", ".join(missing),
            years[0].period_end,
            years[-1].period_end,
            len(years),
        )
    return ScoreResult(
        "company_quality",
        "calculated",
        _round(sum((metric.points or ZERO) for metric in metrics)),
        maximum,
        metrics,
        None,
        years[0].period_end,
        years[-1].period_end,
        len(years),
    )


def _latest_statement_before(
    statements: tuple[FinancialStatement, ...],
    day: date,
) -> FinancialStatement | None:
    candidates = [s for s in statements if _disclosed_at(s).date() <= day]
    return max(candidates, key=_disclosed_at) if candidates else None


def _latest_full_year_before(
    statements: tuple[FinancialStatement, ...],
    day: date,
) -> FinancialStatement | None:
    candidates = [
        s
        for s in statements
        if (s.period_type or "").upper() == "FY" and _disclosed_at(s).date() <= day
    ]
    return max(candidates, key=_disclosed_at) if candidates else None


def _valuation_snapshot(
    close: Decimal,
    latest: FinancialStatement,
    full_year: FinancialStatement | None,
) -> dict[str, Decimal | None]:
    forecast_eps = _fact(latest, "forecast_eps")
    eps = forecast_eps if forecast_eps is not None and forecast_eps > 0 else (
        _fact(full_year, "eps") if full_year else None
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
    market_cap = close * net_shares if net_shares is not None and net_shares > 0 else None
    return {
        "pe_own_percentile": close / eps if eps is not None and eps > 0 else None,
        "pb_own_percentile": close / bps if bps is not None and bps > 0 else None,
        "dividend_yield_own_percentile": (
            dividend / close if dividend is not None and dividend >= 0 and close > 0 else None
        ),
        "fcf_yield_own_percentile": (
            fcf / market_cap
            if fcf is not None and market_cap is not None and market_cap > 0
            else None
        ),
    }


def _percentile_score(
    current: Decimal,
    historical: list[Decimal],
    *,
    direction: str,
) -> Decimal:
    values = sorted(historical)
    if len(values) >= 200:
        low = values[int((len(values) - 1) * 0.05)]
        high = values[int((len(values) - 1) * 0.95)]
        values = [min(high, max(low, value)) for value in values]
        current = min(high, max(low, current))
    less = sum(1 for value in values if value < current)
    equal = sum(1 for value in values if value == current)
    greater = len(values) - less - equal
    numerator = (
        Decimal(greater) + Decimal(equal) / Decimal("2")
        if direction == "lower"
        else Decimal(less) + Decimal(equal) / Decimal("2")
    )
    return numerator / Decimal(len(values))


def buying_opportunity(
    history: PriceHistory | None,
    statements: tuple[FinancialStatement, ...],
    config: Mapping[str, Any],
) -> ScoreResult:
    rules = config["buying_opportunity"]
    maximum = _d(rules["maximum"])
    if history is None or not history.points:
        return ScoreResult(
            "buying_opportunity",
            "not_calculable",
            None,
            maximum,
            (),
            "Price history is missing",
        )
    observations: dict[str, list[tuple[date, Decimal]]] = defaultdict(list)
    disclosure_ids: set[str] = set()
    for point in history.points:
        if point.close is None or point.close <= 0:
            continue
        latest = _latest_statement_before(statements, point.date)
        if latest is None:
            continue
        full_year = _latest_full_year_before(statements, point.date)
        disclosure_ids.add(
            latest.disclosure_number
            or latest.source.source_record_id
        )
        snapshot = _valuation_snapshot(point.close, latest, full_year)
        for metric_id, value in snapshot.items():
            if value is not None:
                observations[metric_id].append((point.date, value))
    minimum = int(rules["minimum_trading_observations"])
    if len(disclosure_ids) < int(rules["minimum_distinct_disclosures"]):
        return ScoreResult(
            "buying_opportunity",
            "not_calculable",
            None,
            maximum,
            (),
            "Insufficient distinct point-in-time financial disclosures",
            history.points[0].date,
            history.points[-1].date,
            len(history.points),
        )
    metric_results: list[MetricResult] = []
    for rule in rules["metrics"]:
        metric_id = str(rule["id"])
        values = observations.get(metric_id, [])
        maximum_metric = _d(rule["weight"])
        if len(values) < minimum:
            metric_results.append(
                MetricResult(
                    metric_id,
                    "missing",
                    None,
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
    metrics = tuple(metric_results)
    missing = [metric.metric_id for metric in metrics if metric.points is None]
    if missing:
        return ScoreResult(
            "buying_opportunity",
            "not_calculable",
            None,
            maximum,
            metrics,
            "Missing required metrics: " + ", ".join(missing),
            history.points[0].date,
            history.points[-1].date,
            len(history.points),
        )
    return ScoreResult(
        "buying_opportunity",
        "calculated",
        _round(sum((metric.points or ZERO) for metric in metrics)),
        maximum,
        metrics,
        None,
        history.points[0].date,
        history.points[-1].date,
        len(history.points),
    )


def hard_exclusions(
    statements: tuple[FinancialStatement, ...],
    evidence: Mapping[str, Any],
) -> tuple[ExclusionRuleResult, ...]:
    latest = max(statements, key=_disclosed_at) if statements else None
    forecast_dividend = (
        _fact(latest, "forecast_dividend_per_share_annual") if latest else None
    )
    equity = _fact(latest, "equity") if latest else None
    equity_ratio = _fact(latest, "equity_ratio") if latest else None
    going_concern = (
        _fact(latest, "going_concern_uncertainty")
        if latest
        else None
    )
    automated = {
        "planned_zero_dividend": (
            "unknown"
            if forecast_dividend is None
            else "triggered"
            if forecast_dividend == 0
            else "not_triggered"
        ),
        "extreme_financial_deterioration": (
            "unknown"
            if equity is None and equity_ratio is None
            else "triggered"
            if (equity is not None and equity <= 0)
            or (equity_ratio is not None and equity_ratio <= 0)
            else "not_triggered"
        ),
        "going_concern_uncertainty": (
            "unknown"
            if going_concern is None
            else "triggered"
            if going_concern != 0
            else "not_triggered"
        ),
    }
    results: list[ExclusionRuleResult] = []
    for rule_id in (
        "planned_zero_dividend",
        "planned_delisting",
        "going_concern_uncertainty",
        "serious_accounting_fraud",
        "serious_accounting_problem",
        "extreme_financial_deterioration",
    ):
        if rule_id in automated:
            status = automated[rule_id]
            if status != "unknown":
                results.append(
                    ExclusionRuleResult(
                        rule_id,
                        status,
                        (
                            "Evaluated from the dedicated EDINET going-concern note"
                            if rule_id == "going_concern_uncertainty"
                            else "Evaluated from latest canonical financial summary"
                        ),
                    )
                )
                continue
        item = evidence.get(rule_id)
        status = item.get("status") if isinstance(item, dict) else "unknown"
        if status not in ("triggered", "not_triggered", "unknown"):
            status = "unknown"
        results.append(
            ExclusionRuleResult(
                rule_id,
                status,
                (
                    str(item.get("reason", "Verified primary evidence"))
                    if isinstance(item, dict)
                    else "No verified primary evidence decision is recorded"
                ),
                (
                    str(item.get("source_reference"))
                    if isinstance(item, dict) and item.get("source_reference")
                    else None
                ),
            )
        )
    return tuple(results)


def risk_warnings(
    statements: tuple[FinancialStatement, ...],
    history: PriceHistory | None,
    as_of: date,
    buying: ScoreResult,
) -> tuple[RiskWarning, ...]:
    warnings: list[RiskWarning] = []
    years = _full_years(statements)
    latest = statements[-1] if statements else None
    payout = _fact(latest, "payout_ratio_annual") if latest else None
    if payout is not None and payout > 1:
        warnings.append(RiskWarning("payout_ratio_high", "high", "Payout ratio exceeds 100%", payout))
    if len(years) >= 2:
        prior_dividend = _fact(years[-2], "dividend_per_share_annual")
        current_dividend = _fact(years[-1], "dividend_per_share_annual")
        if prior_dividend is not None and prior_dividend > 0 and current_dividend is not None:
            change = current_dividend / prior_dividend - ONE
            if change <= Decimal("-0.2"):
                warnings.append(RiskWarning("dividend_cut", "high", "Annual dividend fell by 20% or more", change))
        prior_income = _fact(years[-2], "net_income")
        current_income = _fact(years[-1], "net_income")
        if prior_income is not None and prior_income > 0 and current_income is not None:
            change = current_income / prior_income - ONE
            if change <= Decimal("-0.3"):
                warnings.append(RiskWarning("net_income_decline", "medium", "Net income fell by 30% or more", change))
    if latest is not None:
        equity_ratio = _fact(latest, "equity_ratio")
        if equity_ratio is not None and equity_ratio < Decimal("0.2"):
            warnings.append(RiskWarning("equity_ratio_low", "high", "Equity ratio is below 20%", equity_ratio))
        financial_age = (as_of - _disclosed_at(latest).date()).days
        if financial_age > 450:
            warnings.append(RiskWarning("stale_financial_days", "medium", "Financial disclosure is stale", financial_age))
        if latest.is_correction is True or (_fact(latest, "retrospective_restatement") or ZERO) != 0:
            warnings.append(RiskWarning("correction_or_restatement", "medium", "Correction or retrospective restatement is recorded", True))
    consecutive_negative = 0
    for statement in reversed(years):
        cfo = _fact(statement, "operating_cash_flow")
        if cfo is not None and cfo < 0:
            consecutive_negative += 1
        else:
            break
    if consecutive_negative >= 2:
        warnings.append(RiskWarning("negative_cfo_consecutive_years", "high", "Operating cash flow is negative for two or more consecutive full years", consecutive_negative))
    if history and history.points:
        price_age = (as_of - history.points[-1].date).days
        if price_age > 7:
            warnings.append(RiskWarning("stale_price_days", "medium", "Latest price is stale", price_age))
        span_years = Decimal(str((history.points[-1].date - history.points[0].date).days)) / Decimal("365.2425")
        if buying.status == "calculated" and span_years < 3:
            warnings.append(RiskWarning("limited_valuation_history", "medium", "Valuation history is shorter than three years", span_years))
    return tuple(warnings)


def evaluate_company(
    dataset: CanonicalDataset,
    company: Company,
    *,
    as_of: date,
    scoring_config: Mapping[str, Any],
    exclusion_evidence: Mapping[str, Any] | None = None,
) -> CompanyEvaluation:
    statements = _statements_for_company(dataset, company.company_id, as_of)
    history = _price_history(dataset, company.company_id, as_of)
    quality = company_quality(company, statements, scoring_config)
    opportunity = buying_opportunity(history, statements, scoring_config)
    exclusions = hard_exclusions(statements, exclusion_evidence or {})
    triggered = [item for item in exclusions if item.status == "triggered"]
    unknown = [item for item in exclusions if item.status == "unknown"]
    if triggered:
        eligible = False
        reason = "Hard Exclusion triggered: " + ", ".join(item.rule_id for item in triggered)
    elif unknown:
        eligible = False
        reason = "Hard Exclusion unresolved: " + ", ".join(item.rule_id for item in unknown)
    elif quality.total is None or opportunity.total is None:
        eligible = False
        reason = "Required score dimension is not calculable"
    else:
        eligible = True
        reason = "All v1 eligibility conditions are satisfied"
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
    )
