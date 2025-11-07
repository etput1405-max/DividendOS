"""Safe operational commands for provider boundary checks."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from .data.acquisition import acquire_document_list
from .data.providers.base_provider import ProviderError
from .data.providers.csv_bundle_provider import CsvBundleProvider
from .data.providers.edinet_provider import EdinetProvider
from .data.providers.fixture_provider import FixtureProvider
from .data.providers.jquants_provider import JQuantsProvider

DEFAULT_FIXTURE = Path("data/fixtures/provider_sample.json")
DEFAULT_FREE_BUNDLE = Path("data/private/free-import")
DEFAULT_FREE_CONFIG = Path("config/free_data_sources.json")
DEFAULT_VERSIONS_CONFIG = Path("config/versions.json")
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
PRIVATE_DATA_ROOT = (REPOSITORY_ROOT / "data" / "private").resolve()


def provider_check(
    provider_name: str,
    fixture_path: Path = DEFAULT_FIXTURE,
    bundle_path: Path = DEFAULT_FREE_BUNDLE,
    config_path: Path = DEFAULT_FREE_CONFIG,
    filing_date: date | None = None,
) -> int:
    try:
        if provider_name == "fixture":
            provider = FixtureProvider(fixture_path)
            result = provider.healthcheck()
        elif provider_name == "jquants":
            provider = JQuantsProvider()
            result = provider.healthcheck()
        elif provider_name == "csv":
            provider = CsvBundleProvider(bundle_path, config_path)
            result = provider.healthcheck()
        elif provider_name == "edinet":
            provider = EdinetProvider()
            result = provider.healthcheck(filing_date)
        else:
            print(f"ERROR: unsupported provider: {provider_name}", file=sys.stderr)
            return 2
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except ProviderError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


def _validated_private_output(path: Path) -> Path:
    candidate = path if path.is_absolute() else REPOSITORY_ROOT / path
    resolved = candidate.resolve()
    if resolved == PRIVATE_DATA_ROOT or PRIVATE_DATA_ROOT not in resolved.parents:
        raise ValueError("EDINET raw output must be under data/private")
    return resolved


def edinet_fetch_list(
    filing_date: date,
    output_path: Path,
    build_id: str,
    versions_path: Path = DEFAULT_VERSIONS_CONFIG,
) -> int:
    try:
        safe_output = _validated_private_output(output_path)
        provider = EdinetProvider()
        result = acquire_document_list(
            provider=provider,
            filing_date=filing_date,
            output_path=safe_output,
            versions_path=versions_path,
            build_id=build_id,
        )
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except (OSError, ProviderError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(prog="dividendos")
    subparsers = parser.add_subparsers(dest="command", required=True)
    check = subparsers.add_parser("provider-check")
    check.add_argument(
        "--provider",
        choices=("fixture", "jquants", "csv", "edinet"),
        required=True,
    )
    check.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    check.add_argument("--bundle", type=Path, default=DEFAULT_FREE_BUNDLE)
    check.add_argument("--config", type=Path, default=DEFAULT_FREE_CONFIG)
    check.add_argument("--date", type=date.fromisoformat)
    fetch_list = subparsers.add_parser("edinet-fetch-list")
    fetch_list.add_argument("--date", type=date.fromisoformat, required=True)
    fetch_list.add_argument("--output", type=Path, required=True)
    fetch_list.add_argument("--build-id", required=True)
    fetch_list.add_argument(
        "--versions",
        type=Path,
        default=DEFAULT_VERSIONS_CONFIG,
    )
    arguments = parser.parse_args()
    if arguments.command == "provider-check":
        return provider_check(
            arguments.provider,
            arguments.fixture,
            arguments.bundle,
            arguments.config,
            arguments.date,
        )
    if arguments.command == "edinet-fetch-list":
        return edinet_fetch_list(
            arguments.date,
            arguments.output,
            arguments.build_id,
            arguments.versions,
        )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
