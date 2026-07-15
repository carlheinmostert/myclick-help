"""Write Help build identity for local serve and pack builds."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
MANIFEST = ROOT / "manifest.yaml"
VERSION_RE = re.compile(r'^version:\s*"([^"]+)"\s*$', re.M)
CACHE_BUST_ASSETS = (
    "help-theme.css",
    "app.js",
    "review-core.js",
    "review.js",
    "build-id.js",
)
LABEL_RE = re.compile(
    r'<div\s+id="help-build-label"[^>]*>.*?</div>',
    re.IGNORECASE | re.DOTALL,
)
BODY_RE = re.compile(r"(<body[^>]*>)", re.IGNORECASE)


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


def read_build_id_file() -> str:
    """Return the on-disk build id, or compute one if the file is missing."""
    path = WEB / "build-id.txt"
    if path.is_file():
        value = path.read_text(encoding="utf-8").strip()
        if value:
            return value
    return build_id()


def build_label_html(bid: str) -> str:
    return (
        '<div id="help-build-label" class="help-build-label" aria-hidden="true">'
        f"Help build · {bid}"
        "</div>"
    )


def stamp_help_html(html: str, bid: str) -> str:
    """Inline the build label and fingerprint local JS/CSS for cache busting."""
    fingerprint = quote(bid, safe="")
    stamped = html
    for name in CACHE_BUST_ASSETS:
        stamped = re.sub(
            rf"""((?:href|src)=["']){re.escape(name)}(?:\?[^"']*)?(["'])""",
            rf"\1{name}?v={fingerprint}\2",
            stamped,
        )
    label = build_label_html(bid)
    if LABEL_RE.search(stamped):
        stamped = LABEL_RE.sub(label, stamped, count=1)
    else:
        stamped = BODY_RE.sub(rf"\1\n  {label}", stamped, count=1)
    # First-paint identity without waiting on a second script fetch.
    inline = f'<script>window.__HELP_BUILD__="{bid}";</script>'
    stamped = re.sub(
        r"""<script\s+src=["']build-id\.js(?:\?[^"']*)?["']\s*>\s*</script>""",
        inline + "\n  " + rf'<script src="build-id.js?v={fingerprint}"></script>',
        stamped,
        count=1,
        flags=re.IGNORECASE,
    )
    return stamped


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
