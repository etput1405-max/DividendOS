"""Extension point for a future approved market-data source."""

from __future__ import annotations

from datetime import datetime, timezone

from .base_provider import (
    ProviderNotice,
    ProviderRequest,
    ProviderSnapshot,
)


class FutureMarketDataProvider:
    """Non-operational Provider that never fabricates market records."""

    provider_id = "future-market-data"

    def fetch(self, request: ProviderRequest) -> ProviderSnapshot:
        return ProviderSnapshot(
            provider_id=self.provider_id,
            retrieved_at=datetime.now(timezone.utc),
            batches=(),
            notices=(
                ProviderNotice(
                    code="FUTURE_PROVIDER_UNCONFIGURED",
                    message="No approved future market-data adapter is configured",
                ),
            ),
        )
