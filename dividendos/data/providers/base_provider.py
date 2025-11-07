"""Provider contracts owned by DividendOS, not by an external SDK."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Mapping, Protocol


class ProviderError(RuntimeError):
    """Base class for provider failures safe to expose without credentials."""


class ProviderConfigurationError(ProviderError):
    """Provider client or required non-secret configuration is unavailable."""


class ProviderAuthenticationError(ProviderError):
    """Credentials are missing or rejected."""


class ProviderDataError(ProviderError):
    """Provider data is malformed, incomplete, or unsafe to process."""


@dataclass(frozen=True)
class ProviderRequest:
    """Provider-neutral acquisition request."""

    as_of: date
    since: date | None = None
    until: date | None = None
    datasets: tuple[str, ...] = ()


@dataclass(frozen=True)
class ProviderNotice:
    """Non-fatal acquisition warning safe to include in private reports."""

    code: str
    message: str
    dataset_id: str | None = None


@dataclass(frozen=True)
class ProviderBatch:
    """One provider-specific raw dataset."""

    dataset_id: str
    records: tuple[Mapping[str, Any], ...]


@dataclass(frozen=True)
class ProviderSnapshot:
    """Raw acquisition result passed only to a provider-specific Normalizer."""

    provider_id: str
    retrieved_at: datetime
    batches: tuple[ProviderBatch, ...]
    notices: tuple[ProviderNotice, ...] = ()

    def records_for(self, dataset_id: str) -> tuple[Mapping[str, Any], ...]:
        for batch in self.batches:
            if batch.dataset_id == dataset_id:
                return batch.records
        return ()


class DataProvider(Protocol):
    """Replaceable acquisition port owned by DividendOS."""

    provider_id: str

    def fetch(self, request: ProviderRequest) -> ProviderSnapshot:
        """Fetch provider-specific records without normalization or evaluation."""


class LegacyMarketDataProvider(DataProvider, Protocol):
    """Compatibility port for the original dataset-specific methods."""

    def healthcheck(self) -> dict[str, Any]:
        """Perform the smallest authenticated request and return safe metadata."""

    def fetch_listed_companies(self) -> list[dict[str, Any]]:
        """Fetch the listed-instrument master."""

    def fetch_daily_prices(self, **filters: Any) -> list[dict[str, Any]]:
        """Fetch daily prices using provider-supported filters."""

    def fetch_financials(self, **filters: Any) -> list[dict[str, Any]]:
        """Fetch financial summary records using provider-supported filters."""


class ExtendedMarketDataProvider(LegacyMarketDataProvider, Protocol):
    """Acquisition port for the five free-import dataset classes."""

    def fetch_dividends(self, **filters: Any) -> list[dict[str, Any]]:
        """Fetch dividend event or forecast records."""

    def fetch_corporate_actions(self, **filters: Any) -> list[dict[str, Any]]:
        """Fetch split, consolidation, and other adjustment evidence."""


class FilingProvider(Protocol):
    """Acquisition port for filing lists and immutable document archives."""

    provider_id: str

    def healthcheck(self, filing_date: date | None = None) -> dict[str, Any]:
        """Perform the smallest authenticated metadata request."""

    def fetch_document_list(self, filing_date: date) -> list[dict[str, Any]]:
        """Fetch filing metadata for one calendar date."""

    def download_document(self, document_id: str, document_type: int = 5) -> bytes:
        """Download one provider archive without interpreting its contents."""
