"""Three-call, credential-safe J-Quants Free price parameter probe."""

from __future__ import annotations

import json
from typing import Any, Callable

from dividendos.data.providers import JQuantsProvider
from dividendos.data.providers.base_provider import ProviderError


def _probe(operation: Callable[[], list[dict[str, Any]]]) -> dict[str, Any]:
    try:
        records = operation()
        dates = sorted({str(record.get("Date")) for record in records if record.get("Date")})
        return {
            "accessible": True,
            "record_count": len(records),
            "earliest": dates[0] if dates else None,
            "latest": dates[-1] if dates else None,
        }
    except ProviderError as exc:
        return {
            "accessible": False,
            "error_type": type(exc).__name__,
            "error": str(exc),
        }


def main() -> int:
    provider = JQuantsProvider(max_retries=0, request_interval_seconds=12.1)
    result = {
        "code": "86970",
        "single_known_business_day": _probe(
            lambda: provider.fetch_daily_prices(
                code="86970",
                date_yyyymmdd="20240603",
            )
        ),
        "one_month_range": _probe(
            lambda: provider.fetch_daily_prices(
                code="86970",
                from_yyyymmdd="20240601",
                to_yyyymmdd="20240630",
            )
        ),
        "single_expected_delay_boundary": _probe(
            lambda: provider.fetch_daily_prices(
                code="86970",
                date_yyyymmdd="20250814",
            )
        ),
        "security": {
            "credential_values_emitted": False,
            "record_values_emitted": False,
        },
    }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
