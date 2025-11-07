"""Pure evaluation helpers.

This module does not acquire, normalize, persist, or render data. It only reads
already-evaluated records and applies eligibility and separation invariants.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Iterable


def has_hard_exclusion(company: dict[str, Any]) -> bool | None:
    """Return exclusion state, or None when exclusion data is unavailable."""
    rules = company.get("hard_exclusions")
    if not isinstance(rules, list):
        return None
    return any(isinstance(rule, dict) and rule.get("triggered") is True for rule in rules)


def is_ranking_eligible(company: dict[str, Any]) -> bool | None:
    """Apply Hard Exclusion before ranking; unknown data is not assumed eligible."""
    excluded = has_hard_exclusion(company)
    return None if excluded is None else not excluded


def filter_ranking_eligible(
    companies: Iterable[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return eligible companies in input order without mutating the input."""
    return [company for company in companies if is_ranking_eligible(company) is True]


def score_snapshot(company: dict[str, Any]) -> dict[str, Any]:
    """Return separate score values; never derive one score from the other."""
    quality = company.get("company_quality")
    opportunity = company.get("buying_opportunity")
    return {
        "company_quality": quality.get("total") if isinstance(quality, dict) else None,
        "buying_opportunity": (
            opportunity.get("total") if isinstance(opportunity, dict) else None
        ),
    }


def evaluation_snapshot(company: dict[str, Any]) -> dict[str, Any]:
    """Build a deterministic view while keeping Risk Engine independent."""
    return {
        "eligible_for_ranking": is_ranking_eligible(company),
        "scores": score_snapshot(company),
        "risk_engine": deepcopy(company.get("risk_engine")),
    }
