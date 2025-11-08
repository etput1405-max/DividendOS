"""Deterministic acquisition adapter for owner-controlled CSV bundles."""

from __future__ import annotations

import csv
import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .base_provider import (
    ProviderBatch,
    ProviderConfigurationError,
    ProviderDataError,
    ProviderNotice,
    ProviderRequest,
    ProviderSnapshot,
)


class CSVProvider:
    """Read a versioned private CSV bundle without financial interpretation."""

    provider_id = "owner-csv"

    def __init__(self, bundle_dir: Path, config_path: Path) -> None:
        self._bundle_dir = bundle_dir
        self._config_path = config_path
        self._datasets = self._load_config(config_path)
        self._cache: dict[str, list[dict[str, str]]] = {}

    @staticmethod
    def _load_config(config_path: Path) -> dict[str, dict[str, Any]]:
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ProviderConfigurationError(
                f"Cannot load free-data configuration: {config_path}"
            ) from exc
        datasets = config.get("datasets")
        if not isinstance(datasets, dict) or not datasets:
            raise ProviderConfigurationError(
                "Free-data configuration must define datasets"
            )
        for dataset_id, definition in datasets.items():
            if not isinstance(definition, dict):
                raise ProviderConfigurationError(
                    f"Invalid dataset definition: {dataset_id}"
                )
            filename = definition.get("filename")
            required = definition.get("required_columns")
            if (
                not isinstance(filename, str)
                or not filename
                or Path(filename).name != filename
            ):
                raise ProviderConfigurationError(
                    f"Dataset filename must be a safe basename: {dataset_id}"
                )
            if (
                not isinstance(required, list)
                or not required
                or not all(isinstance(column, str) and column for column in required)
            ):
                raise ProviderConfigurationError(
                    f"Dataset required_columns are invalid: {dataset_id}"
                )
        return datasets

    def _load_dataset(self, dataset_id: str) -> list[dict[str, str]]:
        if dataset_id in self._cache:
            return self._cache[dataset_id]
        definition = self._datasets.get(dataset_id)
        if definition is None:
            raise ProviderConfigurationError(
                f"Dataset is not configured: {dataset_id}"
            )
        path = self._bundle_dir / definition["filename"]
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                headers = reader.fieldnames
                if headers is None:
                    raise ProviderDataError(
                        f"CSV has no header: {definition['filename']}"
                    )
                missing = [
                    column
                    for column in definition["required_columns"]
                    if column not in headers
                ]
                if missing:
                    raise ProviderDataError(
                        f"CSV is missing required columns for {dataset_id}: "
                        + ", ".join(sorted(missing))
                    )
                records = [
                    {key: value if value is not None else "" for key, value in row.items()}
                    for row in reader
                ]
        except ProviderDataError:
            raise
        except OSError as exc:
            raise ProviderConfigurationError(
                f"Cannot read required CSV: {definition['filename']}"
            ) from exc
        self._cache[dataset_id] = records
        return records

    def _filtered(
        self, dataset_id: str, filters: dict[str, Any]
    ) -> list[dict[str, str]]:
        records = deepcopy(self._load_dataset(dataset_id))
        for key, value in filters.items():
            expected = str(value)
            records = [record for record in records if record.get(key) == expected]
        return records

    def healthcheck(self) -> dict[str, Any]:
        counts = {
            dataset_id: len(self._load_dataset(dataset_id))
            for dataset_id in self._datasets
        }
        empty = sorted(dataset_id for dataset_id, count in counts.items() if count == 0)
        if empty:
            raise ProviderDataError(
                "Required free-import datasets contain no records: "
                + ", ".join(empty)
            )
        return {
            "provider": self.provider_id,
            "authenticated": False,
            "private": True,
            "dataset_counts": counts,
        }

    def fetch(self, request: ProviderRequest) -> ProviderSnapshot:
        requested = request.datasets or tuple(self._datasets)
        batches: list[ProviderBatch] = []
        notices: list[ProviderNotice] = []
        for dataset_id in requested:
            if dataset_id not in self._datasets:
                notices.append(
                    ProviderNotice(
                        code="CSV_DATASET_UNSUPPORTED",
                        message=f"CSV dataset is not configured: {dataset_id}",
                        dataset_id=dataset_id,
                    )
                )
                continue
            try:
                records = self._load_dataset(dataset_id)
            except (ProviderConfigurationError, ProviderDataError) as exc:
                notices.append(
                    ProviderNotice(
                        code="CSV_DATASET_UNAVAILABLE",
                        message=str(exc),
                        dataset_id=dataset_id,
                    )
                )
                continue
            if not records:
                notices.append(
                    ProviderNotice(
                        code="CSV_DATASET_EMPTY",
                        message=f"CSV dataset contains no records: {dataset_id}",
                        dataset_id=dataset_id,
                    )
                )
            batches.append(
                ProviderBatch(
                    dataset_id=dataset_id,
                    records=tuple(deepcopy(records)),
                )
            )
        return ProviderSnapshot(
            provider_id=self.provider_id,
            retrieved_at=datetime.now(timezone.utc),
            batches=tuple(batches),
            notices=tuple(notices),
        )

    def fetch_listed_companies(self) -> list[dict[str, str]]:
        return self._filtered("listed_companies", {})

    def fetch_daily_prices(self, **filters: Any) -> list[dict[str, str]]:
        return self._filtered("daily_prices", filters)

    def fetch_financials(self, **filters: Any) -> list[dict[str, str]]:
        return self._filtered("financials", filters)

    def fetch_dividends(self, **filters: Any) -> list[dict[str, str]]:
        return self._filtered("dividends", filters)

    def fetch_corporate_actions(self, **filters: Any) -> list[dict[str, str]]:
        return self._filtered("corporate_actions", filters)


CsvBundleProvider = CSVProvider
