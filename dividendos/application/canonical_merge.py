"""Deterministically merge canonical datasets with explicit source precedence."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import fields, is_dataclass, replace
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import TypeVar

from dividendos.domain import (
    CANONICAL_SCHEMA_VERSION,
    CanonicalDataset,
    DataQualityWarning,
    DataState,
    PriceHistory,
    PricePoint,
)

T = TypeVar("T")


def _comparison_value(value: object) -> object:
    """Return a semantic value that excludes retrieval-only metadata."""
    if is_dataclass(value):
        return tuple(
            (field.name, _comparison_value(getattr(value, field.name)))
            for field in fields(value)
            if field.name != "retrieved_at"
        )
    if isinstance(value, (tuple, list)):
        return tuple(_comparison_value(item) for item in value)
    if isinstance(value, dict):
        return tuple(
            (str(key), _comparison_value(item))
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
        )
    if isinstance(value, (date, datetime, Decimal, Enum)):
        return str(value)
    return value


def _provider_id(value: object) -> str | None:
    source = getattr(value, "source", None)
    provider_id = getattr(source, "provider_id", None)
    return provider_id if isinstance(provider_id, str) else None


def _unique_first(
    values: Iterable[T],
    key: Callable[[T], object],
    dataset_name: str,
    warnings: list[DataQualityWarning],
) -> tuple[T, ...]:
    """Keep the first configured value and warn on a conflicting duplicate."""
    selected: dict[object, T] = {}
    for value in values:
        identity = key(value)
        current = selected.get(identity)
        if current is None:
            selected[identity] = value
        elif _comparison_value(current) == _comparison_value(value):
            continue
        elif (
            _provider_id(current) is not None
            and _provider_id(current) == _provider_id(value)
        ):
            # The input order is newest-first. A revised record from the same
            # provider is an expected differential update, not a source conflict.
            continue
        else:
            warnings.append(
                DataQualityWarning(
                    code="CANONICAL_SOURCE_CONFLICT",
                    message=(
                        f"Conflicting canonical records for {dataset_name}; "
                        "the first configured source was retained"
                    ),
                    dataset=dataset_name,
                    state=DataState.INVALID,
                )
            )
    return tuple(selected.values())


def _merge_price_histories(
    datasets: tuple[CanonicalDataset, ...],
    warnings: list[DataQualityWarning],
) -> tuple[PriceHistory, ...]:
    grouped: dict[tuple[str, str], list[PricePoint]] = defaultdict(list)
    templates: dict[tuple[str, str], PriceHistory] = {}
    for dataset in datasets:
        for history in dataset.price_histories:
            key = (history.company_id, history.currency)
            templates.setdefault(key, history)
            grouped[key].extend(history.points)
    result = []
    for key, points in grouped.items():
        unique_points = _unique_first(
            points,
            lambda point: point.date,
            "price_points",
            warnings,
        )
        result.append(
            replace(
                templates[key],
                points=tuple(sorted(unique_points, key=lambda point: point.date)),
            )
        )
    return tuple(
        sorted(result, key=lambda item: (item.company_id, item.currency))
    )


def merge_canonical(datasets: Iterable[CanonicalDataset]) -> CanonicalDataset:
    """Merge in input order; an earlier source wins an exact-key conflict."""
    inputs = tuple(datasets)
    if not inputs:
        return CanonicalDataset(schema_version=CANONICAL_SCHEMA_VERSION)
    versions = {dataset.schema_version for dataset in inputs}
    if len(versions) != 1:
        raise ValueError("Canonical schema versions cannot be merged")
    warnings = [
        warning
        for dataset in inputs
        for warning in dataset.warnings
    ]
    companies = _unique_first(
        (item for dataset in inputs for item in dataset.companies),
        lambda item: item.company_id,
        "companies",
        warnings,
    )
    price_histories = _merge_price_histories(inputs, warnings)
    dividend_histories = _unique_first(
        (item for dataset in inputs for item in dataset.dividend_histories),
        lambda item: item.company_id,
        "dividend_histories",
        warnings,
    )
    financial_statements = _unique_first(
        (item for dataset in inputs for item in dataset.financial_statements),
        lambda item: (
            item.company_id,
            item.period_end,
            item.disclosed_at or item.filing_date,
            item.consolidation_scope,
            item.disclosure_number,
        ),
        "financial_statements",
        warnings,
    )
    corporate_actions = _unique_first(
        (item for dataset in inputs for item in dataset.corporate_actions),
        lambda item: (
            item.company_id,
            item.effective_date,
            item.action_type,
        ),
        "corporate_actions",
        warnings,
    )
    return CanonicalDataset(
        schema_version=inputs[0].schema_version,
        companies=tuple(sorted(companies, key=lambda item: item.company_id)),
        price_histories=price_histories,
        dividend_histories=tuple(
            sorted(dividend_histories, key=lambda item: item.company_id)
        ),
        financial_statements=tuple(
            sorted(
                financial_statements,
                key=lambda item: (
                    item.company_id,
                    item.period_end,
                    item.disclosed_at or item.filing_date,
                    item.consolidation_scope,
                ),
            )
        ),
        corporate_actions=tuple(
            sorted(
                corporate_actions,
                key=lambda item: (
                    item.company_id,
                    item.effective_date,
                    item.action_type,
                ),
            )
        ),
        warnings=tuple(warnings),
    )
