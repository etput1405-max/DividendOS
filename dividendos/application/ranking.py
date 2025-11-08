"""Private, deterministic versioned DividendOS ranking generation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Mapping
from collections import defaultdict

from dividendos.data.provenance import atomic_write_json
from dividendos.domain import CanonicalDataset, CompanyEvaluation
from dividendos.domain.serialization import to_primitive

from .decision_presentation import (
    data_confidence,
    data_confidence_label,
    decision_label,
    investment_state,
    priority_index,
    score_facets,
)
from .evaluation_v1 import (
    RULE_VERSION as V1_RULE_VERSION,
    evaluate_company as evaluate_company_v1,
)
from .evaluation_v2 import (
    RULE_VERSION as V2_RULE_VERSION,
    evaluate_company as evaluate_company_v2,
)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCORING_CONFIG = ROOT / "config" / "scoring.json"
V1_SCORING_CONFIG = ROOT / "config" / "scoring_v1.json"
DEFAULT_EXCLUSION_EVIDENCE = (
    ROOT / "data" / "private" / "evidence" / "hard_exclusions.json"
)


@dataclass(frozen=True)
class RankingResult:
    status: str
    reason: str
    output: str | None = None
    evaluated_count: int = 0
    eligible_count: int = 0


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot load ranking configuration: {path}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Ranking configuration root must be an object: {path}")
    return value


def _load_evidence(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    value = _load_json(path)
    companies = value.get("companies", {})
    return companies if isinstance(companies, dict) else {}


def _ranking_key(item: CompanyEvaluation) -> tuple[Any, ...]:
    total = item.arithmetic_total or Decimal("-1")
    quality = item.company_quality.total or Decimal("-1")
    opportunity = item.buying_opportunity.total or Decimal("-1")
    price_ordinal = item.latest_price_date.toordinal() if item.latest_price_date else -1
    financial_timestamp = (
        item.latest_financial_disclosed_at.timestamp()
        if item.latest_financial_disclosed_at
        else -1
    )
    return (
        -total,
        -quality,
        -opportunity,
        -price_ordinal,
        -financial_timestamp,
        item.company_id,
    )


def _evaluation_contract(rule_version: str) -> tuple[Any, Path]:
    contracts = {
        V1_RULE_VERSION: (evaluate_company_v1, V1_SCORING_CONFIG),
        V2_RULE_VERSION: (evaluate_company_v2, DEFAULT_SCORING_CONFIG),
    }
    try:
        return contracts[rule_version]
    except KeyError as exc:
        raise ValueError(f"Unsupported rule version: {rule_version}") from exc


def _previous_ranks(path: Path) -> dict[str, int]:
    if not path.exists():
        return {}
    try:
        payload = _load_json(path)
    except ValueError:
        return {}
    result: dict[str, int] = {}
    for item in payload.get("ranking", []):
        if not isinstance(item, dict):
            continue
        company_id = item.get("company_id")
        rank = item.get("rank")
        if isinstance(company_id, str) and isinstance(rank, int):
            result[company_id] = rank
    return result


def _company_datasets(
    dataset: CanonicalDataset,
) -> dict[str, CanonicalDataset]:
    prices: dict[str, list[Any]] = defaultdict(list)
    dividends: dict[str, list[Any]] = defaultdict(list)
    statements: dict[str, list[Any]] = defaultdict(list)
    actions: dict[str, list[Any]] = defaultdict(list)
    for item in dataset.price_histories:
        prices[item.company_id].append(item)
    for item in dataset.dividend_histories:
        dividends[item.company_id].append(item)
    for item in dataset.financial_statements:
        statements[item.company_id].append(item)
    for item in dataset.corporate_actions:
        actions[item.company_id].append(item)
    return {
        company.company_id: CanonicalDataset(
            schema_version=dataset.schema_version,
            companies=(company,),
            price_histories=tuple(prices[company.company_id]),
            dividend_histories=tuple(dividends[company.company_id]),
            financial_statements=tuple(statements[company.company_id]),
            corporate_actions=tuple(actions[company.company_id]),
            warnings=dataset.warnings,
        )
        for company in dataset.companies
    }


def _presentation(
    evaluation: CompanyEvaluation,
    scoring_config: Mapping[str, Any],
) -> dict[str, Any]:
    value = to_primitive(evaluation)
    arithmetic = evaluation.arithmetic_total
    if scoring_config.get("rule_version") != V2_RULE_VERSION:
        value["arithmetic_total"] = (
            str(arithmetic) if arithmetic is not None else None
        )
        value["priority_index"] = None
        value["decision_label_id"] = (
            "legacy_eligible" if evaluation.eligible else "legacy_ineligible"
        )
        value["decision_label"] = (
            "適格" if evaluation.eligible else "対象外"
        )
        value["investment_state"] = (
            "reviewable" if evaluation.eligible else "not_calculable"
        )
        value["data_confidence"] = None
        value["facets"] = {
            "company_quality": [],
            "buying_opportunity": [],
        }
        return value
    index = priority_index(evaluation, scoring_config)
    label_id, label = decision_label(evaluation, scoring_config)
    value["arithmetic_total"] = str(arithmetic) if arithmetic is not None else None
    value["priority_index"] = str(index) if index is not None else None
    value["decision_label_id"] = label_id
    value["decision_label"] = label
    value["investment_state"] = investment_state(evaluation, scoring_config)
    value["data_confidence"] = str(data_confidence(evaluation))
    value["data_confidence_label"] = data_confidence_label(
        evaluation,
        scoring_config,
    )
    value["facets"] = {
        "company_quality": to_primitive(
            score_facets(
                evaluation.company_quality,
                scoring_config["company_quality"],
            )
        ),
        "buying_opportunity": to_primitive(
            score_facets(
                evaluation.buying_opportunity,
                scoring_config["buying_opportunity"],
            )
        ),
    }
    return value


def regenerate_ranking(
    dataset: CanonicalDataset,
    *,
    rule_version: str,
    output_path: Path,
    as_of: date | None = None,
    scoring_config_path: Path | None = None,
    exclusion_evidence_path: Path = DEFAULT_EXCLUSION_EVIDENCE,
) -> RankingResult:
    if rule_version == "unapproved":
        return RankingResult(
            status="skipped",
            reason="Production score rules are unapproved",
        )
    try:
        evaluator, default_config = _evaluation_contract(rule_version)
    except ValueError:
        return RankingResult(
            status="skipped",
            reason=f"Unsupported rule version: {rule_version}",
        )
    if not dataset.companies:
        return RankingResult(
            status="skipped",
            reason="No canonical companies are available",
        )
    config_path = scoring_config_path or default_config
    scoring_config = _load_json(config_path)
    if scoring_config.get("rule_version") != rule_version:
        return RankingResult(
            status="skipped",
            reason="Scoring configuration rule version does not match",
        )
    evidence = _load_evidence(exclusion_evidence_path)
    target_date = as_of or max(company.as_of for company in dataset.companies)
    company_datasets = _company_datasets(dataset)
    evaluations = tuple(
        evaluator(
            company_datasets[company.company_id],
            company,
            as_of=target_date,
            scoring_config=scoring_config,
            exclusion_evidence=(
                evidence.get(company.company_id, {})
                if isinstance(evidence.get(company.company_id, {}), dict)
                else {}
            ),
        )
        for company in dataset.companies
    )
    eligible = tuple(sorted((item for item in evaluations if item.eligible), key=_ranking_key))
    previous_ranks = _previous_ranks(output_path)
    ranked = []
    for position, evaluation in enumerate(eligible, start=1):
        value = _presentation(evaluation, scoring_config)
        value["rank"] = position
        previous_rank = previous_ranks.get(evaluation.company_id)
        value["previous_rank"] = previous_rank
        value["rank_change"] = (
            previous_rank - position if previous_rank is not None else None
        )
        ranked.append(value)
    reason_counts: dict[str, int] = {}
    for evaluation in evaluations:
        if not evaluation.eligible:
            reason_counts[evaluation.eligibility_reason] = (
                reason_counts.get(evaluation.eligibility_reason, 0) + 1
            )
    payload = {
        "schema_version": 2,
        "rule_version": rule_version,
        "as_of": target_date.isoformat(),
        "status": "completed" if eligible else "completed_no_eligible_companies",
        "evaluated_count": len(evaluations),
        "eligible_count": len(eligible),
        "ranking": ranked,
        "ineligible_reason_counts": reason_counts,
        "evaluations": [
            _presentation(item, scoring_config)
            for item in evaluations
        ],
    }
    atomic_write_json(output_path, payload)
    return RankingResult(
        status="completed" if eligible else "completed_no_eligible_companies",
        reason=(
            f"Ranking generated from {rule_version}"
            if eligible
            else (
                "No company satisfied every approved data and "
                "Hard Exclusion condition"
            )
        ),
        output=str(output_path),
        evaluated_count=len(evaluations),
        eligible_count=len(eligible),
    )
