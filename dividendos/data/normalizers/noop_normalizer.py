"""Normalizer for intentionally non-operational Provider extension points."""

from __future__ import annotations

from dividendos.domain import (
    CANONICAL_SCHEMA_VERSION,
    CanonicalDataset,
    DataQualityWarning,
    DataState,
)

from ..providers import ProviderSnapshot


class NoopNormalizer:
    schema_version = CANONICAL_SCHEMA_VERSION

    def normalize(self, snapshot: ProviderSnapshot) -> CanonicalDataset:
        return CanonicalDataset(
            schema_version=self.schema_version,
            warnings=tuple(
                DataQualityWarning(
                    code=notice.code,
                    message=notice.message,
                    dataset=notice.dataset_id or "provider",
                    state=DataState.UNSUPPORTED,
                    provider_id=snapshot.provider_id,
                )
                for notice in snapshot.notices
            ),
        )
