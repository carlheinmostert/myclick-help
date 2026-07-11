#!/usr/bin/env python3
"""Vendor built Help shell + pack into a myClick web/ deploy root as web/help/."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "web_root",
        type=Path,
        help="Path to myClick web/ directory (deploy root for myclick-web)",
    )
    args = ap.parse_args()
    web_root = args.web_root.resolve()
    if not web_root.is_dir():
        print(f"error: not a directory: {web_root}", file=sys.stderr)
        return 1
    if not (web_root / "vercel.json").exists():
        print(f"error: {web_root} does not look like myClick web/ (no vercel.json)", file=sys.stderr)
        return 1

    subprocess.check_call([sys.executable, str(ROOT / "scripts" / "validate_corpus.py")])
    subprocess.check_call([sys.executable, str(ROOT / "scripts" / "build_pack.py")])

    dest = web_root / "help"
    dest.mkdir(parents=True, exist_ok=True)
    pack_dest = dest / "pack"
    pack_dest.mkdir(exist_ok=True)

    web_src = ROOT / "web"
    for name in (
        "index.html",
        "hub.html",
        "atom.html",
        "article.html",
        "app.js",
        "review-core.js",
        "review.js",
        "help-theme.css",
    ):
        src = web_src / name
        if not src.exists():
            print(f"error: missing {src}", file=sys.stderr)
            return 1
        shutil.copy2(src, dest / name)

    api_dest = web_root / "api"
    api_dest.mkdir(exist_ok=True)
    server_dest = web_root / ".help-review-server"
    server_dest.mkdir(exist_ok=True)
    review_api = ROOT / "review-api"
    shutil.copy2(review_api / "help-review.js", api_dest / "help-review.js")
    shutil.copy2(
        ROOT / ".help-review-server" / "review_store.js",
        server_dest / "review_store.js",
    )
    shutil.copy2(
        ROOT / ".help-review-server" / "review_workflow.js",
        server_dest / "review_workflow.js",
    )
    stale_api_helper = api_dest / "review_store.js"
    if stale_api_helper.exists():
        stale_api_helper.unlink()

    pack_src = ROOT / "dist" / "pack"
    for f in pack_src.iterdir():
        if f.is_file():
            shutil.copy2(f, pack_dest / f.name)

    n = sum(1 for _ in dest.rglob("*") if _.is_file())
    print(f"Synced Help → {dest} ({n} files). Commit in the myClick worktree and deploy myclick-web.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
