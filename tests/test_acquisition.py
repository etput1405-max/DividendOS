import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from dividendos.data.acquisition import acquire_document_list
from dividendos.data.providers.base_provider import ProviderDataError
from dividendos.data.provenance import verify_envelope
from dividendos.cli import _validated_private_output


ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ROOT / "config" / "versions.json"


class FakeFilingProvider:
    provider_id = "fake-filing"

    def fetch_document_list(self, filing_date):
        return [{"docID": "S100TEST", "submitDateTime": filing_date.isoformat()}]


class AcquisitionTests(unittest.TestCase):
    def test_cli_rejects_raw_output_outside_private_data(self):
        with self.assertRaises(ValueError):
            _validated_private_output(ROOT / "data" / "public-raw.json")

        accepted = _validated_private_output(
            ROOT / "data" / "private" / "raw" / "accepted.json"
        )
        self.assertIn("private", accepted.parts)

    def test_document_list_is_written_with_verified_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "document-list.json"
            result = acquire_document_list(
                provider=FakeFilingProvider(),
                filing_date=date(2025, 11, 4),
                output_path=output,
                versions_path=VERSIONS,
                build_id="test-build",
                retrieved_at="2025-11-04T00:00:00+00:00",
            )
            envelope = json.loads(output.read_text(encoding="utf-8"))

            self.assertTrue(verify_envelope(envelope))
            self.assertEqual(result["record_count"], 1)
            self.assertEqual(envelope["provider"], "fake-filing")
            self.assertEqual(envelope["source_as_of"], "2025-11-04")

    def test_raw_acquisition_does_not_overwrite_existing_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "document-list.json"
            output.write_text('{"existing": true}', encoding="utf-8")

            with self.assertRaises(ProviderDataError):
                acquire_document_list(
                    provider=FakeFilingProvider(),
                    filing_date=date(2025, 11, 4),
                    output_path=output,
                    versions_path=VERSIONS,
                    build_id="test-build",
                )

            self.assertEqual(
                json.loads(output.read_text(encoding="utf-8")),
                {"existing": True},
            )


if __name__ == "__main__":
    unittest.main()
