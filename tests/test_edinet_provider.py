import json
import io
import os
import unittest
import zipfile
from datetime import date
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from dividendos.data.providers.base_provider import (
    ProviderAuthenticationError,
    ProviderConfigurationError,
    ProviderDataError,
    ProviderError,
)
from dividendos.data.providers.edinet_provider import EdinetProvider
from dividendos.data.providers import ProviderRequest


class EdinetProviderTests(unittest.TestCase):
    def test_document_list_uses_secret_without_returning_it(self):
        captured: dict[str, object] = {}

        def transport(url: str, timeout: float) -> bytes:
            captured["url"] = url
            captured["timeout"] = timeout
            return json.dumps(
                {"results": [{"docID": "S100TEST", "secCode": "00000"}]}
            ).encode("utf-8")

        provider = EdinetProvider(api_key="private-test-key", transport=transport)
        records = provider.fetch_document_list(date(2025, 11, 4))
        query = parse_qs(urlparse(str(captured["url"])).query)

        self.assertEqual(records[0]["docID"], "S100TEST")
        self.assertEqual(query["Subscription-Key"], ["private-test-key"])
        self.assertEqual(query["date"], ["2025-11-04"])
        self.assertNotIn(
            "private-test-key",
            json.dumps(provider.healthcheck(date(2025, 11, 4))),
        )
        snapshot = provider.fetch(ProviderRequest(as_of=date(2025, 11, 4)))
        self.assertEqual(snapshot.provider_id, "edinet")
        self.assertEqual(snapshot.batches[0].dataset_id, "edinet_documents")

    def test_missing_api_key_fails_before_network_access(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ProviderAuthenticationError):
                EdinetProvider()

    def test_transport_error_does_not_leak_secret(self):
        def failing_transport(url: str, timeout: float) -> bytes:
            raise ValueError(f"failed URL: {url}")

        provider = EdinetProvider(
            api_key="must-not-leak",
            transport=failing_transport,
        )

        with self.assertRaises(ProviderError) as context:
            provider.fetch_document_list(date(2025, 11, 4))

        self.assertNotIn("must-not-leak", str(context.exception))
        self.assertIsNone(context.exception.__cause__)

    def test_invalid_document_list_shape_is_rejected(self):
        provider = EdinetProvider(
            api_key="test",
            transport=lambda url, timeout: b'{"metadata": {}}',
        )

        with self.assertRaises(ProviderDataError):
            provider.fetch_document_list(date(2025, 11, 4))

    def test_document_download_validates_id_and_type(self):
        provider = EdinetProvider(
            api_key="test",
            transport=lambda url, timeout: b"archive",
        )

        self.assertEqual(provider.download_document("S100TEST", 5), b"archive")
        with self.assertRaises(ProviderConfigurationError):
            provider.download_document("../secret", 5)
        with self.assertRaises(ProviderConfigurationError):
            provider.download_document("S100TEST", 9)

    def test_fetch_downloads_annual_report_csv_without_exposing_archive(self):
        header = "\t".join(
            (
                "要素ID",
                "項目名",
                "コンテキストID",
                "相対年度",
                "連結・個別",
                "期間・時点",
                "ユニットID",
                "単位",
                "値",
            )
        )
        archive_buffer = io.BytesIO()
        with zipfile.ZipFile(archive_buffer, "w") as zipped:
            zipped.writestr(
                "XBRL_TO_CSV/jpcrp030000-asr-test.csv",
                (header + "\n").encode("utf-16"),
            )

        def transport(url: str, timeout: float) -> bytes:
            if "documents.json" in url:
                return json.dumps(
                    {
                        "results": [
                            {
                                "docID": "S100TEST",
                                "secCode": "12340",
                                "docTypeCode": "120",
                                "csvFlag": "1",
                                "periodEnd": "2025-03-31",
                                "submitDateTime": "2025-06-27 09:00",
                            }
                        ]
                    }
                ).encode("utf-8")
            return archive_buffer.getvalue()

        provider = EdinetProvider(api_key="secret", transport=transport)
        snapshot = provider.fetch(ProviderRequest(as_of=date(2025, 6, 27)))

        reports = snapshot.records_for("edinet_annual_reports")
        self.assertEqual(len(reports), 1)
        self.assertEqual(reports[0]["docID"], "S100TEST")
        self.assertEqual(reports[0]["annual_csv_text"], header + "\n")
        self.assertNotIn(archive_buffer.getvalue(), tuple(reports[0].values()))

    def test_historical_priority_and_existing_documents_are_respected(self):
        records = [
            {
                "docID": "S100OLD",
                "secCode": "11110",
                "docTypeCode": "120",
                "csvFlag": "1",
            },
            {
                "docID": "S100TARGET",
                "secCode": "22220",
                "docTypeCode": "130",
                "csvFlag": "1",
            },
            {
                "docID": "S100OTHER",
                "secCode": "33330",
                "docTypeCode": "120",
                "csvFlag": "1",
            },
        ]
        downloaded: list[str] = []

        def transport(url: str, timeout: float) -> bytes:
            if "documents.json" in url:
                return json.dumps({"results": records}).encode("utf-8")
            downloaded.append(url)
            archive_buffer = io.BytesIO()
            with zipfile.ZipFile(archive_buffer, "w") as zipped:
                zipped.writestr(
                    "XBRL_TO_CSV/jpcrp030000-asr-test.csv",
                    "\t".join(
                        (
                            "要素ID",
                            "項目名",
                            "コンテキストID",
                            "相対年度",
                            "連結・個別",
                            "期間・時点",
                            "ユニットID",
                            "単位",
                            "値",
                        )
                    ).encode("utf-16"),
                )
            return archive_buffer.getvalue()

        provider = EdinetProvider(
            api_key="secret",
            transport=transport,
            existing_document_ids=("S100OLD",),
            priority_security_codes=("2222",),
        )
        snapshot = provider.fetch(
            ProviderRequest(
                as_of=date(2025, 11, 6),
                since=date(2025, 6, 27),
                until=date(2025, 6, 27),
            )
        )

        self.assertEqual(
            [item["docID"] for item in snapshot.records_for("edinet_annual_reports")],
            ["S100TARGET"],
        )
        self.assertEqual(len(downloaded), 1)


if __name__ == "__main__":
    unittest.main()
