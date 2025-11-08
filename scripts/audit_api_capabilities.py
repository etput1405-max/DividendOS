"""Small live entitlement audit that never prints credentials or record values."""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any, Callable

from dividendos.data.providers import EDINETProvider, JQuantsProvider
from dividendos.data.providers.base_provider import ProviderError

REPRESENTATIVE_CODE = "86970"


def _date_bounds(records: list[dict[str, Any]], fields: tuple[str, ...]) -> dict[str, Any]:
    dates = sorted(
        {
            str(record.get(field))
            for record in records
            for field in fields
            if record.get(field)
        }
    )
    return {
        "record_count": len(records),
        "earliest_record_date": dates[0] if dates else None,
        "latest_record_date": dates[-1] if dates else None,
        "field_names": sorted(records[0]) if records else [],
    }


def _probe(operation: Callable[[], list[dict[str, Any]]], date_fields: tuple[str, ...]) -> dict[str, Any]:
    try:
        records = operation()
        return {
            "accessible": True,
            **_date_bounds(records, date_fields),
        }
    except ProviderError as exc:
        return {
            "accessible": False,
            "error_type": type(exc).__name__,
            "error": str(exc),
        }


def main() -> int:
    as_of = date.today()
    expected_lag_days = 84
    available_to = as_of - timedelta(days=expected_lag_days)
    # Free coverage is a two-year window whose newest twelve weeks are delayed;
    # it is not two years counted backward from the delayed boundary.
    range_start = as_of - timedelta(days=365 * 2 - 1)
    jquants = JQuantsProvider(
        max_retries=1,
        request_interval_seconds=12.1,
    )
    edinet = EDINETProvider()

    master = _probe(
        lambda: jquants.fetch_listed_companies(date=as_of.strftime("%Y%m%d")),
        ("Date",),
    )
    prices = _probe(
        lambda: jquants.fetch_daily_prices(
            code=REPRESENTATIVE_CODE,
            from_yyyymmdd=range_start.strftime("%Y%m%d"),
            to_yyyymmdd=available_to.strftime("%Y%m%d"),
        ),
        ("Date",),
    )
    financials = _probe(
        lambda: jquants.fetch_financials(
            code=REPRESENTATIVE_CODE,
            from_yyyymmdd=range_start.strftime("%Y%m%d"),
            to_yyyymmdd=as_of.strftime("%Y%m%d"),
        ),
        ("DiscDate", "DisclosedDate"),
    )
    dividends = _probe(
        lambda: jquants._get_paginated(  # noqa: SLF001 - explicit audit boundary
            "fins/dividend",
            {"code": REPRESENTATIVE_CODE},
        ),
        ("PubDate", "Date"),
    )
    financial_details = _probe(
        lambda: jquants._get_paginated(  # noqa: SLF001 - explicit audit boundary
            "fins/details",
            {"code": REPRESENTATIVE_CODE},
        ),
        ("DiscDate", "DisclosedDate"),
    )
    edinet_documents = _probe(
        lambda: edinet.fetch_document_list(as_of),
        ("submitDateTime",),
    )

    result = {
        "audit_date": as_of.isoformat(),
        "credentials_present": {
            "jquants": True,
            "edinet": True,
        },
        "jquants": {
            "representative_code": REPRESENTATIVE_CODE,
            "requested_from": range_start.isoformat(),
            "requested_to": available_to.isoformat(),
            "expected_lag_days": expected_lag_days,
            "listed_company_master": master,
            "daily_prices": prices,
            "financial_summary": financials,
            "cash_dividend": dividends,
            "financial_details": financial_details,
        },
        "edinet": {
            "document_list": edinet_documents,
        },
        "security": {
            "credential_values_emitted": False,
            "record_values_emitted": False,
        },
    }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
