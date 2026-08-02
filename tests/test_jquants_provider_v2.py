import json
import unittest
from datetime import date
from urllib.parse import parse_qs, urlparse

from dividendos.data.providers import JQuantsProvider, ProviderRequest


class RecordingTransport:
    def __init__(self):
        self.calls = []

    def __call__(self, url, headers, timeout):
        self.calls.append((url, dict(headers), timeout))
        if "equities/master" in url:
            data = [{"Date": "2025-11-05", "Code": "12340", "CoName": "Test"}]
        elif "equities/bars/daily" in url:
            data = [{"Date": "2025-11-04", "Code": "12340", "AdjC": "100"}]
        elif "fins/summary" in url:
            data = [{"DiscDate": "2025-11-05", "Code": "12340"}]
        else:
            data = []
        return json.dumps({"data": data}).encode("utf-8")


class WeekendMasterTransport(RecordingTransport):
    def __call__(self, url, headers, timeout):
        self.calls.append((url, dict(headers), timeout))
        if "equities/master" not in url:
            return json.dumps({"data": []}).encode("utf-8")
        query_date = parse_qs(urlparse(url).query)["date"][0]
        record_date = "2025-11-10" if query_date == "20251108" else "2025-11-07"
        data = [{"Date": record_date, "Code": "12340", "CoName": "Test"}]
        return json.dumps({"data": data}).encode("utf-8")


class JQuantsProviderV2Tests(unittest.TestCase):
    def test_future_dated_weekend_master_falls_back_without_lookahead(self):
        transport = WeekendMasterTransport()
        provider = JQuantsProvider(
            api_key="secret-test-value",
            transport=transport,
            request_interval_seconds=0,
            maximum_master_lookback_days=2,
            sleeper=lambda _: None,
        )

        snapshot = provider.fetch(
            ProviderRequest(
                as_of=date(2025, 11, 8),
                datasets=("listed_companies",),
            )
        )

        records = snapshot.records_for("listed_companies")
        self.assertEqual([record["Date"] for record in records], ["2025-11-07"])
        urls = [url for url, _, _ in transport.calls]
        self.assertTrue(any("date=20251108" in url for url in urls))
        self.assertTrue(any("date=20251107" in url for url in urls))
        notice_codes = {notice.code for notice in snapshot.notices}
        self.assertIn("JQUANTS_FUTURE_MASTER_REJECTED", notice_codes)
        self.assertIn("JQUANTS_MASTER_DATE_FALLBACK", notice_codes)

    def test_fetch_uses_header_secret_and_returns_explicit_unsupported_notices(self):
        transport = RecordingTransport()
        provider = JQuantsProvider(
            api_key="secret-test-value",
            transport=transport,
            request_interval_seconds=0,
            sleeper=lambda _: None,
        )

        snapshot = provider.fetch(
            ProviderRequest(
                as_of=date(2025, 11, 5),
                datasets=(
                    "listed_companies",
                    "daily_prices",
                    "financials",
                    "dividends",
                    "corporate_actions",
                ),
            )
        )

        self.assertEqual(len(snapshot.records_for("listed_companies")), 1)
        self.assertEqual(len(snapshot.records_for("daily_prices")), 1)
        self.assertEqual(len(snapshot.records_for("financials")), 1)
        self.assertIn(
            "JQUANTS_DIVIDEND_UNAVAILABLE",
            {notice.code for notice in snapshot.notices},
        )
        for url, headers, _ in transport.calls:
            self.assertNotIn("secret-test-value", url)
            self.assertEqual(headers["x-api-key"], "secret-test-value")
        serialized = repr(snapshot)
        self.assertNotIn("secret-test-value", serialized)

    def test_since_uses_bounded_daily_queries_for_resumable_backfill(self):
        transport = RecordingTransport()
        provider = JQuantsProvider(
            api_key="secret-test-value",
            transport=transport,
            request_interval_seconds=0,
            sleeper=lambda _: None,
        )

        snapshot = provider.fetch(
            ProviderRequest(
                as_of=date(2025, 11, 5),
                since=date(2023, 11, 5),
                until=date(2024, 2, 5),
                datasets=("daily_prices", "financials"),
            )
        )

        self.assertEqual(len(snapshot.records_for("daily_prices")), 7)
        self.assertEqual(len(snapshot.records_for("financials")), 7)
        urls = [call[0] for call in transport.calls]
        price_urls = [
            url for url in urls if "equities/bars/daily" in url
        ]
        self.assertEqual(len(price_urls), 7)
        self.assertTrue(
            any("date=20240130" in url for url in price_urls)
        )
        self.assertTrue(
            any("date=20240205" in url for url in price_urls)
        )

    def test_free_entitlement_lag_is_applied_without_changing_master_date(self):
        transport = RecordingTransport()
        provider = JQuantsProvider(
            api_key="secret-test-value",
            transport=transport,
            request_interval_seconds=0,
            availability_lag_days=84,
            sleeper=lambda _: None,
        )

        snapshot = provider.fetch(
            ProviderRequest(
                as_of=date(2025, 11, 5),
                datasets=("listed_companies", "daily_prices", "financials"),
            )
        )

        urls = [call[0] for call in transport.calls]
        self.assertTrue(
            any(
                "equities/master" in url and "date=20251105" in url
                for url in urls
            )
        )
        self.assertTrue(
            any("equities/bars/daily" in url and "date=20250813" in url for url in urls)
        )
        self.assertTrue(
            any("fins/summary" in url and "date=20250813" in url for url in urls)
        )
        self.assertIn(
            "JQUANTS_EXPECTED_LAG_APPLIED",
            {notice.code for notice in snapshot.notices},
        )

    def test_targeted_history_uses_one_range_and_one_financial_call_per_code(self):
        transport = RecordingTransport()
        provider = JQuantsProvider(
            api_key="secret-test-value",
            transport=transport,
            request_interval_seconds=0,
            target_security_codes=("1234", "56780"),
            sleeper=lambda _: None,
        )

        snapshot = provider.fetch(
            ProviderRequest(
                as_of=date(2025, 11, 5),
                since=date(2023, 11, 5),
                until=date(2025, 8, 13),
                datasets=("daily_prices", "financials"),
            )
        )

        urls = [call[0] for call in transport.calls]
        price_urls = [
            url for url in urls if "equities/bars/daily" in url
        ]
        financial_urls = [
            url for url in urls if "fins/summary" in url
        ]
        self.assertEqual(len(price_urls), 2)
        self.assertEqual(len(financial_urls), 2)
        self.assertTrue(all("from=" in url and "to=" in url for url in price_urls))
        self.assertTrue(any("code=12340" in url for url in price_urls))
        self.assertTrue(any("code=56780" in url for url in financial_urls))
        self.assertIn(
            "JQUANTS_TARGETED_HISTORY_APPLIED",
            {notice.code for notice in snapshot.notices},
        )


if __name__ == "__main__":
    unittest.main()
