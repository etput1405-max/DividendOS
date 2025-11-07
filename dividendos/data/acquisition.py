"""Application services that persist provider records with provenance."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from .provenance import atomic_write_json, build_envelope
from .providers.base_provider import (
    FilingProvider,
    ProviderConfigurationError,
    ProviderDataError,
)


def _load_versions(path: Path) -> dict[str, str]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProviderConfigurationError(
            f"Cannot load version configuration: {path}"
        ) from exc
    required = ("schema_version", "rule_version", "config_version")
    if not all(isinstance(value.get(key), str) and value[key] for key in required):
        raise ProviderConfigurationError(
            "Version configuration is missing required string fields"
        )
    return value


def acquire_document_list(
    *,
    provider: FilingProvider,
    filing_date: date,
    output_path: Path,
    versions_path: Path,
    build_id: str,
    retrieved_at: str | None = None,
) -> dict[str, Any]:
    """Acquire one filing-date list and write a non-overwriting raw envelope."""

    if not build_id.strip():
        raise ProviderConfigurationError("build_id must not be empty")
    if output_path.exists():
        raise ProviderDataError(
            "Raw acquisition output already exists; choose a new build ID/path"
        )
    versions = _load_versions(versions_path)
    records = provider.fetch_document_list(filing_date)
    envelope = build_envelope(
        provider=provider.provider_id,
        source_as_of=filing_date.isoformat(),
        records=records,
        schema_version=versions["schema_version"],
        rule_version=versions["rule_version"],
        config_version=versions["config_version"],
        build_id=build_id,
        retrieved_at=retrieved_at,
    )
    atomic_write_json(output_path, envelope)
    return {
        "provider": provider.provider_id,
        "source_as_of": filing_date.isoformat(),
        "record_count": len(records),
        "checksum": envelope["checksum"],
        "output": str(output_path),
    }
