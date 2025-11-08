"""Normalization port between raw Provider snapshots and domain data."""

from __future__ import annotations

from typing import Protocol

from dividendos.domain import CanonicalDataset

from ..providers import ProviderSnapshot


class DataNormalizer(Protocol):
    def normalize(self, snapshot: ProviderSnapshot) -> CanonicalDataset:
        """Return canonical records without evaluation or presentation."""
