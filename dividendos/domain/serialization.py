"""Deterministic serialization for canonical schemas."""

from __future__ import annotations

import hashlib
import json
from dataclasses import fields, is_dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from .canonical import CanonicalDataset


def to_primitive(value: Any) -> Any:
    if is_dataclass(value):
        return {
            field.name: to_primitive(getattr(value, field.name))
            for field in fields(value)
        }
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, tuple):
        return [to_primitive(item) for item in value]
    if isinstance(value, list):
        return [to_primitive(item) for item in value]
    if isinstance(value, dict):
        return {
            str(key): to_primitive(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
        }
    return value


def _remove_retrieval_metadata(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _remove_retrieval_metadata(item)
            for key, item in value.items()
            if key != "retrieved_at"
        }
    if isinstance(value, list):
        return [_remove_retrieval_metadata(item) for item in value]
    return value


def canonical_facts(dataset: CanonicalDataset) -> dict[str, Any]:
    value = to_primitive(dataset)
    value.pop("warnings", None)
    return _remove_retrieval_metadata(value)


def semantic_checksum(dataset: CanonicalDataset) -> str:
    serialized = json.dumps(
        canonical_facts(dataset),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
