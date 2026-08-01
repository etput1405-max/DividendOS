"""Structured-web acquisition with an explicit, reviewed source allowlist.

This adapter is intentionally not an HTML scraper.  It accepts only HTTPS CSV
or JSON resources whose source-specific use has been reviewed and marked
approved in configuration.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping
from urllib.parse import urlparse

from dividendos.data.http_transport import windows_trust_https_transport

from .base_provider import (
    ProviderBatch,
    ProviderConfigurationError,
    ProviderDataError,
    ProviderNotice,
    ProviderRequest,
    ProviderSnapshot,
)

Transport = Callable[[str, Mapping[str, str], float], bytes]
SUPPORTED_DATASETS = {
    "listed_companies",
    "daily_prices",
    "financials",
    "dividends",
    "corporate_actions",
}


class AllowlistedWebProvider:
    """Fetch reviewed structured web resources into provider-specific batches."""

    provider_id = "allowlisted-web"

    def __init__(
        self,
        config_path: Path,
        *,
        transport: Transport = windows_trust_https_transport,
        timeout: float = 30.0,
    ) -> None:
        self._config_path = Path(config_path)
        self._transport = transport
        self._timeout = timeout
        self._config = self._load_config()

    def _load_config(self) -> dict[str, Any]:
        try:
            value = json.loads(self._config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ProviderConfigurationError(
                f"Cannot load web source allowlist: {self._config_path}"
            ) from exc
        if value.get("schema_version") != 1:
            raise ProviderConfigurationError(
                "Unsupported web source allowlist schema_version"
            )
        if not isinstance(value.get("sources"), list):
            raise ProviderConfigurationError(
                "Web source allowlist must contain a sources array"
            )
        return value

    @staticmethod
    def _validate_source(source: Mapping[str, Any]) -> None:
        required = (
            "source_id",
            "status",
            "url",
            "format",
            "dataset_id",
            "rights_basis",
            "terms_reviewed_on",
            "allowed_hosts",
            "field_map",
        )
        missing = [name for name in required if not source.get(name)]
        if missing:
            raise ProviderConfigurationError(
                "Approved web source is missing: " + ", ".join(missing)
            )
        if source["dataset_id"] not in SUPPORTED_DATASETS:
            raise ProviderConfigurationError("Unsupported canonical dataset_id")
        if source["format"] not in {"csv", "json"}:
            raise ProviderConfigurationError(
                "Only structured CSV or JSON web sources are supported"
            )
        parsed = urlparse(str(source["url"]))
        allowed_hosts = {
            str(host).lower()
            for host in source["allowed_hosts"]
            if str(host).strip()
        }
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.hostname.lower() not in allowed_hosts
        ):
            raise ProviderConfigurationError(
                "Approved source URL must be HTTPS and match allowed_hosts"
            )
        if not isinstance(source["field_map"], dict):
            raise ProviderConfigurationError("field_map must be an object")

    @staticmethod
    def _json_records(
        payload: bytes,
        source: Mapping[str, Any],
    ) -> list[Mapping[str, Any]]:
        try:
            value: Any = json.loads(payload.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProviderDataError("Approved JSON source is malformed") from exc
        array_path = source.get("array_path", [])
        if not isinstance(array_path, list):
            raise ProviderConfigurationError("array_path must be an array")
        for key in array_path:
            if not isinstance(value, dict) or key not in value:
                raise ProviderDataError("Configured JSON array_path was not found")
            value = value[key]
        if not isinstance(value, list) or not all(
            isinstance(item, dict) for item in value
        ):
            raise ProviderDataError("Approved JSON source did not yield records")
        return value

    @staticmethod
    def _csv_records(payload: bytes) -> list[Mapping[str, Any]]:
        try:
            text = payload.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ProviderDataError(
                "Approved CSV source must be UTF-8 or UTF-8 with BOM"
            ) from exc
        return list(csv.DictReader(io.StringIO(text)))

    @staticmethod
    def _map_record(
        record: Mapping[str, Any],
        source: Mapping[str, Any],
        index: int,
    ) -> dict[str, Any]:
        mapped = {
            target: record.get(source_field)
            for target, source_field in source["field_map"].items()
        }
        mapped.update(source.get("constant_fields", {}))
        source_id = str(source["source_id"])
        record_key_fields = source.get("record_key_fields", [])
        key_values = [str(mapped.get(field, "")) for field in record_key_fields]
        stable_key = "|".join(key_values) if any(key_values) else str(index)
        mapped["source_name"] = source_id
        mapped["source_record_id"] = f"{source_id}:{stable_key}"
        return mapped

    def fetch(self, request: ProviderRequest) -> ProviderSnapshot:
        batches: dict[str, list[Mapping[str, Any]]] = {}
        notices: list[ProviderNotice] = []
        active_sources = [
            source
            for source in self._config["sources"]
            if source.get("status") == "approved"
        ]
        if not active_sources:
            notices.append(
                ProviderNotice(
                    code="WEB_SOURCE_ALLOWLIST_EMPTY",
                    message=(
                        "No structured web source has a completed rights review"
                    ),
                    dataset_id="web_sources",
                )
            )
        max_bytes = int(self._config.get("max_response_bytes", 20_000_000))
        for source in active_sources:
            self._validate_source(source)
            dataset_id = str(source["dataset_id"])
            if request.datasets and dataset_id not in request.datasets:
                continue
            try:
                payload = self._transport(
                    str(source["url"]),
                    {
                        "Accept": (
                            "application/json"
                            if source["format"] == "json"
                            else "text/csv"
                        ),
                        "User-Agent": "DividendOS/1.0 (+private-personal-use)",
                    },
                    self._timeout,
                )
                if len(payload) > max_bytes:
                    raise ProviderDataError(
                        "Approved web source exceeded max_response_bytes"
                    )
                expected_sha256 = source.get("expected_sha256")
                if expected_sha256 and hashlib.sha256(payload).hexdigest() != expected_sha256:
                    raise ProviderDataError(
                        "Approved web source checksum did not match"
                    )
                raw_records = (
                    self._json_records(payload, source)
                    if source["format"] == "json"
                    else self._csv_records(payload)
                )
                records = [
                    self._map_record(record, source, index)
                    for index, record in enumerate(raw_records, start=1)
                ]
                batches.setdefault(dataset_id, []).extend(records)
            except (OSError, ProviderDataError) as exc:
                notices.append(
                    ProviderNotice(
                        code="WEB_SOURCE_FETCH_FAILED",
                        message=f"{source['source_id']} was not updated: {exc}",
                        dataset_id=dataset_id,
                    )
                )
        return ProviderSnapshot(
            provider_id=self.provider_id,
            retrieved_at=datetime.now(timezone.utc),
            batches=tuple(
                ProviderBatch(dataset_id, tuple(records))
                for dataset_id, records in sorted(batches.items())
            ),
            notices=tuple(notices),
        )
