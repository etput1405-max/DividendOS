import tempfile
import unittest
from pathlib import Path

from scripts.build_site import build_site, validate_public_artifact


class BuildSiteTests(unittest.TestCase):
    def test_public_artifact_uses_allowlist(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(dir=root) as directory:
            output = Path(directory) / "dist"
            build_site(output)
            self.assertTrue((output / "index.html").exists())
            self.assertTrue((output / "manifest.webmanifest").exists())
            self.assertTrue((output / "sw.js").exists())
            self.assertTrue((output / "config" / "app.json").exists())
            self.assertTrue(
                (output / "assets" / "js" / "infrastructure" / "vault.mjs").exists()
            )
            self.assertTrue((output / "data" / "application-status.json").exists())
            self.assertFalse((output / "data" / "companies.json").exists())
            self.assertFalse((output / "data" / "source").exists())
            self.assertFalse((output / "Book").exists())
            self.assertFalse((output / "tests").exists())
            self.assertFalse((output / "PROJECT_COMPLETION_STATE.md").exists())
            self.assertFalse((output / "config" / "free_data_sources.json").exists())
            self.assertFalse((output / "config" / "broker_csv_mappings.json").exists())
            self.assertFalse((output / "data" / "private").exists())

    def test_public_artifact_rejects_edinet_secret_assignment(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / "unsafe.txt").write_text(
                "EDINET_API_KEY=do-not-publish",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                validate_public_artifact(output)

    def test_public_artifact_rejects_remote_runtime_script(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / "unsafe.html").write_text(
                '<script src="https://example.invalid/app.js"></script>',
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                validate_public_artifact(output)
