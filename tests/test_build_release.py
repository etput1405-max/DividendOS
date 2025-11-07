import tempfile
import unittest
from pathlib import Path

from scripts.build_release import ROOT, _excluded, release_files


class BuildReleaseTests(unittest.TestCase):
    def test_private_and_generated_paths_are_excluded(self):
        self.assertTrue(_excluded(Path("tests/__pycache__/test.pyc")))

    def test_required_launcher_and_update_files_are_included(self):
        relative = {path.relative_to(ROOT).as_posix() for path in release_files()}
        self.assertIn("Start-DividendOS.cmd", relative)
        self.assertIn("Update-Data-Now.cmd", relative)
        self.assertIn("Install-Automatic-Update.cmd", relative)
        self.assertNotIn("data/private/read-model/app.json", relative)
        self.assertNotIn("Book/OPEN_QUESTIONS.md", relative)
        self.assertNotIn("tests/windows/test_start_app.ps1", relative)
        self.assertLessEqual(
            max(len(f"DividendOS/{path}") for path in relative),
            120,
        )


if __name__ == "__main__":
    unittest.main()
