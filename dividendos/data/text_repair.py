"""Narrow migration for legacy UTF-8 bytes misread once as Latin-1."""

from __future__ import annotations

from dataclasses import replace

from dividendos.domain import CanonicalDataset

_SUSPICIOUS = frozenset("ÃÂãæåïð")


def repair_legacy_utf8_text(value: str | None) -> str | None:
    if value is None:
        return None

    def score(text: str) -> int:
        return sum(
            character in _SUSPICIOUS
            or "\u0080" <= character <= "\u009f"
            or character == "\ufffd"
            for character in text
        )

    original_score = score(value)
    if original_score == 0:
        return value
    try:
        candidate = value.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value
    return candidate if score(candidate) < original_score else value


def repair_legacy_canonical_text(
    dataset: CanonicalDataset,
) -> CanonicalDataset:
    companies = tuple(
        replace(
            company,
            name=repair_legacy_utf8_text(company.name) or company.name,
            market=repair_legacy_utf8_text(company.market),
            sector=repair_legacy_utf8_text(company.sector),
        )
        for company in dataset.companies
    )
    if companies == dataset.companies:
        return dataset
    return replace(dataset, companies=companies)

