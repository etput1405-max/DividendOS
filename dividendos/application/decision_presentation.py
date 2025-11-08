"""Pure presentation policy for Evaluation Formula v2 results."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Mapping

from dividendos.domain import CompanyEvaluation, ScoreResult

ZERO = Decimal("0")
ONE_DECIMAL = Decimal("0.1")
RISK_ORDER = ("critical", "high", "medium", "low")


def priority_index(
    evaluation: CompanyEvaluation,
    config: Mapping[str, Any],
) -> Decimal | None:
    total = evaluation.arithmetic_total
    if total is None:
        return None
    divisor = Decimal(str(config["priority_index"]["divisor"]))
    if divisor <= 0:
        raise ValueError("Priority Index divisor must be positive")
    return (total / divisor).quantize(ONE_DECIMAL, rounding=ROUND_HALF_UP)


def risk_level(evaluation: CompanyEvaluation) -> str:
    present = {warning.level for warning in evaluation.risks if warning.active}
    return next((level for level in RISK_ORDER if level in present), "none_detected")


def investment_state(
    evaluation: CompanyEvaluation,
    config: Mapping[str, Any],
) -> str:
    if any(item.status == "triggered" for item in evaluation.hard_exclusions):
        return "hard_excluded"
    hold_levels = set(config["investment_state"]["hold_risk_levels"])
    if any(
        warning.active and warning.level in hold_levels
        for warning in evaluation.risks
    ):
        return "investment_hold"
    if evaluation.arithmetic_total is None:
        return "not_calculable"
    if any(item.status == "unknown" for item in evaluation.hard_exclusions):
        return "evidence_required"
    if "provisional" in {
        evaluation.company_quality.status,
        evaluation.buying_opportunity.status,
    }:
        return "conditional_candidate"
    return "investment_candidate"


def decision_label(
    evaluation: CompanyEvaluation,
    config: Mapping[str, Any],
) -> tuple[str, str]:
    state = investment_state(evaluation, config)
    state_labels = {
        "hard_excluded": "投資対象外",
        "evidence_required": "要確認",
        "not_calculable": "算定不能",
        "investment_hold": "投資保留",
        "conditional_candidate": "条件付き候補",
    }
    if state in state_labels:
        return state, state_labels[state]
    index = priority_index(evaluation, config)
    if index is None:
        return "not_calculable", "算定不能"
    for item in config["priority_index"]["labels"]:
        if index >= Decimal(str(item["minimum"])):
            return str(item["id"]), str(item["label"])
    raise ValueError("Priority Index label configuration has no zero band")


def score_facets(
    score: ScoreResult,
    section: Mapping[str, Any],
) -> tuple[dict[str, Any], ...]:
    metric_rules = {
        str(item["id"]): item
        for item in section["metrics"]
    }
    metrics = {metric.metric_id: metric for metric in score.metrics}
    result: list[dict[str, Any]] = []
    for component in section["components"]:
        component_id = str(component["id"])
        maximum = Decimal(str(component["maximum"]))
        component_metrics = [
            metrics[metric_id]
            for metric_id, rule in metric_rules.items()
            if str(rule.get("component")) == component_id and metric_id in metrics
        ]
        calculated = [
            metric for metric in component_metrics if metric.points is not None
        ]
        available_maximum = sum(
            (metric.maximum for metric in calculated),
            ZERO,
        )
        available_points = sum(
            (metric.points or ZERO for metric in calculated),
            ZERO,
        )
        points = (
            (available_points / available_maximum * maximum).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )
            if available_maximum > ZERO
            else None
        )
        complete = bool(component_metrics) and len(calculated) == len(component_metrics)
        result.append(
            {
                "id": component_id,
                "label": str(component["label"]),
                "points": points,
                "maximum": maximum,
                "available_maximum": available_maximum,
                "coverage": (
                    (available_maximum / maximum).quantize(
                        Decimal("0.001"),
                        rounding=ROUND_HALF_UP,
                    )
                    if maximum > ZERO
                    else ZERO
                ),
                "status": (
                    "calculated"
                    if points is not None and complete
                    else "provisional"
                    if points is not None
                    else "not_calculable"
                ),
            }
        )
    return tuple(result)


def data_confidence(evaluation: CompanyEvaluation) -> Decimal:
    metrics = (
        evaluation.company_quality.metrics
        + evaluation.buying_opportunity.metrics
    )
    maximum = (
        evaluation.company_quality.maximum
        + evaluation.buying_opportunity.maximum
    )
    if maximum <= 0:
        return ZERO
    covered = sum(
        (metric.maximum for metric in metrics if metric.points is not None),
        ZERO,
    )
    return (covered / maximum).quantize(
        Decimal("0.001"),
        rounding=ROUND_HALF_UP,
    )


def data_confidence_label(
    evaluation: CompanyEvaluation,
    config: Mapping[str, Any],
) -> str:
    confidence = data_confidence(evaluation)
    section = config["data_confidence"]
    if confidence >= Decimal(str(section["high_minimum"])):
        return str(section["labels"]["high"])
    if confidence >= Decimal(str(section["medium_minimum"])):
        return str(section["labels"]["medium"])
    return str(section["labels"]["low"])
