import unittest
from datetime import date

from dividendos.data.text_repair import (
    repair_legacy_canonical_text,
    repair_legacy_utf8_text,
)
from dividendos.domain import CanonicalDataset, Company, SourceReference


class LegacyTextRepairTests(unittest.TestCase):
    def test_known_transport_mojibake_is_repaired(self):
        self.assertEqual(
            repair_legacy_utf8_text("ã¢ã¤ããã¼"),
            "アイデミー",
        )
        self.assertEqual(
            repair_legacy_utf8_text("æå ±ï½¥éä¿¡æ¥­"),
            "情報･通信業",
        )

    def test_valid_text_is_unchanged(self):
        self.assertEqual(repair_legacy_utf8_text("情報･通信業"), "情報･通信業")
        self.assertEqual(repair_legacy_utf8_text("Prime"), "Prime")

    def test_canonical_repair_does_not_mutate_input(self):
        company = Company(
            "5577",
            "5577",
            "ã¢ã¤ããã¼",
            date(2025, 11, 5),
            SourceReference("jquants", "master:test"),
            market="ã°ã­ã¼ã¹",
            sector="æå ±ï½¥éä¿¡æ¥­",
        )
        original = CanonicalDataset(companies=(company,))

        repaired = repair_legacy_canonical_text(original)

        self.assertEqual(original.companies[0].name, "ã¢ã¤ããã¼")
        self.assertEqual(repaired.companies[0].name, "アイデミー")
        self.assertEqual(repaired.companies[0].sector, "情報･通信業")


if __name__ == "__main__":
    unittest.main()
