import json
import tempfile
import unittest
from pathlib import Path

from dividendos.data.provenance import (
    atomic_write_json,
    build_envelope,
    checksum,
    verify_envelope,
)


class ProvenanceTests(unittest.TestCase):
    def test_checksum_is_deterministic_for_key_order(self):
        self.assertEqual(checksum({"a": 1, "b": 2}), checksum({"b": 2, "a": 1}))

    def test_envelope_records_required_versions_and_verifies(self):
        envelope = build_envelope(
            provider="fixture",
            source_as_of="2025-01-01",
            records=[{"code": "SAMPLE1"}],
            schema_version="0.1.0",
            rule_version="unapproved",
            config_version="0.1.0",
            build_id="test-build",
            retrieved_at="2025-01-01T00:00:00+00:00",
        )
        self.assertTrue(verify_envelope(envelope))
        self.assertEqual(envelope["data_quality_status"], "unvalidated")

    def test_tampered_envelope_fails_checksum(self):
        envelope = build_envelope(
            provider="fixture",
            source_as_of="2025-01-01",
            records=[{"code": "SAMPLE1"}],
            schema_version="0.1.0",
            rule_version="unapproved",
            config_version="0.1.0",
            build_id="test-build",
            retrieved_at="2025-01-01T00:00:00+00:00",
        )
        envelope["records"][0]["code"] = "CHANGED"
        self.assertFalse(verify_envelope(envelope))

    def test_atomic_write_produces_valid_json_without_temp_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "raw" / "snapshot.json"
            atomic_write_json(path, {"safe": True})
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"safe": True})
            self.assertEqual(list(path.parent.glob("*.tmp")), [])
