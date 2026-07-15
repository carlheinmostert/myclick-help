#!/usr/bin/env python3
"""Stamp content-hash cache-busting query strings onto shell asset references.

Rewrites `src="app.js"` / `href="help-theme.css"` (and the review scripts) in
every web/*.html to `...?v=<short-sha>` derived from the asset's own bytes, so a
browser refetches the shell whenever an asset's content changes instead of
serving a stale cached copy after a deploy. Idempotent: an unchanged asset yields
the same hash and produces no diff.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
ASSETS = ["app.js", "help-theme.css", "review-core.js", "review.js"]


def _short_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def stamp_web() -> list[str]:
    """Stamp/refresh ?v= on shell asset refs in web/*.html. Returns changed filenames."""
    hashes = {a: _short_hash(WEB / a) for a in ASSETS if (WEB / a).is_file()}
    changed: list[str] = []
    for html in sorted(WEB.glob("*.html")):
        text = html.read_text(encoding="utf-8")
        new = text
        for asset, h in hashes.items():
            pattern = re.compile(
                r'((?:src|href)=")' + re.escape(asset) + r'(?:\?v=[0-9a-f]+)?(")'
            )
            new = pattern.sub(r"\g<1>" + asset + "?v=" + h + r"\g<2>", new)
        if new != text:
            html.write_text(new, encoding="utf-8")
            changed.append(html.name)
    return changed


if __name__ == "__main__":
    done = stamp_web()
    print("stamped: " + (", ".join(done) if done else "no changes"))
