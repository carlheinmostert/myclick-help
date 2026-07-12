"""Write Help build identity for local serve and pack builds."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
MANIFEST = ROOT / "manifest.yaml"
VERSION_RE = re.compile(r'^version:\s*"([^"]+)"\s*$', re.M)


def git_short_sha() -> str:
    result = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
        check=False,
        text=True,
        capture_output=True,
    )
    sha = (result.stdout or "").strip()
    if result.returncode == 0 and sha:
        return sha
    return "unknown"


def pack_version() -> str:
    text = MANIFEST.read_text(encoding="utf-8")
    match = VERSION_RE.search(text)
    return match.group(1) if match else "0.0.0"


def build_id() -> str:
    return f"{pack_version()}+{git_short_sha()}"


def write_build_id_files() -> str:
    """Write web/build-id.txt and web/build-id.js; return the bare id."""
    bid = build_id()
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / "build-id.txt").write_text(bid + "\n", encoding="utf-8")
    (WEB / "build-id.js").write_text(
        f'window.__HELP_BUILD__ = "{bid}";\n',
        encoding="utf-8",
    )
    return bid
