import json
import unittest
from pathlib import Path

from dividendos.data.validation import validate_instrument, validate_instruments


VALID_UNSUPPORTED = {
    "code": "SAMPLE1",
    "company_name": "Synthetic",
    "instrument_type": "common_stock",
    "sector": "synthetic",
    "industry": "synthetic",
    "scoring_model": "unsupported",
    "model_version": None,
    "supported": False,
    "unsupported_reason": "Fixture has no production model",
}


class CanonicalValidationTests(unittest.TestCase):
    def test_canonical_schema_version_matches_runtime_configuration(self):
        root = Path(__file__).resolve().parents[1]
        schema = json.loads(
            (root / "schemas" / "canonical-dataset.schema.json").read_text(
                encoding="utf-8"
            )
        )
        versions = json.loads(
            (root / "config" / "versions.json").read_text(encoding="utf-8")
        )

        self.assertEqual(
            schema["properties"]["schema_version"]["const"],
            versions["schema_version"],
        )
        for definition in (
            "company",
            "priceHistory",
            "dividendHistory",
            "financialStatement",
            "corporateAction",
        ):
            self.assertIn(definition, schema["$defs"])

    def test_valid_unsupported_instrument_is_explicit(self):
        self.assertEqual(validate_instrument(VALID_UNSUPPORTED), [])

    def test_unsupported_instrument_requires_reason(self):
        record = dict(VALID_UNSUPPORTED, unsupported_reason=None)
        self.assertIn("unsupported instruments require unsupported_reason", validate_instrument(record))

    def test_supported_instrument_requires_model_version(self):
        record = dict(VALID_UNSUPPORTED, supported=True, unsupported_reason=None, scoring_model="general_equity")
        self.assertIn("supported instruments require model_version", validate_instrument(record))

    def test_invalid_records_are_counted_not_hidden(self):
        result = validate_instruments([VALID_UNSUPPORTED, {}])
        self.assertEqual(result["status"], "invalid")
        self.assertEqual(result["valid_count"], 1)
        self.assertEqual(result["invalid_count"], 1)
