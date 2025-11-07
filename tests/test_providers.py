import os
import unittest
from pathlib import Path
from unittest.mock import patch

from dividendos.data.providers.base_provider import ProviderAuthenticationError
from dividendos.data.providers.fixture_provider import FixtureProvider
from dividendos.data.providers.jquants_provider import JQuantsProvider
from dividendos.data.providers import FutureMarketDataProvider, ProviderRequest
from datetime import date


FIXTURE = Path(__file__).resolve().parents[1] / "data" / "fixtures" / "provider_sample.json"


class FakeJQuantsClient:
    def get_eq_master(self):
        return [{"Code": "00000", "CompanyName": "Synthetic"}]

    def get_eq_bars_daily(self, **filters):
        return [{"Code": filters.get("code"), "Date": filters.get("date")}]

    def get_fin_summary(self, **filters):
        return [{"Code": filters.get("code"), "NetIncome": 1}]


class ProviderTests(unittest.TestCase):
    def test_fixture_provider_is_deterministic_and_explicitly_synthetic(self):
        provider = FixtureProvider(FIXTURE)
        first = provider.fetch_listed_companies()
        second = provider.fetch_listed_companies()
        self.assertEqual(first, second)
        self.assertFalse(first[0]["supported"])
        self.assertTrue(provider.healthcheck()["fixture"])

    def test_jquants_adapter_supports_injected_official_client_shape(self):
        provider = JQuantsProvider(client=FakeJQuantsClient())
        self.assertEqual(provider.healthcheck()["record_count"], 1)
        self.assertEqual(provider.fetch_daily_prices(code="00000")[0]["Code"], "00000")

    def test_missing_jquants_credentials_fail_clearly_without_secret_value(self):
        fake_module = type("FakeModule", (), {"ClientV2": object, "Client": object})
        with patch.dict(os.environ, {}, clear=True), patch.dict(
            "sys.modules", {"jquantsapi": fake_module}
        ):
            with self.assertRaises(ProviderAuthenticationError) as context:
                JQuantsProvider()
        self.assertNotIn("API_KEY=", str(context.exception))

    def test_future_provider_returns_unsupported_notice_without_fake_data(self):
        snapshot = FutureMarketDataProvider().fetch(
            ProviderRequest(as_of=date(2025, 11, 4))
        )

        self.assertEqual(snapshot.batches, ())
        self.assertEqual(
            snapshot.notices[0].code,
            "FUTURE_PROVIDER_UNCONFIGURED",
        )
