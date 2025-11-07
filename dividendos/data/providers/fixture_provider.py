"""License-safe deterministic provider for tests and local pipeline development."""

from __future__ import annotations

import json
from copy import deepcopy
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from .base_provider import (
    ProviderBatch,
    ProviderConfigurationError,
    ProviderRequest,
    ProviderSnapshot,
)


class FixtureProvider:
    provider_id = "fixture"

    def __init__(self, fixture_path: Path) -> None:
        self._path = fixture_path
        try:
            self._data = json.loads(fixture_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ProviderConfigurationError(
                f"Cannot load fixture provider data: {fixture_path}"
            ) from exc

    def healthcheck(self) -> dict[str, Any]:
        return {
            "provider": self.provider_id,
            "authenticated": False,
            "fixture": True,
            "source_as_of": self._data.get("source_as_of"),
        }

    def fetch(self, request: ProviderRequest) -> ProviderSnapshot:
        dataset_names = request.datasets or (
            "listed_companies",
            "daily_prices",
            "financials",
        )
        batches = tuple(
            ProviderBatch(
                dataset_id=dataset_name,
                records=tuple(deepcopy(self._data.get(dataset_name, []))),
            )
            for dataset_name in dataset_names
        )
        return ProviderSnapshot(
            provider_id=self.provider_id,
            retrieved_at=datetime.combine(
                request.as_of,
                datetime.min.time(),
                tzinfo=timezone.utc,
            ),
            batches=batches,
        )

    def fetch_listed_companies(self) -> list[dict[str, Any]]:
        return deepcopy(self._data.get("listed_companies", []))

    def fetch_daily_prices(self, **filters: Any) -> list[dict[str, Any]]:
        return self._filtered("daily_prices", filters)

    def fetch_financials(self, **filters: Any) -> list[dict[str, Any]]:
        return self._filtered("financials", filters)

    def _filtered(
        self, collection: str, filters: dict[str, Any]
    ) -> list[dict[str, Any]]:
        records = deepcopy(self._data.get(collection, []))
        for key, value in filters.items():
            records = [record for record in records if record.get(key) == value]
        return records
