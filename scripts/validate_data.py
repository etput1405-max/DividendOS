#!/usr/bin/env python3
"""Validate public status and private-real browser read models."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "application-status.json"
SCORING_CONFIG_PATH = ROOT / "config" / "scoring.json"
RISK_CONFIG_PATH = ROOT / "config" / "risk_rules.json"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_validation_config() -> tuple[dict, set[str]]:
    scoring = load_json(SCORING_CONFIG_PATH)
    risk = load_json(RISK_CONFIG_PATH)
    return scoring, set(risk["allowed_levels"]) | {"none_detected", "unknown"}


def numeric_value(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _validate_score(
    ticker: str,
    label: str,
    score: object,
    maximum: float,
) -> list[str]:
    if not isinstance(score, dict):
        return [f"{ticker}: {label} must be an object"]
    errors: list[str] = []
    if numeric_value(score.get("maximum")) != maximum:
        errors.append(f"{ticker}: {label} maximum must be {maximum:g}")
    total = score.get("total")
    total_value = numeric_value(total)
    status = score.get("status")
    if total is not None and (
        total_value is None or not 0 <= total_value <= maximum
    ):
        errors.append(f"{ticker}: {label} must be between 0 and {maximum:g}")
    if status == "calculated" and total_value is None:
        errors.append(f"{ticker}: calculated {label} requires a numeric total")
    if total_value is None and status == "calculated":
        errors.append(f"{ticker}: {label} cannot hide a missing total")
    metrics = score.get("metrics")
    if not isinstance(metrics, list):
        errors.append(f"{ticker}: {label} metrics must be a list")
    elif total_value is not None:
        points = [numeric_value(item.get("points")) for item in metrics]
        if None in points or abs(sum(points) - total_value) > 1e-9:
            errors.append(f"{ticker}: {label} total does not match metric points")
    return errors


def validate_company(
    company: dict,
    scoring_config: dict | None = None,
    risk_levels: set[str] | None = None,
) -> list[str]:
    if scoring_config is None or risk_levels is None:
        scoring_config, risk_levels = load_validation_config()
    errors: list[str] = []
    ticker = company.get("ticker", "<missing>")
    if not company.get("ticker") or not company.get("name"):
        errors.append(f"{ticker}: ticker and name are required")
    errors.extend(
        _validate_score(
            ticker,
            "Company Quality",
            company.get("company_quality"),
            scoring_config["company_quality"]["maximum"],
        )
    )
    errors.extend(
        _validate_score(
            ticker,
            "Buying Opportunity",
            company.get("buying_opportunity"),
            scoring_config["buying_opportunity"]["maximum"],
        )
    )
    risk_engine = company.get("risk_engine")
    if not isinstance(risk_engine, dict) or risk_engine.get("level") not in risk_levels:
        errors.append(f"{ticker}: invalid independent Risk Engine level")
    exclusions = company.get("hard_exclusions")
    if not isinstance(exclusions, list):
        errors.append(f"{ticker}: hard_exclusions must be a list")
    elif any(
        item.get("status") not in {"triggered", "not_triggered", "unknown"}
        for item in exclusions
        if isinstance(item, dict)
    ):
        errors.append(f"{ticker}: invalid Hard Exclusion status")
    market = company.get("market")
    dividend = market.get("annual_dividend_per_share") if isinstance(market, dict) else None
    dividend_value = numeric_value(dividend)
    if dividend is not None and (dividend_value is None or dividend_value < 0):
        errors.append(f"{ticker}: annual dividend cannot be negative")
    return errors


def validate_dataset(path: Path = DATA_PATH) -> list[str]:
    try:
        dataset = load_json(path)
        scoring_config, risk_levels = load_validation_config()
    except (OSError, KeyError, json.JSONDecodeError) as exc:
        return [f"Cannot read data or validation config: {exc}"]
    errors: list[str] = []
    source = dataset.get("source")
    companies = dataset.get("companies")
    if not isinstance(companies, list):
        return ["Dataset companies must be a list"]
    if source == "public-methodology-only":
        if companies:
            errors.append("Public methodology artifact must contain no companies")
        if dataset.get("evaluated_count") != 0:
            errors.append("Public methodology artifact cannot claim evaluations")
        return errors
    if source != "private-real":
        errors.append("Dataset source must be private-real or public-methodology-only")
    if not dataset.get("as_of"):
        errors.append("Private real dataset requires as_of")
    if not companies:
        errors.append("Private real dataset requires companies")
        return errors
    seen: set[str] = set()
    for company in companies:
        if not isinstance(company, dict):
            errors.append("Every company must be an object")
            continue
        ticker = company.get("ticker")
        if ticker in seen:
            errors.append(f"Duplicate ticker: {ticker}")
        elif ticker:
            seen.add(ticker)
        errors.extend(validate_company(company, scoring_config, risk_levels))
    return errors


def main() -> int:
    errors = validate_dataset()
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors))
        return 1
    print(f"OK: {DATA_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
