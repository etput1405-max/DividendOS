import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from dividendos.update_cli import (
    ROOT,
    _automatic_backfill_window,
    _load_update_config,
)


class UpdateCliBackfillTests(unittest.TestCase):
    def setUp(self):
        self.config = _load_update_config(ROOT / "config" / "data_update.json")
        self.canonical_path = ROOT / "data" / "private" / "normalized" / "test.json"

    def test_empty_store_requests_only_one_bounded_chunk(self):
        as_of = date(2025, 11, 6)
        with patch("dividendos.update_cli.load_canonical_store", return_value=None):
            since, until = _automatic_backfill_window(
                as_of,
                self.canonical_path,
                self.config,
            )

        self.assertEqual(until, date(2025, 8, 14))
        self.assertEqual(
            (until - since).days + 1,
            self.config["backfill_chunk_days"],
        )

    def test_existing_store_moves_one_chunk_back_without_changing_as_of(self):
        as_of = date(2025, 11, 6)
        existing = SimpleNamespace(
            price_histories=(
                SimpleNamespace(
                    points=(
                        SimpleNamespace(date=date(2025, 8, 6)),
                        SimpleNamespace(date=date(2025, 11, 5)),
                    )
                ),
            ),
            financial_statements=(),
        )
        with patch(
            "dividendos.update_cli.load_canonical_store",
            return_value=existing,
        ):
            since, until = _automatic_backfill_window(
                as_of,
                self.canonical_path,
                self.config,
            )

        self.assertEqual(until, date(2025, 8, 5))
        self.assertEqual(
            (until - since).days + 1,
            self.config["backfill_chunk_days"],
        )

    def test_ready_store_uses_normal_differential_update(self):
        self.config["history_bootstrap_target_companies"] = 1
        points = tuple(
            SimpleNamespace(date=date(2024, 1, 1))
            for _ in range(self.config["minimum_price_observations"])
        )
        statements = tuple(
            SimpleNamespace(
                company_id="1234",
                period_type="FY",
                period_end=date(year, 3, 31),
            )
            for year in range(
                2020,
                2020 + self.config["minimum_fiscal_year_periods"],
            )
        )
        existing = SimpleNamespace(
            price_histories=(SimpleNamespace(points=points),),
            financial_statements=statements,
        )
        with patch(
            "dividendos.update_cli.load_canonical_store",
            return_value=existing,
        ):
            window = _automatic_backfill_window(
                date(2025, 11, 6),
                self.canonical_path,
                self.config,
            )

        self.assertEqual(window, (None, None))


if __name__ == "__main__":
    unittest.main()
