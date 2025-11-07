import csv
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from dividendos.data.providers.base_provider import (
    ProviderConfigurationError,
    ProviderDataError,
)
from dividendos.data.providers.csv_bundle_provider import CsvBundleProvider
from dividendos.data.providers import ProviderRequest


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "free_data_sources.json"


def write_bundle(directory: Path, *, empty_dataset: str | None = None) -> None:
    configuration = json.loads(CONFIG.read_text(encoding="utf-8"))
    for dataset_id, definition in configuration["datasets"].items():
        path = directory / definition["filename"]
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=definition["required_columns"])
            writer.writeheader()
            if dataset_id != empty_dataset:
                writer.writerow(
                    {
                        column: (
                            "00000"
                            if column == "security_code"
                            else f"{dataset_id}-{column}"
                        )
                        for column in definition["required_columns"]
                    }
                )


class CsvBundleProviderTests(unittest.TestCase):
    def test_complete_bundle_is_deterministic_and_private(self):
        with tempfile.TemporaryDirectory() as temporary:
            bundle = Path(temporary)
            write_bundle(bundle)
            provider = CsvBundleProvider(bundle, CONFIG)

            first = provider.fetch_daily_prices(security_code="00000")
            second = provider.fetch_daily_prices(security_code="00000")

            self.assertEqual(first, second)
            self.assertEqual(len(first), 1)
            self.assertTrue(provider.healthcheck()["private"])
            self.assertEqual(
                provider.healthcheck()["dataset_counts"]["dividends"],
                1,
            )

    def test_header_only_template_is_not_ready(self):
        with tempfile.TemporaryDirectory() as temporary:
            bundle = Path(temporary)
            write_bundle(bundle, empty_dataset="daily_prices")
            provider = CsvBundleProvider(bundle, CONFIG)

            with self.assertRaises(ProviderDataError) as context:
                provider.healthcheck()

            self.assertIn("daily_prices", str(context.exception))

    def test_provider_fetch_converts_empty_dataset_to_warning(self):
        with tempfile.TemporaryDirectory() as temporary:
            bundle = Path(temporary)
            write_bundle(bundle, empty_dataset="daily_prices")
            provider = CsvBundleProvider(bundle, CONFIG)

            snapshot = provider.fetch(
                ProviderRequest(
                    as_of=date(2025, 11, 4),
                    datasets=("daily_prices", "financials"),
                )
            )

            self.assertIn(
                "CSV_DATASET_EMPTY",
                {notice.code for notice in snapshot.notices},
            )
            self.assertEqual(len(snapshot.records_for("financials")), 1)

    def test_missing_required_header_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            bundle = Path(temporary)
            write_bundle(bundle)
            (bundle / "dividends.csv").write_text(
                "security_code\n00000\n",
                encoding="utf-8",
            )
            provider = CsvBundleProvider(bundle, CONFIG)

            with self.assertRaises(ProviderDataError) as context:
                provider.fetch_dividends()

            self.assertIn("missing required columns", str(context.exception))

    def test_configured_filename_cannot_escape_bundle(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = Path(temporary) / "unsafe.json"
            config_path.write_text(
                json.dumps(
                    {
                        "datasets": {
                            "listed_companies": {
                                "filename": "../outside.csv",
                                "required_columns": ["security_code"],
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )

            with self.assertRaises(ProviderConfigurationError):
                CsvBundleProvider(Path(temporary), config_path)


if __name__ == "__main__":
    unittest.main()
