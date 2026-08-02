"""Zero-cost Provider update command for private DividendOS data."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from dividendos.application.update_pipeline import (
    ProviderBinding,
    run_update_pipeline,
)
from dividendos.application.canonical_store import load_canonical_store
from dividendos.application.private_read_model import build_private_read_model
from dividendos.data.broker_csv_mapper import BrokerCSVMapper
from dividendos.data.normalizers import (
    CSVNormalizer,
    EDINETNormalizer,
    JQuantsNormalizer,
)
from dividendos.data.providers import (
    AllowlistedWebProvider,
    BrokerCSVProvider,
    CSVProvider,
    EDINETProvider,
    JQuantsProvider,
    ProviderError,
    ProviderRequest,
)
from dividendos.domain import DataQualityWarning, DataState
from dividendos.domain.serialization import to_primitive

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_ROOT = (ROOT / "data" / "private").resolve()
DEFAULT_BUNDLE = ROOT / "data" / "private" / "free-import"
DEFAULT_CSV_CONFIG = ROOT / "config" / "free_data_sources.json"
DEFAULT_BROKER_CONFIG = ROOT / "config" / "broker_csv_mappings.json"
DEFAULT_VERSIONS = ROOT / "config" / "versions.json"
DEFAULT_WEB_SOURCES = ROOT / "config" / "web_sources.json"
DEFAULT_UPDATE_CONFIG = ROOT / "config" / "data_update.json"
DEFAULT_CANONICAL_OUTPUT = ROOT / "data" / "private" / "normalized" / "canonical.json"
DEFAULT_RANKING_OUTPUT = ROOT / "data" / "private" / "derived" / "ranking.json"
DEFAULT_REPORT_OUTPUT = ROOT / "data" / "private" / "reports" / "latest-update.json"
DEFAULT_READ_MODEL_OUTPUT = ROOT / "data" / "private" / "read-model" / "app.json"
CSV_DATASETS = (
    "listed_companies",
    "daily_prices",
    "financials",
    "dividends",
    "corporate_actions",
)


def _private_path(value: Path) -> Path:
    candidate = value if value.is_absolute() else ROOT / value
    resolved = candidate.resolve()
    if resolved == PRIVATE_ROOT or PRIVATE_ROOT not in resolved.parents:
        raise ValueError("Real-data outputs must be files under data/private")
    return resolved


def _load_rule_version(path: Path) -> str:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot load versions configuration: {path}") from exc
    rule_version = value.get("rule_version")
    if not isinstance(rule_version, str) or not rule_version:
        raise ValueError("versions configuration has no rule_version")
    return rule_version


def _load_update_config(path: Path) -> dict[str, int]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        readiness = value["history_readiness"]
        jquants = value["providers"]["jquants"]
        edinet = value["providers"]["edinet"]
        config = {
            "history_target_years": int(value["history_target_years"]),
            "backfill_chunk_days": int(value["backfill_chunk_days"]),
            "history_bootstrap_target_companies": int(
                value["history_bootstrap_target_companies"]
            ),
            "targeted_company_batch_size": int(
                value["targeted_company_batch_size"]
            ),
            "minimum_price_observations": int(
                readiness["minimum_price_observations"]
            ),
            "minimum_fiscal_year_periods": int(
                readiness["minimum_fiscal_year_periods"]
            ),
            "jquants_expected_lag_days": int(
                jquants["expected_lag_days"]
            ),
            "jquants_maximum_calls_per_minute": int(
                jquants["maximum_calls_per_minute"]
            ),
            "jquants_request_interval_seconds": int(
                jquants["request_interval_seconds"]
            ),
            "jquants_master_maximum_lookback_calendar_days": int(
                jquants["master_maximum_lookback_calendar_days"]
            ),
            "jquants_target_history_calendar_days": int(
                jquants["target_history_calendar_days"]
            ),
            "edinet_normal_lookback_calendar_days": int(
                edinet["normal_lookback_calendar_days"]
            ),
            "edinet_maximum_annual_reports_per_run": int(
                edinet["maximum_annual_reports_per_run"]
            ),
            "edinet_historical_priority_universe_size": int(
                edinet["historical_priority_universe_size"]
            ),
            "edinet_maximum_archive_bytes": int(
                edinet["maximum_archive_bytes"]
            ),
        }
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot load data update configuration: {path}") from exc
    positive_keys = set(config) - {"jquants_expected_lag_days"}
    if any(config[key] <= 0 for key in positive_keys):
        raise ValueError("Data update configuration values must be positive")
    if config["jquants_expected_lag_days"] < 0:
        raise ValueError("J-Quants expected lag cannot be negative")
    return config


def _fact_value(statement: object, name: str) -> Decimal | None:
    for fact in getattr(statement, "facts", ()):
        if (
            getattr(fact, "name", None) == name
            and getattr(fact, "state", None) is DataState.VALID
        ):
            return getattr(fact, "value", None)
    return None


def _edinet_priority_codes(
    canonical: object | None,
    maximum: int,
) -> tuple[str, ...]:
    if canonical is None:
        return ()
    latest_prices: dict[str, Decimal] = {}
    for history in getattr(canonical, "price_histories", ()):
        prices = [
            point.close
            for point in history.points
            if point.close is not None and point.close > 0
        ]
        if prices:
            latest_prices[history.company_id] = prices[-1]
    latest_statements: dict[str, object] = {}
    for statement in getattr(canonical, "financial_statements", ()):
        if (
            _fact_value(
                statement,
                "forecast_dividend_per_share_annual",
            )
            is None
        ):
            continue
        current = latest_statements.get(statement.company_id)
        current_date = (
            str(
                getattr(current, "disclosed_at", None)
                or getattr(current, "filing_date", date.min)
            )
            if current is not None
            else ""
        )
        candidate_date = str(statement.disclosed_at or statement.filing_date)
        if current is None or candidate_date > current_date:
            latest_statements[statement.company_id] = statement
    candidates: list[tuple[Decimal, str]] = []
    for company_id, statement in latest_statements.items():
        price = latest_prices.get(company_id)
        dividend = _fact_value(
            statement,
            "forecast_dividend_per_share_annual",
        )
        if price is None or dividend is None or dividend <= 0:
            continue
        candidates.append((dividend / price, company_id))
    return tuple(
        company_id
        for _, company_id in sorted(
            candidates,
            key=lambda item: (-item[0], item[1]),
        )[:maximum]
    )


def _jquants_target_codes(
    canonical: object | None,
    priority_codes: tuple[str, ...],
    *,
    minimum_observations: int,
    maximum: int,
) -> tuple[str, ...]:
    observation_counts = (
        {
            history.company_id: len(history.points)
            for history in getattr(canonical, "price_histories", ())
        }
        if canonical is not None
        else {}
    )
    return tuple(
        code
        for code in priority_codes
        if observation_counts.get(code, 0) < minimum_observations
    )[:maximum]


def _automatic_backfill_window(
    as_of: date,
    canonical_output: Path,
    update_config: dict[str, int],
) -> tuple[date | None, date | None]:
    available_as_of = as_of - timedelta(
        days=update_config["jquants_expected_lag_days"]
    )
    target_start = available_as_of - timedelta(
        days=365 * update_config["history_target_years"] + 2
    )
    chunk_days = update_config["backfill_chunk_days"]
    canonical = load_canonical_store(_private_path(canonical_output))
    if canonical is None:
        return (
            max(
                target_start,
                available_as_of - timedelta(days=chunk_days - 1),
            ),
            available_as_of,
        )
    ready_price_companies = sum(
        1
        for history in canonical.price_histories
        if len(history.points)
        >= update_config["minimum_price_observations"]
    )
    annual_periods: dict[str, set[date]] = defaultdict(set)
    for statement in canonical.financial_statements:
        if (statement.period_type or "").upper() == "FY":
            annual_periods[statement.company_id].add(statement.period_end)
    maximum_annual_periods = max(
        (len(periods) for periods in annual_periods.values()),
        default=0,
    )
    history_incomplete = (
        ready_price_companies
        < update_config["history_bootstrap_target_companies"]
        or maximum_annual_periods
        < update_config["minimum_fiscal_year_periods"]
    )
    if not history_incomplete:
        return None, None
    earliest_dates = [
        point.date
        for history in canonical.price_histories
        for point in history.points
    ]
    if not earliest_dates:
        return (
            max(
                target_start,
                available_as_of - timedelta(days=chunk_days - 1),
            ),
            available_as_of,
        )
    earliest = min(earliest_dates)
    if earliest <= target_start:
        if (
            ready_price_companies
            < update_config["history_bootstrap_target_companies"]
        ):
            return (
                target_start,
                min(
                    available_as_of,
                    target_start + timedelta(days=chunk_days - 1),
                ),
            )
        return None, None
    range_end = min(
        earliest - timedelta(days=1),
        available_as_of,
    )
    range_start = max(
        target_start,
        range_end - timedelta(days=chunk_days - 1),
    )
    return range_start, range_end


def run_update(
    *,
    as_of: date,
    bundle: Path,
    csv_config: Path,
    broker_config: Path,
    broker_profile: str | None,
    broker_file: Path | None,
    broker_dataset: str | None,
    versions: Path,
    web_sources: Path,
    update_config: Path,
    canonical_output: Path,
    ranking_output: Path,
    report_output: Path,
    read_model_output: Path,
    skip_edinet: bool,
    skip_jquants: bool,
    since: date | None,
    until: date | None = None,
    auto_bootstrap: bool = True,
) -> int:
    runtime_update_config = _load_update_config(update_config)
    if until is not None and since is None:
        raise ValueError("--until requires --since")
    if since is not None and until is not None and until < since:
        raise ValueError("--until must not be before --since")
    if until is not None and until > as_of:
        raise ValueError("--until must not be after --as-of")
    if since is not None:
        effective_since, effective_until = since, until or as_of
    elif auto_bootstrap:
        effective_since, effective_until = _automatic_backfill_window(
            as_of,
            canonical_output,
            runtime_update_config,
        )
    else:
        effective_since, effective_until = None, None
    initial_warnings: list[DataQualityWarning] = []
    bindings: list[ProviderBinding] = []
    existing_canonical = load_canonical_store(_private_path(canonical_output))
    acquisition_priority_codes = _edinet_priority_codes(
        existing_canonical,
        runtime_update_config[
            "edinet_historical_priority_universe_size"
        ],
    )
    jquants_target_codes = (
        _jquants_target_codes(
            existing_canonical,
            acquisition_priority_codes,
            minimum_observations=runtime_update_config[
                "minimum_price_observations"
            ],
            maximum=runtime_update_config[
                "targeted_company_batch_size"
            ],
        )
        if effective_since is not None
        else ()
    )
    if skip_jquants:
        initial_warnings.append(
            DataQualityWarning(
                code="JQUANTS_UPDATE_SKIPPED",
                message="J-Quants update was explicitly skipped",
                dataset="jquants",
                state=DataState.UNSUPPORTED,
                provider_id="jquants",
            )
        )
    elif not os.environ.get("JQUANTS_API_KEY"):
        initial_warnings.append(
            DataQualityWarning(
                code="JQUANTS_API_KEY_MISSING",
                message=(
                    "JQUANTS_API_KEY is not configured; other providers continue"
                ),
                dataset="jquants",
                state=DataState.PROVIDER_FAILURE,
                provider_id="jquants",
            )
        )
    else:
        try:
            bindings.append(
                ProviderBinding(
                    provider=JQuantsProvider(
                        availability_lag_days=runtime_update_config[
                            "jquants_expected_lag_days"
                        ],
                        request_interval_seconds=runtime_update_config[
                            "jquants_request_interval_seconds"
                        ],
                        maximum_master_lookback_days=runtime_update_config[
                            "jquants_master_maximum_lookback_calendar_days"
                        ],
                        target_security_codes=jquants_target_codes,
                        maximum_target_history_days=runtime_update_config[
                            "jquants_target_history_calendar_days"
                        ],
                    ),
                    normalizer=JQuantsNormalizer(),
                )
            )
        except ProviderError as exc:
            initial_warnings.append(
                DataQualityWarning(
                    code="JQUANTS_CONFIGURATION_FAILED",
                    message=str(exc),
                    dataset="jquants",
                    state=DataState.PROVIDER_FAILURE,
                    provider_id="jquants",
                )
            )
    if skip_edinet:
        initial_warnings.append(
            DataQualityWarning(
                code="EDINET_UPDATE_SKIPPED",
                message="EDINET update was explicitly skipped",
                dataset="edinet",
                state=DataState.UNSUPPORTED,
                provider_id="edinet",
            )
        )
    elif not os.environ.get("EDINET_API_KEY"):
        initial_warnings.append(
            DataQualityWarning(
                code="EDINET_API_KEY_MISSING",
                message="EDINET_API_KEY is not configured; CSV processing continues",
                dataset="edinet",
                state=DataState.PROVIDER_FAILURE,
                provider_id="edinet",
            )
        )
    else:
        try:
            edinet_existing_ids = (
                tuple(
                    statement.source.source_record_id
                    for statement in existing_canonical.financial_statements
                    if statement.source.provider_id == "edinet"
                )
                if existing_canonical is not None
                else ()
            )
            edinet_filing_dates = (
                tuple(
                    as_of - timedelta(days=offset)
                    for offset in range(
                        runtime_update_config[
                            "edinet_normal_lookback_calendar_days"
                        ]
                    )
                )
                if effective_since is None
                else ()
            )
            bindings.append(
                ProviderBinding(
                    provider=EDINETProvider(
                        filing_dates=edinet_filing_dates,
                        maximum_annual_reports=runtime_update_config[
                            "edinet_maximum_annual_reports_per_run"
                        ],
                        maximum_archive_bytes=runtime_update_config[
                            "edinet_maximum_archive_bytes"
                        ],
                        existing_document_ids=edinet_existing_ids,
                        priority_security_codes=acquisition_priority_codes,
                    ),
                    normalizer=EDINETNormalizer(),
                )
            )
        except ProviderError as exc:
            initial_warnings.append(
                DataQualityWarning(
                    code="EDINET_CONFIGURATION_FAILED",
                    message=str(exc),
                    dataset="edinet",
                    state=DataState.PROVIDER_FAILURE,
                    provider_id="edinet",
                )
            )
    bindings.append(
        ProviderBinding(
            provider=AllowlistedWebProvider(web_sources),
            normalizer=CSVNormalizer(),
        )
    )
    bindings.append(
        ProviderBinding(
            provider=CSVProvider(bundle, csv_config),
            normalizer=CSVNormalizer(),
        )
    )
    if bool(broker_file) != bool(broker_dataset):
        raise ValueError("--broker-file and --broker-dataset must be used together")
    if broker_file and not broker_profile:
        raise ValueError("--broker-profile is required with --broker-file")
    if broker_profile and broker_file and broker_dataset:
        bindings.append(
            ProviderBinding(
                provider=BrokerCSVProvider(
                    profile_id=broker_profile,
                    dataset_id=broker_dataset,
                    path=broker_file,
                    mapping_config_path=broker_config,
                ),
                normalizer=CSVNormalizer(),
            )
        )
    elif broker_profile:
        mapper = BrokerCSVMapper(broker_config)
        status = mapper.profile_status(broker_profile)
        if status != "active":
            initial_warnings.append(
                DataQualityWarning(
                    code="BROKER_MAPPING_PENDING",
                    message=(
                        f"Broker profile {broker_profile} is registered but "
                        "requires a verified header sample"
                    ),
                    dataset="broker_csv",
                    state=DataState.UNSUPPORTED,
                    provider_id=broker_profile,
                )
            )
    result = run_update_pipeline(
        bindings=bindings,
        request=ProviderRequest(
            as_of=as_of,
            since=effective_since,
            until=effective_until,
            datasets=CSV_DATASETS,
        ),
        rule_version=_load_rule_version(versions),
        canonical_output=_private_path(canonical_output),
        ranking_output=_private_path(ranking_output),
        report_output=_private_path(report_output),
        initial_warnings=initial_warnings,
    )
    canonical = load_canonical_store(_private_path(canonical_output))
    read_model = (
        build_private_read_model(
            canonical,
            ranking_path=_private_path(ranking_output),
            output_path=_private_path(read_model_output),
        )
        if canonical is not None and _private_path(ranking_output).exists()
        else None
    )
    warning_counts = Counter(warning.code for warning in result.warnings)
    summary = {
        "status": result.status,
        "providers": to_primitive(result.providers),
        "canonical_store": to_primitive(result.canonical_store),
        "evaluation_plan": to_primitive(result.evaluation_plan),
        "ranking": to_primitive(result.ranking),
        "warning_count": len(result.warnings),
        "warning_codes": dict(sorted(warning_counts.items())),
        "history_request": {
            "mode": (
                "explicit"
                if since is not None
                else "automatic_bootstrap"
                if effective_since is not None
                else "differential"
            ),
            "since": (
                effective_since.isoformat()
                if effective_since is not None
                else None
            ),
            "as_of": as_of.isoformat(),
            "until": (
                effective_until.isoformat()
                if effective_until is not None
                else None
            ),
        },
        "report_output": str(_private_path(report_output)),
        "private_read_model": to_primitive(read_model),
    }
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="python update_data.py")
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    parser.add_argument("--bundle", type=Path, default=DEFAULT_BUNDLE)
    parser.add_argument("--csv-config", type=Path, default=DEFAULT_CSV_CONFIG)
    parser.add_argument("--broker-config", type=Path, default=DEFAULT_BROKER_CONFIG)
    parser.add_argument(
        "--broker-profile",
        choices=(
            "canonical-v1",
            "sbi-securities",
            "rakuten-securities",
            "monex-securities",
        ),
    )
    parser.add_argument("--broker-file", type=Path)
    parser.add_argument("--broker-dataset", choices=CSV_DATASETS)
    parser.add_argument("--versions", type=Path, default=DEFAULT_VERSIONS)
    parser.add_argument(
        "--web-sources",
        type=Path,
        default=DEFAULT_WEB_SOURCES,
        help="Reviewed HTTPS CSV/JSON source allowlist",
    )
    parser.add_argument(
        "--update-config",
        type=Path,
        default=DEFAULT_UPDATE_CONFIG,
        help="Bounded, resumable history acquisition settings",
    )
    parser.add_argument(
        "--canonical-output",
        type=Path,
        default=DEFAULT_CANONICAL_OUTPUT,
    )
    parser.add_argument(
        "--ranking-output",
        type=Path,
        default=DEFAULT_RANKING_OUTPUT,
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=DEFAULT_REPORT_OUTPUT,
    )
    parser.add_argument(
        "--read-model-output",
        type=Path,
        default=DEFAULT_READ_MODEL_OUTPUT,
    )
    parser.add_argument("--skip-edinet", action="store_true")
    parser.add_argument("--skip-jquants", action="store_true")
    parser.add_argument(
        "--since",
        type=date.fromisoformat,
        help=(
            "Inclusive differential start date (YYYY-MM-DD). "
            "Use short resumable ranges to respect provider limits."
        ),
    )
    parser.add_argument(
        "--until",
        type=date.fromisoformat,
        help="Inclusive history range end (YYYY-MM-DD); requires --since",
    )
    parser.add_argument(
        "--no-auto-bootstrap",
        action="store_true",
        help="Disable automatic first-run history backfill",
    )
    arguments = parser.parse_args()
    try:
        return run_update(
            as_of=arguments.as_of,
            bundle=arguments.bundle,
            csv_config=arguments.csv_config,
            broker_config=arguments.broker_config,
            broker_profile=arguments.broker_profile,
            broker_file=arguments.broker_file,
            broker_dataset=arguments.broker_dataset,
            versions=arguments.versions,
            web_sources=arguments.web_sources,
            update_config=arguments.update_config,
            canonical_output=arguments.canonical_output,
            ranking_output=arguments.ranking_output,
            report_output=arguments.report_output,
            read_model_output=arguments.read_model_output,
            skip_edinet=arguments.skip_edinet,
            skip_jquants=arguments.skip_jquants,
            since=arguments.since,
            until=arguments.until,
            auto_bootstrap=not arguments.no_auto_bootstrap,
        )
    except (OSError, ProviderError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
