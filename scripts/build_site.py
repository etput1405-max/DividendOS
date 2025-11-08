#!/usr/bin/env python3
"""Build the explicit, license-safe static Pages artifact."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "dist"
PUBLIC_FILES = (
    Path("index.html"),
    Path(".nojekyll"),
    Path("manifest.webmanifest"),
    Path("sw.js"),
    Path("assets"),
    Path("config/app.json"),
    Path("config/scoring.json"),
    Path("data/application-status.json"),
)
FORBIDDEN_PARTS = {"raw", "normalized", "derived", "quarantine", "private", "source"}
FORBIDDEN_SECRET_ASSIGNMENTS = (
    "EDINET_API_KEY=",
    "JQUANTS_API_KEY=",
    "JQUANTS_API_REFRESH_TOKEN=",
)
FORBIDDEN_REMOTE_RUNTIME_MARKERS = (
    'src="http://',
    'src="https://',
    "src='http://",
    "src='https://",
)


def build_site(output: Path = DEFAULT_OUTPUT) -> list[Path]:
    output = output.resolve()
    if output == ROOT or ROOT not in output.parents:
        raise ValueError("Build output must be a child of the repository root")
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    copied: list[Path] = []
    for relative in PUBLIC_FILES:
        source = ROOT / relative
        destination = output / relative
        if source.is_dir():
            shutil.copytree(source, destination)
            copied.extend(path for path in destination.rglob("*") if path.is_file())
        elif source.is_file():
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
            copied.append(destination)
        else:
            raise FileNotFoundError(f"Required public input is missing: {relative}")
    validate_public_artifact(output)
    return copied


def validate_public_artifact(output: Path) -> None:
    for path in output.rglob("*"):
        if not path.is_file():
            continue
        relative_parts = {part.lower() for part in path.relative_to(output).parts}
        forbidden = relative_parts & FORBIDDEN_PARTS
        if forbidden:
            raise ValueError(
                f"Forbidden private/licensed path in public artifact: {path}"
            )
        text = path.read_text(encoding="utf-8", errors="ignore")
        if any(secret in text for secret in FORBIDDEN_SECRET_ASSIGNMENTS):
            raise ValueError(f"Potential credential assignment in artifact: {path}")
        if path.suffix.lower() in {".html", ".js", ".mjs"} and any(
            marker in text for marker in FORBIDDEN_REMOTE_RUNTIME_MARKERS
        ):
            raise ValueError(f"Remote runtime dependency in public artifact: {path}")


def main() -> int:
    files = build_site()
    print(f"Built {len(files)} public files under {DEFAULT_OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
