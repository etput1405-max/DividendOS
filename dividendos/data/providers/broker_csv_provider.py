"""DataProvider adapter for one configuration-mapped broker CSV export."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from ..broker_csv_mapper import BrokerCSVMapper
from .base_provider import ProviderBatch, ProviderRequest, ProviderSnapshot


class BrokerCSVProvider:
    def __init__(
        self,
        *,
        profile_id: str,
        dataset_id: str,
        path: Path,
        mapping_config_path: Path,
    ) -> None:
        self.profile_id = profile_id
        self.dataset_id = dataset_id
        self.path = path
        self.provider_id = f"broker-csv:{profile_id}"
        self._mapper = BrokerCSVMapper(mapping_config_path)

    def fetch(self, request: ProviderRequest) -> ProviderSnapshot:
        if request.datasets and self.dataset_id not in request.datasets:
            return ProviderSnapshot(
                provider_id=self.provider_id,
                retrieved_at=datetime.now(timezone.utc),
                batches=(),
            )
        records = self._mapper.map_file(
            profile_id=self.profile_id,
            dataset_id=self.dataset_id,
            path=self.path,
        )
        return ProviderSnapshot(
            provider_id=self.provider_id,
            retrieved_at=datetime.now(timezone.utc),
            batches=(
                ProviderBatch(
                    dataset_id=self.dataset_id,
                    records=tuple(records),
                ),
            ),
        )
