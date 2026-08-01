import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from dividendos.data.broker_csv_mapper import (
    BrokerCSVMapper,
    BrokerMappingPending,
)
from dividendos.data.providers import BrokerCSVProvider, ProviderRequest


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "broker_csv_mappings.json"


class BrokerCSVMapperTests(unittest.TestCase):
    def test_canonical_profile_preserves_existing_csv_compatibility(self):
        mapper = BrokerCSVMapper(CONFIG)
        records = mapper.map_records(
            profile_id="canonical-v1",
            dataset_id="daily_prices",
            records=[{"security_code": "00000", "close": "100"}],
        )

        self.assertEqual(
            records,
            [{"security_code": "00000", "close": "100"}],
        )

    def test_unverified_broker_profiles_are_registered_but_disabled(self):
        mapper = BrokerCSVMapper(CONFIG)

        for profile_id in (
            "sbi-securities",
            "rakuten-securities",
            "monex-securities",
        ):
            self.assertEqual(mapper.profile_status(profile_id), "requires_sample")
            with self.assertRaises(BrokerMappingPending):
                mapper.map_records(
                    profile_id=profile_id,
                    dataset_id="daily_prices",
                    records=[{"unverified": "value"}],
                )

    def test_verified_configuration_maps_raw_broker_headers_without_manual_edit(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            config = directory / "mappings.json"
            source = directory / "broker.csv"
            config.write_text(
                json.dumps(
                    {
                        "profiles": {
                            "verified-test": {
                                "status": "active",
                                "passthrough": False,
                                "encoding_candidates": ["utf-8-sig"],
                                "datasets": {
                                    "daily_prices": {
                                        "required_fields": [
                                            "security_code",
                                            "date",
                                            "close",
                                        ],
                                        "columns": {
                                            "security_code": ["Code"],
                                            "date": ["PriceDate"],
                                            "close": ["ClosingPrice"],
                                            "currency": ["Currency"],
                                        },
                                    }
                                },
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            source.write_text(
                "Code,PriceDate,ClosingPrice,Currency\n"
                "00000,2025-11-04,100,JPY\n",
                encoding="utf-8",
            )
            provider = BrokerCSVProvider(
                profile_id="verified-test",
                dataset_id="daily_prices",
                path=source,
                mapping_config_path=config,
            )

            snapshot = provider.fetch(
                ProviderRequest(
                    as_of=date(2025, 11, 4),
                    datasets=("daily_prices",),
                )
            )

            self.assertEqual(
                snapshot.records_for("daily_prices")[0]["security_code"],
                "00000",
            )
            self.assertEqual(
                snapshot.records_for("daily_prices")[0]["close"],
                "100",
            )


if __name__ == "__main__":
    unittest.main()
