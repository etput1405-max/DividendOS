import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from dividendos.data.providers import (
    AllowlistedWebProvider,
    ProviderConfigurationError,
    ProviderRequest,
)


def _config(source):
    return {
        "schema_version": 1,
        "default_policy": "deny",
        "max_response_bytes": 10000,
        "sources": [source] if source else [],
    }


class AllowlistedWebProviderTests(unittest.TestCase):
    def _provider(self, config, payload=b""):
        temporary = tempfile.TemporaryDirectory()
        path = Path(temporary.name) / "web.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        provider = AllowlistedWebProvider(
            path,
            transport=lambda url, headers, timeout: payload,
        )
        self.addCleanup(temporary.cleanup)
        return provider

    def test_empty_allowlist_fetches_nothing_and_reports_notice(self):
        snapshot = self._provider(_config(None)).fetch(
            ProviderRequest(as_of=date(2025, 11, 5))
        )

        self.assertEqual(snapshot.batches, ())
        self.assertEqual(
            [notice.code for notice in snapshot.notices],
            ["WEB_SOURCE_ALLOWLIST_EMPTY"],
        )

    def test_approved_csv_is_mapped_without_html_scraping(self):
        source = {
            "source_id": "issuer-approved-csv",
            "status": "approved",
            "url": "https://ir.example.jp/dividends.csv",
            "format": "csv",
            "dataset_id": "dividends",
            "rights_basis": "Issuer explicitly permits private automated download",
            "terms_reviewed_on": "2025-11-05",
            "allowed_hosts": ["ir.example.jp"],
            "field_map": {
                "security_code": "code",
                "record_date": "date",
                "dividend_per_share": "dps"
            },
            "constant_fields": {
                "payment_date": "",
                "currency": "JPY",
                "status": "actual"
            },
            "record_key_fields": ["security_code", "record_date"]
        }
        provider = self._provider(
            _config(source),
            b"code,date,dps\n0000,2025-03-31,25\n",
        )

        snapshot = provider.fetch(ProviderRequest(as_of=date(2025, 11, 5)))
        record = snapshot.batches[0].records[0]

        self.assertEqual(record["security_code"], "0000")
        self.assertEqual(record["dividend_per_share"], "25")
        self.assertEqual(record["source_name"], "issuer-approved-csv")
        self.assertNotIn("html", source["format"])

    def test_unallowlisted_host_is_rejected_before_transport(self):
        source = {
            "source_id": "bad-host",
            "status": "approved",
            "url": "https://unreviewed.example.jp/data.json",
            "format": "json",
            "dataset_id": "listed_companies",
            "rights_basis": "reviewed",
            "terms_reviewed_on": "2025-11-05",
            "allowed_hosts": ["approved.example.jp"],
            "field_map": {"security_code": "code"}
        }
        provider = self._provider(_config(source), b"[]")

        with self.assertRaises(ProviderConfigurationError):
            provider.fetch(ProviderRequest(as_of=date(2025, 11, 5)))


if __name__ == "__main__":
    unittest.main()
