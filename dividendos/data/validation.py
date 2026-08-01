"""Dependency-free validation for critical canonical invariants."""

from __future__ import annotations

from typing import Any

INSTRUMENT_TYPES = {
    "common_stock", "etf", "etn", "reit",
    "preferred_stock", "foreign_stock", "other",
}
INSTRUMENT_FIELDS = {
    "code", "company_name", "instrument_type", "sector", "industry",
    "scoring_model", "model_version", "supported", "unsupported_reason",
}


def validate_instrument(record: Any) -> list[str]:
    if not isinstance(record, dict):
        return ["instrument must be an object"]
    errors: list[str] = []
    missing = sorted(INSTRUMENT_FIELDS - record.keys())
    errors.extend(f"missing field: {field}" for field in missing)
    if record.get("instrument_type") not in INSTRUMENT_TYPES:
        errors.append("invalid instrument_type")
    if not isinstance(record.get("supported"), bool):
        errors.append("supported must be boolean")
    if record.get("supported") is False and not record.get("unsupported_reason"):
        errors.append("unsupported instruments require unsupported_reason")
    if record.get("supported") is True and not record.get("model_version"):
        errors.append("supported instruments require model_version")
    for field in ("code", "company_name", "scoring_model"):
        if not isinstance(record.get(field), str) or not record.get(field):
            errors.append(f"{field} must be a non-empty string")
    return errors


def validate_instruments(records: Any) -> dict[str, Any]:
    if not isinstance(records, list):
        return {
            "status": "invalid", "record_count": 0, "valid_count": 0,
            "invalid_count": 1,
            "errors": [{"index": None, "errors": ["records must be an array"]}],
        }
    failures = []
    for index, record in enumerate(records):
        errors = validate_instrument(record)
        if errors:
            failures.append({"index": index, "errors": errors})
    return {
        "status": "valid" if not failures else "invalid",
        "record_count": len(records),
        "valid_count": len(records) - len(failures),
        "invalid_count": len(failures),
        "errors": failures,
    }
