"""Private, semantic-difference-aware canonical artifact store."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from dividendos.data.provenance import atomic_write_json
from dividendos.data.text_repair import repair_legacy_canonical_text
from dividendos.domain import CanonicalDataset
from dividendos.domain.deserialization import canonical_from_primitive
from dividendos.domain.serialization import (
    semantic_checksum,
    to_primitive,
)


@dataclass(frozen=True)
class CanonicalStoreResult:
    status: str
    checksum: str
    output: str


def load_canonical_store(output_path: Path) -> CanonicalDataset | None:
    """Load the last-known-good private canonical dataset, if compatible."""
    if not output_path.exists():
        return None
    try:
        payload = json.loads(output_path.read_text(encoding="utf-8"))
        canonical = payload.get("canonical")
        if not isinstance(canonical, dict):
            return None
        return repair_legacy_canonical_text(
            canonical_from_primitive(canonical)
        )
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None


def _has_facts(dataset: CanonicalDataset) -> bool:
    return any(
        (
            dataset.companies,
            dataset.price_histories,
            dataset.dividend_histories,
            dataset.financial_statements,
            dataset.corporate_actions,
        )
    )


def update_canonical_store(
    dataset: CanonicalDataset,
    output_path: Path,
) -> CanonicalStoreResult:
    checksum = semantic_checksum(dataset)
    if output_path.exists():
        try:
            existing = json.loads(output_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            existing = {}
        if existing.get("content_checksum") == checksum:
            canonical = existing.get("canonical")
            existing_warnings = (
                canonical.get("warnings")
                if isinstance(canonical, dict)
                else None
            )
            current_warnings = to_primitive(dataset.warnings)
            if existing_warnings == current_warnings:
                return CanonicalStoreResult(
                    status="unchanged",
                    checksum=checksum,
                    output=str(output_path),
                )
            # Warnings are deliberately excluded from the facts checksum. They
            # still need to be refreshed so a resolved operational warning does
            # not remain in the last-known-good artifact forever.
            payload = {
                "schema_version": dataset.schema_version,
                "content_checksum": checksum,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "canonical": to_primitive(dataset),
            }
            atomic_write_json(output_path, payload)
            return CanonicalStoreResult(
                status="metadata_updated",
                checksum=checksum,
                output=str(output_path),
            )
    if not _has_facts(dataset):
        return CanonicalStoreResult(
            status="no_data_preserved",
            checksum=checksum,
            output=str(output_path),
        )
    payload = {
        "schema_version": dataset.schema_version,
        "content_checksum": checksum,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "canonical": to_primitive(dataset),
    }
    atomic_write_json(output_path, payload)
    return CanonicalStoreResult(
        status="updated",
        checksum=checksum,
        output=str(output_path),
    )
