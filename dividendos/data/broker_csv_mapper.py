"""Configuration-driven broker CSV header mapping.

Profiles without verified header evidence remain disabled. This module never
guesses that a transaction or holdings field represents daily market history.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from .providers.base_provider import ProviderConfigurationError, ProviderDataError


class BrokerMappingPending(ProviderDataError):
    """A registered broker profile lacks approved current header evidence."""


class BrokerCSVMapper:
    def __init__(self, config_path: Path) -> None:
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ProviderConfigurationError(
                f"Cannot load broker CSV mappings: {config_path}"
            ) from exc
        profiles = config.get("profiles")
        if not isinstance(profiles, dict) or not profiles:
            raise ProviderConfigurationError(
                "Broker CSV mappings must define profiles"
            )
        self._profiles: dict[str, dict[str, Any]] = profiles

    def profile_status(self, profile_id: str) -> str:
        profile = self._profiles.get(profile_id)
        if not isinstance(profile, dict):
            raise ProviderConfigurationError(
                f"Unknown broker CSV profile: {profile_id}"
            )
        status = profile.get("status")
        if not isinstance(status, str) or not status:
            raise ProviderConfigurationError(
                f"Broker CSV profile has no status: {profile_id}"
            )
        return status

    def map_file(
        self,
        *,
        profile_id: str,
        dataset_id: str,
        path: Path,
    ) -> list[dict[str, str]]:
        profile = self._profiles.get(profile_id)
        if not isinstance(profile, dict):
            raise ProviderConfigurationError(
                f"Unknown broker CSV profile: {profile_id}"
            )
        if self.profile_status(profile_id) != "active":
            raise BrokerMappingPending(
                f"Broker CSV profile requires a verified header sample: {profile_id}"
            )
        candidates = profile.get("encoding_candidates")
        if not isinstance(candidates, list) or not candidates:
            raise ProviderConfigurationError(
                f"Broker CSV profile has no encoding candidates: {profile_id}"
            )
        last_error: UnicodeError | None = None
        for encoding in candidates:
            if not isinstance(encoding, str) or not encoding:
                continue
            try:
                with path.open("r", encoding=encoding, newline="") as stream:
                    reader = csv.DictReader(stream)
                    if reader.fieldnames is None:
                        raise ProviderDataError("Broker CSV has no header")
                    records = list(reader)
                return self.map_records(
                    profile_id=profile_id,
                    dataset_id=dataset_id,
                    records=records,
                )
            except UnicodeError as exc:
                last_error = exc
                continue
            except OSError as exc:
                raise ProviderConfigurationError(
                    f"Cannot read broker CSV file: {path.name}"
                ) from exc
        raise ProviderDataError(
            f"Broker CSV encoding is unsupported for profile: {profile_id}"
        ) from last_error

    def map_records(
        self,
        *,
        profile_id: str,
        dataset_id: str,
        records: Iterable[Mapping[str, Any]],
    ) -> list[dict[str, str]]:
        profile = self._profiles.get(profile_id)
        if not isinstance(profile, dict):
            raise ProviderConfigurationError(
                f"Unknown broker CSV profile: {profile_id}"
            )
        if self.profile_status(profile_id) != "active":
            raise BrokerMappingPending(
                f"Broker CSV profile requires a verified header sample: {profile_id}"
            )
        source_records = list(records)
        if profile.get("passthrough") is True:
            return [
                {
                    str(key): "" if value is None else str(value)
                    for key, value in record.items()
                }
                for record in source_records
            ]
        datasets = profile.get("datasets")
        definition = datasets.get(dataset_id) if isinstance(datasets, dict) else None
        if not isinstance(definition, dict):
            raise ProviderConfigurationError(
                f"Broker profile does not map dataset: {dataset_id}"
            )
        columns = definition.get("columns")
        required = definition.get("required_fields", [])
        if not isinstance(columns, dict) or not isinstance(required, list):
            raise ProviderConfigurationError(
                f"Broker dataset mapping is invalid: {profile_id}/{dataset_id}"
            )
        return [
            self._map_record(
                profile_id=profile_id,
                dataset_id=dataset_id,
                record=record,
                columns=columns,
                required=required,
            )
            for record in source_records
        ]

    @staticmethod
    def _map_record(
        *,
        profile_id: str,
        dataset_id: str,
        record: Mapping[str, Any],
        columns: Mapping[str, Any],
        required: list[Any],
    ) -> dict[str, str]:
        mapped: dict[str, str] = {}
        for canonical_name, aliases_value in columns.items():
            aliases = (
                aliases_value
                if isinstance(aliases_value, list)
                else [aliases_value]
            )
            source_name = next(
                (
                    alias
                    for alias in aliases
                    if isinstance(alias, str) and alias in record
                ),
                None,
            )
            mapped[canonical_name] = (
                ""
                if source_name is None or record[source_name] is None
                else str(record[source_name])
            )
        missing = [
            str(field)
            for field in required
            if not mapped.get(str(field), "").strip()
        ]
        if missing:
            raise ProviderDataError(
                f"Broker CSV record is missing required mapped fields for "
                f"{profile_id}/{dataset_id}: {', '.join(sorted(missing))}"
            )
        return mapped
