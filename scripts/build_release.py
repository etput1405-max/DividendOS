#!/usr/bin/env python3
"""Build a private-data-free Windows release archive."""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASES = ROOT.parent / "releases"
APP_NAME = "DividendOS"
RUNTIME_DIRECTORIES = ("assets", "config", "dividendos")
RUNTIME_FILES = (
    ".nojekyll",
    "AGENTS.md",
    "Book/Volume01_Foundation/INVESTMENT_CONSTITUTION.md",
    "Book/Volume12_History_and_Decisions/ADR/ADR-0010-encrypted-browser-local-investor-workspace.md",
    "Configure-API-Keys.cmd",
    "Install-Automatic-Update.cmd",
    "LICENSE",
    "QUICK_START.txt",
    "README.md",
    "Start-DividendOS.cmd",
    "Update-Data-Now.cmd",
    "configure_api_keys.ps1",
    "index.html",
    "install_automatic_update.ps1",
    "manifest.webmanifest",
    "run_data_update.ps1",
    "start_app.ps1",
    "sw.js",
    "update_data.py",
    "data/application-status.json",
    "docs/DIVIDENDOS_DESIGN_BIBLE.md",
    "docs/DIVIDENDOS_SOFTWARE_ARCHITECTURE_AND_SPECIFICATION.md",
    "docs/operations/FINAL_VALIDATION_2025-11-08.md",
)
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".zip"}
SECRET_ASSIGNMENT = re.compile(
    r"(?:EDINET_API_KEY|JQUANTS_API_KEY|JQUANTS_API_REFRESH_TOKEN)"
    r"\s*=\s*[\"']?([A-Za-z0-9._-]{24,})"
)
REQUIRED = (
    "Start-DividendOS.cmd",
    "start_app.ps1",
    "Configure-API-Keys.cmd",
    "Update-Data-Now.cmd",
    "Install-Automatic-Update.cmd",
    "README.md",
    "index.html",
)


def _excluded(relative: Path) -> bool:
    parts = {part.lower() for part in relative.parts}
    return (
        "__pycache__" in parts
        or relative.suffix.lower() in EXCLUDED_SUFFIXES
    )


def release_files() -> list[Path]:
    files = [ROOT / relative for relative in RUNTIME_FILES]
    for directory in RUNTIME_DIRECTORIES:
        files.extend(
            path
            for path in (ROOT / directory).rglob("*")
            if path.is_file() and not _excluded(path.relative_to(ROOT))
        )
    missing = [name for name in REQUIRED if ROOT / name not in files]
    if missing:
        raise ValueError("Required release files missing: " + ", ".join(missing))
    for path in files:
        if not path.is_file():
            raise ValueError(f"Required runtime file is missing: {path}")
        archive_name = (Path(APP_NAME) / path.relative_to(ROOT)).as_posix()
        if len(archive_name) > 120:
            raise ValueError(
                f"Runtime archive path exceeds portable limit: {archive_name}"
            )
        text = path.read_text(encoding="utf-8", errors="ignore")
        if SECRET_ASSIGNMENT.search(text):
            raise ValueError(f"Potential secret assignment in release: {path}")
    return sorted(set(files), key=lambda path: path.relative_to(ROOT).as_posix())


def build_release() -> tuple[Path, Path, int]:
    app = json.loads((ROOT / "config" / "app.json").read_text(encoding="utf-8"))
    version = app["app_version"]
    RELEASES.mkdir(parents=True, exist_ok=True)
    archive = RELEASES / (
        f"DividendOS-Windows-Portable-v{version}-{date.today().isoformat()}.zip"
    )
    files = release_files()
    with zipfile.ZipFile(
        archive,
        "w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=9,
    ) as output:
        for path in files:
            relative = path.relative_to(ROOT)
            output.write(path, (Path(APP_NAME) / relative).as_posix())
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum = archive.with_suffix(archive.suffix + ".sha256.txt")
    checksum.write_text(f"{digest}  {archive.name}\n", encoding="ascii")
    return archive, checksum, len(files)


def main() -> int:
    archive, checksum, count = build_release()
    print(f"Built {archive} with {count} files")
    print(f"SHA-256 file: {checksum}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
