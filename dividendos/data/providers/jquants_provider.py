"""Private J-Quants API v2 acquisition adapter.

The runtime path uses only the Python standard library.  An injected official
client remains supported for compatibility tests.  Credentials are header-only
and never appear in URLs, snapshots, notices, or exceptions.
"""

from __future__ import annotations

import json
import os
import time
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable, Iterable, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

from .base_provider import (
    ProviderAuthenticationError,
    ProviderBatch,
    ProviderConfigurationError,
    ProviderDataError,
    ProviderError,
    ProviderNotice,
    ProviderRequest,
    ProviderSnapshot,
)
from ..http_transport import windows_trust_https_transport

JQUANTS_API_BASE_URL = "https://api.jquants.com/v2"
DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_RETRIES = 3
DEFAULT_REQUEST_INTERVAL_SECONDS = 0.25
DEFAULT_MASTER_LOOKBACK_DAYS = 7
Transport = Callable[[str, Mapping[str, str], float], bytes]


def _default_transport(
    url: str,
    headers: Mapping[str, str],
    timeout: float,
) -> bytes:
    return windows_trust_https_transport(url, headers, timeout)


def _records(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [dict(item) for item in value]
    if hasattr(value, "to_dict"):
        converted = value.to_dict(orient="records")
        return [dict(item) for item in converted]
    if isinstance(value, dict):
        for candidate in ("data", "info", "records"):
            nested = value.get(candidate)
            if isinstance(nested, list):
                return [dict(item) for item in nested]
    raise ProviderDataError("J-Quants returned an unsupported response shape")


class JQuantsProvider:
    provider_id = "jquants"

    def __init__(
        self,
        client: Any | None = None,
        *,
        api_key: str | None = None,
        transport: Transport | None = None,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        max_retries: int = DEFAULT_RETRIES,
        request_interval_seconds: float = DEFAULT_REQUEST_INTERVAL_SECONDS,
        availability_lag_days: int = 0,
        maximum_price_range_days: int = 7,
        maximum_financial_range_days: int = 7,
        maximum_master_lookback_days: int = DEFAULT_MASTER_LOOKBACK_DAYS,
        target_security_codes: Iterable[str] = (),
        maximum_target_history_days: int = 365,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        if timeout_seconds <= 0:
            raise ProviderConfigurationError("J-Quants timeout must be positive")
        if max_retries < 0:
            raise ProviderConfigurationError("J-Quants max_retries cannot be negative")
        if request_interval_seconds < 0:
            raise ProviderConfigurationError(
                "J-Quants request interval cannot be negative"
            )
        if availability_lag_days < 0:
            raise ProviderConfigurationError(
                "J-Quants availability lag cannot be negative"
            )
        if maximum_financial_range_days <= 0:
            raise ProviderConfigurationError(
                "J-Quants financial range limit must be positive"
            )
        if maximum_master_lookback_days < 0:
            raise ProviderConfigurationError(
                "J-Quants master lookback cannot be negative"
            )
        if maximum_price_range_days <= 0:
            raise ProviderConfigurationError(
                "J-Quants price range limit must be positive"
            )
        if maximum_target_history_days <= 0:
            raise ProviderConfigurationError(
                "J-Quants target history limit must be positive"
            )
        self._client = client
        self._api_key = api_key or os.environ.get("JQUANTS_API_KEY")
        if self._client is None and not self._api_key:
            raise ProviderAuthenticationError("Set JQUANTS_API_KEY")
        self._transport = transport or _default_transport
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._request_interval = request_interval_seconds
        self._availability_lag_days = availability_lag_days
        self._maximum_price_range_days = maximum_price_range_days
        self._maximum_financial_range_days = maximum_financial_range_days
        self._maximum_master_lookback_days = maximum_master_lookback_days
        self._target_security_codes = tuple(
            (
                value + "0"
                if len(value) == 4 and value.isdigit()
                else value
            )
            for value in dict.fromkeys(
                str(item).strip()
                for item in target_security_codes
                if str(item).strip()
            )
        )
        self._maximum_target_history_days = maximum_target_history_days
        self._sleep = sleeper
        self._last_request_at: float | None = None

    def _pace_request(self) -> None:
        if self._request_interval <= 0 or self._last_request_at is None:
            return
        remaining = (
            self._request_interval
            - (time.monotonic() - self._last_request_at)
        )
        if remaining > 0:
            self._sleep(remaining)

    @staticmethod
    def _date_text(value: date) -> str:
        if not isinstance(value, date):
            raise ProviderConfigurationError("J-Quants date must be a date")
        return value.strftime("%Y%m%d")

    def _request_json(
        self,
        path: str,
        parameters: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        query = urlencode(dict(parameters or {}))
        url = f"{JQUANTS_API_BASE_URL}/{path}"
        if query:
            url = f"{url}?{query}"
        headers = {
            "Accept": "application/json",
            "User-Agent": "DividendOS/0.3 private-data-acquisition",
            "x-api-key": self._api_key or "",
        }
        for attempt in range(self._max_retries + 1):
            try:
                self._pace_request()
                payload_bytes = self._transport(url, headers, self._timeout)
                self._last_request_at = time.monotonic()
                payload = json.loads(payload_bytes.decode("utf-8"))
                if not isinstance(payload, dict):
                    raise ProviderDataError(
                        "J-Quants response root must be a JSON object"
                    )
                return payload
            except HTTPError as exc:
                self._last_request_at = time.monotonic()
                if exc.code in (401, 403):
                    raise ProviderAuthenticationError(
                        f"J-Quants denied operation {path}"
                    ) from None
                if exc.code == 429 and attempt < self._max_retries:
                    self._sleep(min(60.0, float(2 ** (attempt + 1))))
                    continue
                raise ProviderError(
                    f"J-Quants request failed for {path} with HTTP {exc.code}"
                ) from None
            except (URLError, OSError) as exc:
                self._last_request_at = time.monotonic()
                if attempt < self._max_retries:
                    self._sleep(min(60.0, float(2 ** (attempt + 1))))
                    continue
                raise ProviderError(f"J-Quants request failed for {path}") from None
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ProviderDataError(
                    f"J-Quants response for {path} is not valid UTF-8 JSON"
                ) from exc
        raise ProviderError(f"J-Quants request failed for {path}")

    def _get_paginated(
        self,
        path: str,
        parameters: Mapping[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        query = dict(parameters or {})
        result: list[dict[str, Any]] = []
        while True:
            payload = self._request_json(path, query)
            records = payload.get("data", [])
            if not isinstance(records, list) or not all(
                isinstance(record, dict) for record in records
            ):
                raise ProviderDataError(
                    f"J-Quants response for {path} has invalid data records"
                )
            result.extend(dict(record) for record in records)
            pagination_key = payload.get("pagination_key")
            if not pagination_key:
                return result
            query["pagination_key"] = str(pagination_key)

    def _call_client(
        self,
        aliases: tuple[str, ...],
        **filters: Any,
    ) -> list[dict[str, Any]]:
        for name in aliases:
            method = getattr(self._client, name, None)
            if callable(method):
                try:
                    return _records(method(**filters))
                except ProviderError:
                    raise
                except Exception as exc:
                    raise ProviderError(
                        f"J-Quants request failed for operation {name}"
                    ) from exc
        raise ProviderConfigurationError(
            f"Injected J-Quants client does not support {aliases[0]}"
        )

    @staticmethod
    def _api_filters(filters: Mapping[str, Any]) -> dict[str, str]:
        aliases = {
            "date_yyyymmdd": "date",
            "from_yyyymmdd": "from",
            "to_yyyymmdd": "to",
        }
        result: dict[str, str] = {}
        for key, value in filters.items():
            if value not in (None, ""):
                result[aliases.get(key, key)] = str(value)
        return result

    def healthcheck(self) -> dict[str, Any]:
        records = self.fetch_listed_companies()
        return {
            "provider": self.provider_id,
            "authenticated": True,
            "record_count": len(records),
        }

    def fetch_listed_companies(self, **filters: Any) -> list[dict[str, Any]]:
        if self._client is not None:
            return self._call_client(("get_eq_master", "get_listed_info"), **filters)
        return self._get_paginated(
            "equities/master",
            self._api_filters(filters),
        )

    @staticmethod
    def _master_record_date(record: Mapping[str, Any]) -> date | None:
        raw = record.get("Date")
        if isinstance(raw, datetime):
            return raw.date()
        if isinstance(raw, date):
            return raw
        text = str(raw or "").strip()
        for pattern in ("%Y-%m-%d", "%Y%m%d"):
            try:
                return datetime.strptime(text, pattern).date()
            except ValueError:
                continue
        return None

    def _fetch_master_as_of(
        self,
        requested_as_of: date,
        notices: list[ProviderNotice],
    ) -> list[dict[str, Any]]:
        rejected_future_rows = 0
        for offset in range(self._maximum_master_lookback_days + 1):
            query_date = requested_as_of - timedelta(days=offset)
            records = self.fetch_listed_companies(date=self._date_text(query_date))
            future_rows = [
                record
                for record in records
                if (
                    (record_date := self._master_record_date(record)) is not None
                    and record_date > requested_as_of
                )
            ]
            if future_rows:
                rejected_future_rows += len(future_rows)
                continue
            if not records:
                continue
            if rejected_future_rows:
                notices.append(
                    ProviderNotice(
                        "JQUANTS_FUTURE_MASTER_REJECTED",
                        (
                            "J-Quants returned future-dated company master rows; "
                            f"{rejected_future_rows} rows were rejected"
                        ),
                        "listed_companies",
                    )
                )
            if offset:
                notices.append(
                    ProviderNotice(
                        "JQUANTS_MASTER_DATE_FALLBACK",
                        (
                            "J-Quants company master used the latest non-future "
                            f"query date {query_date.isoformat()}"
                        ),
                        "listed_companies",
                    )
                )
            return records
        if rejected_future_rows:
            notices.append(
                ProviderNotice(
                    "JQUANTS_FUTURE_MASTER_REJECTED",
                    (
                        "J-Quants returned only future-dated company master "
                        f"rows within the bounded lookback; {rejected_future_rows} "
                        "rows were rejected"
                    ),
                    "listed_companies",
                )
            )
        return []

    def fetch_daily_prices(self, **filters: Any) -> list[dict[str, Any]]:
        if self._client is not None:
            return self._call_client(
                ("get_eq_bars_daily", "get_prices_daily_quotes"),
                **filters,
            )
        return self._get_paginated(
            "equities/bars/daily",
            self._api_filters(filters),
        )

    def fetch_financials(self, **filters: Any) -> list[dict[str, Any]]:
        if self._client is not None:
            return self._call_client(
                ("get_fin_summary", "get_fins_statements"),
                **filters,
            )
        return self._get_paginated(
            "fins/summary",
            self._api_filters(filters),
        )

    @staticmethod
    def _backfill_candidates(start: date, end: date) -> tuple[date, ...]:
        candidates = (
            start,
            end - timedelta(days=365 * 3),
            end - timedelta(days=365 * 2),
            end - timedelta(days=365),
            end - timedelta(days=120),
        )
        result: list[date] = []
        for candidate in candidates:
            bounded = min(end, max(start, candidate))
            if bounded not in result:
                result.append(bounded)
        return tuple(result)

    def _fetch_supported_range(
        self,
        operation: Callable[..., list[dict[str, Any]]],
        *,
        start: date,
        end: date,
        dataset_id: str,
        notices: list[ProviderNotice],
    ) -> list[dict[str, Any]]:
        last_error: ProviderError | None = None
        for candidate in self._backfill_candidates(start, end):
            try:
                records = operation(
                    from_yyyymmdd=self._date_text(candidate),
                    to_yyyymmdd=self._date_text(end),
                )
                if not records and candidate != self._backfill_candidates(start, end)[-1]:
                    continue
                if candidate != start:
                    notices.append(
                        ProviderNotice(
                            "JQUANTS_BACKFILL_RANGE_LIMITED",
                            (
                                f"J-Quants accepted {dataset_id} history from "
                                f"{candidate.isoformat()}, not the requested "
                                f"{start.isoformat()}"
                            ),
                            dataset_id,
                        )
                    )
                return records
            except ProviderAuthenticationError:
                raise
            except ProviderError as exc:
                last_error = exc
                if self._request_interval:
                    self._sleep(self._request_interval)
        if last_error is not None:
            raise last_error
        return []

    def fetch(self, request: ProviderRequest) -> ProviderSnapshot:
        requested = set(request.datasets) if request.datasets else {
            "listed_companies",
            "daily_prices",
            "financials",
            "dividends",
            "corporate_actions",
        }
        batches: list[ProviderBatch] = []
        notices: list[ProviderNotice] = []
        available_as_of = request.as_of - timedelta(
            days=self._availability_lag_days
        )
        if self._availability_lag_days:
            notices.append(
                ProviderNotice(
                    "JQUANTS_EXPECTED_LAG_APPLIED",
                    (
                        "J-Quants entitlement delay applied; latest expected "
                        f"provider date is {available_as_of.isoformat()}"
                    ),
                )
            )

        if "listed_companies" in requested or "companies" in requested:
            try:
                records = self._fetch_master_as_of(request.as_of, notices)
                batches.append(ProviderBatch("listed_companies", tuple(records)))
            except ProviderError as exc:
                records = []
                notices.append(
                    ProviderNotice(
                        "JQUANTS_MASTER_FAILED",
                        f"J-Quants company master failed: {exc}",
                        "listed_companies",
                    )
                )
            if not records and not any(
                notice.code == "JQUANTS_MASTER_FAILED" for notice in notices
            ):
                notices.append(
                    ProviderNotice(
                        "JQUANTS_MASTER_EMPTY",
                        "J-Quants returned no company master records",
                        "listed_companies",
                    )
                )

        if "daily_prices" in requested or "price_histories" in requested:
            range_end = min(request.until or available_as_of, available_as_of)
            start = request.since or (range_end - timedelta(days=7))
            if start > range_end:
                start = range_end
            records: list[dict[str, Any]] = []
            try:
                if request.since is not None and self._target_security_codes:
                    target_end = available_as_of
                    target_start = target_end - timedelta(
                        days=self._maximum_target_history_days - 1
                    )
                    notices.append(
                        ProviderNotice(
                            "JQUANTS_TARGETED_HISTORY_APPLIED",
                            (
                                "Code-filtered price history bootstrap applied "
                                f"to {len(self._target_security_codes)} companies"
                            ),
                            "daily_prices",
                        )
                    )
                    for security_code in self._target_security_codes:
                        records.extend(
                            self.fetch_daily_prices(
                                code=security_code,
                                from_yyyymmdd=self._date_text(target_start),
                                to_yyyymmdd=self._date_text(target_end),
                            )
                        )
                elif request.since is not None and start != range_end:
                    range_start = max(
                        start,
                        range_end
                        - timedelta(days=self._maximum_price_range_days - 1),
                    )
                    if range_start != request.since:
                        notices.append(
                            ProviderNotice(
                                "JQUANTS_PRICE_RANGE_LIMITED",
                                (
                                    "J-Quants all-market price history request "
                                    f"was limited to {self._maximum_price_range_days} "
                                    "calendar days for safe resumability"
                                ),
                                "daily_prices",
                            )
                        )
                    cursor = range_start
                    while cursor <= range_end:
                        records.extend(
                            self.fetch_daily_prices(
                                date_yyyymmdd=self._date_text(cursor)
                            )
                        )
                        cursor += timedelta(days=1)
                else:
                    cursor = range_end
                    while cursor >= start:
                        day_records = self.fetch_daily_prices(
                            date_yyyymmdd=self._date_text(cursor)
                        )
                        if day_records:
                            records.extend(day_records)
                            break
                        cursor -= timedelta(days=1)
                        if cursor >= start and self._request_interval:
                            self._sleep(self._request_interval)
                batches.append(ProviderBatch("daily_prices", tuple(records)))
            except ProviderError as exc:
                notices.append(
                    ProviderNotice(
                        "JQUANTS_PRICE_FAILED",
                        f"J-Quants daily price update failed: {exc}",
                        "daily_prices",
                    )
                )
                if records:
                    batches.append(ProviderBatch("daily_prices", tuple(records)))
            if not records and not any(
                notice.code == "JQUANTS_PRICE_FAILED" for notice in notices
            ):
                notices.append(
                    ProviderNotice(
                        "JQUANTS_PRICE_EMPTY",
                        "J-Quants returned no prices for the requested period",
                        "daily_prices",
                    )
                )

        if "financials" in requested or "financial_statements" in requested:
            financial_records: list[dict[str, Any]] = []
            try:
                if request.since is not None and self._target_security_codes:
                    notices.append(
                        ProviderNotice(
                            "JQUANTS_TARGETED_HISTORY_APPLIED",
                            (
                                "Code-filtered financial history bootstrap "
                                f"applied to {len(self._target_security_codes)} companies"
                            ),
                            "financials",
                        )
                    )
                    for security_code in self._target_security_codes:
                        financial_records.extend(
                            self.fetch_financials(code=security_code)
                        )
                elif request.since is not None:
                    range_end = min(
                        request.until or available_as_of,
                        available_as_of,
                    )
                    range_start = max(
                        request.since,
                        range_end
                        - timedelta(
                            days=self._maximum_financial_range_days - 1
                        )
                    )
                    if range_start != request.since:
                        notices.append(
                            ProviderNotice(
                                "JQUANTS_FINANCIAL_RANGE_LIMITED",
                                (
                                    "J-Quants financial history request was "
                                    f"limited to {self._maximum_financial_range_days} "
                                    "calendar days for safe resumability"
                                ),
                                "financials",
                            )
                        )
                    cursor = range_start
                    while cursor <= range_end:
                        financial_records.extend(
                            self.fetch_financials(
                                date_yyyymmdd=self._date_text(cursor)
                            )
                        )
                        cursor += timedelta(days=1)
                else:
                    financial_records = self.fetch_financials(
                        date_yyyymmdd=self._date_text(available_as_of)
                    )
                batches.append(ProviderBatch("financials", tuple(financial_records)))
            except ProviderError as exc:
                notices.append(
                    ProviderNotice(
                        "JQUANTS_FINANCIAL_FAILED",
                        f"J-Quants financial summary update failed: {exc}",
                        "financials",
                    )
                )
                if financial_records:
                    batches.append(
                        ProviderBatch("financials", tuple(financial_records))
                    )
            if not financial_records and not any(
                notice.code == "JQUANTS_FINANCIAL_FAILED" for notice in notices
            ):
                notices.append(
                    ProviderNotice(
                        "JQUANTS_FINANCIAL_EMPTY",
                        "J-Quants returned no financial summaries for the requested period",
                        "financials",
                    )
                )

        if "dividends" in requested or "dividend_histories" in requested:
            notices.append(
                ProviderNotice(
                    "JQUANTS_DIVIDEND_UNAVAILABLE",
                    "The configured J-Quants entitlement does not provide the dividend endpoint",
                    "dividends",
                )
            )
        if "corporate_actions" in requested:
            notices.append(
                ProviderNotice(
                    "JQUANTS_CORPORATE_ACTION_UNAVAILABLE",
                    "No approved J-Quants corporate-action endpoint is configured",
                    "corporate_actions",
                )
            )
        return ProviderSnapshot(
            provider_id=self.provider_id,
            retrieved_at=datetime.now(timezone.utc),
            batches=tuple(batches),
            notices=tuple(notices),
        )
