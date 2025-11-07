"""Deterministic provenance envelopes and atomic private artifact writes."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )


def checksum(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def build_envelope(
    *,
    provider: str,
    source_as_of: str,
    records: list[dict[str, Any]],
    schema_version: str,
    rule_version: str,
    config_version: str,
    build_id: str,
    retrieved_at: str | None = None,
) -> dict[str, Any]:
    timestamp = retrieved_at or datetime.now(timezone.utc).isoformat()
    payload_checksum = checksum(records)
    return {
        "schema_version": schema_version,
        "provider": provider,
        "retrieved_at": timestamp,
        "source_as_of": source_as_of,
        "generated_at": timestamp,
        "rule_version": rule_version,
        "config_version": config_version,
        "build_id": build_id,
        "checksum": payload_checksum,
        "data_quality_status": "unvalidated",
        "records": records,
    }


def verify_envelope(envelope: dict[str, Any]) -> bool:
    records = envelope.get("records")
    expected = envelope.get("checksum")
    return isinstance(records, list) and expected == checksum(records)


def atomic_write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    file_descriptor, temporary_name = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", text=True
    )
    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8", newline="\n") as file:
            file.write(serialized)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary_name, path)
    except BaseException:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise
