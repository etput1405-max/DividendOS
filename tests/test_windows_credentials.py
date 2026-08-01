from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "nt", "Windows DPAPI integration test")
class WindowsCredentialIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.powershell = shutil.which("powershell.exe")
        if not self.powershell:
            self.skipTest("Windows PowerShell 5.1 is unavailable")

    def _protect(self, path: Path, value: str) -> None:
        escaped_path = str(path).replace("'", "''")
        command = (
            f"$s=ConvertTo-SecureString '{value}' -AsPlainText -Force;"
            f"ConvertFrom-SecureString $s | Set-Content -LiteralPath "
            f"'{escaped_path}' -Encoding ASCII"
        )
        result = subprocess.run(
            [self.powershell, "-NoProfile", "-Command", command],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            self.skipTest(
                "Windows DPAPI user profile is unavailable in this process"
            )

    def test_protected_keys_are_detected_and_loaded_for_update_child(self) -> None:
        with tempfile.TemporaryDirectory(prefix="dividendos-credentials-") as raw:
            root = Path(raw)
            shutil.copy2(ROOT / "configure_api_keys.ps1", root)
            shutil.copy2(ROOT / "run_data_update.ps1", root)
            secret_root = root / "data" / "private" / "secrets"
            secret_root.mkdir(parents=True)
            self._protect(secret_root / "jquants_api_key.dpapi", "test-jquants")
            self._protect(secret_root / "edinet_api_key.dpapi", "test-edinet")

            status = subprocess.run(
                [
                    self.powershell,
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(root / "configure_api_keys.ps1"),
                    "-Mode",
                    "Status",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(status.stdout.count("Configured"), 2)
            self.assertNotIn("test-jquants", status.stdout + status.stderr)
            self.assertNotIn("test-edinet", status.stdout + status.stderr)

            observed = root / "observed.txt"
            (root / "update_data.py").write_text(
                "import os\n"
                "from pathlib import Path\n"
                f"Path({str(observed)!r}).write_text("
                "str(bool(os.environ.get('JQUANTS_API_KEY'))) + ',' + "
                "str(bool(os.environ.get('EDINET_API_KEY'))), encoding='ascii')\n",
                encoding="utf-8",
            )
            update = subprocess.run(
                [
                    self.powershell,
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(root / "run_data_update.ps1"),
                    "-SkipNetworkProviders",
                ],
                cwd=root,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(update.returncode, 0, update.stdout + update.stderr)
            self.assertEqual(observed.read_text(encoding="ascii"), "True,True")
            self.assertNotIn("test-jquants", update.stdout + update.stderr)
            self.assertNotIn("test-edinet", update.stdout + update.stderr)


if __name__ == "__main__":
    unittest.main()
