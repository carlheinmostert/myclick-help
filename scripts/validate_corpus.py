#!/usr/bin/env python3
"""Validate myClick Help corpus. Fail loud on contract violations."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from help_yaml import safe_load  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ATOMS = ROOT / "atoms"
HUBS = ROOT / "hubs"
ARTICLES = ROOT / "articles"
DIAGRAMS = ROOT / "assets" / "diagrams"
MANIFEST = ROOT / "manifest.yaml"

FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.DOTALL)


def die(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def parse_md(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    m = FRONTMATTER_RE.match(text)
    if not m:
        die(f"{path.relative_to(ROOT)}: missing YAML frontmatter")
    meta = safe_load(m.group(1))
    if not isinstance(meta, dict):
        die(f"{path.relative_to(ROOT)}: frontmatter is not a mapping")
    body = m.group(2).strip()
    if not body:
        die(f"{path.relative_to(ROOT)}: empty body")
    return meta, body


def load_manifest() -> dict:
    data = safe_load(MANIFEST.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        die("manifest.yaml invalid")
    return data


def as_list(val) -> list:
    if val is None:
        return []
    if isinstance(val, list):
        return val
    return [val]


def main() -> None:
    errors: list[str] = []

    def err(msg: str) -> None:
        errors.append(msg)

    if not MANIFEST.exists():
        die("manifest.yaml missing")

    manifest = load_manifest()
    hub_ids = {h["id"] if isinstance(h, dict) else h for h in manifest.get("hubs", [])}
    roles = set(manifest.get("roles", []))
    screens = set(manifest.get("screens", []))

    if not hub_ids:
        die("manifest hubs empty")
    if not roles or not screens:
        die("manifest roles/screens empty")

    atom_files = sorted(ATOMS.glob("*.md"))
    if not atom_files:
        die("no atoms found")

    atoms: dict[str, dict] = {}
    for path in atom_files:
        meta, body = parse_md(path)
        aid = meta.get("id")
        if not aid:
            err(f"{path.name}: missing id")
            continue
        if aid != path.stem:
            err(f"{path.name}: id {aid!r} != filename stem")
        if aid in atoms:
            err(f"duplicate atom id: {aid}")
        if not meta.get("title"):
            err(f"{aid}: missing title")
        if not meta.get("summary"):
            err(f"{aid}: missing summary")
        for h in as_list(meta.get("hubs")):
            if h not in hub_ids:
                err(f"{aid}: unknown hub {h!r}")
        for s in as_list(meta.get("screens")):
            if s not in screens:
                err(f"{aid}: unknown screen {s!r}")
        for r in as_list(meta.get("roles")):
            if r not in roles:
                err(f"{aid}: unknown role {r!r}")
        if not as_list(meta.get("intents")):
            err(f"{aid}: intents required")
        diagram = meta.get("diagram")
        if diagram:
            svg = DIAGRAMS / f"{diagram}.svg"
            hot = DIAGRAMS / f"{diagram}.hotspots.yaml"
            if not svg.exists():
                err(f"{aid}: diagram svg missing: {svg.name}")
            else:
                svg_text = svg.read_text(encoding="utf-8")
                if "aria-label=" not in svg_text and "<title" not in svg_text:
                    err(f"{svg.name}: diagram missing aria-label or <title>")
            if not hot.exists():
                err(f"{aid}: diagram hotspots missing: {hot.name}")
        atoms[aid] = meta

    # Hubs
    hub_files = sorted(HUBS.glob("*.md"))
    if len(hub_files) != len(hub_ids):
        err(f"expected {len(hub_ids)} hub files, found {len(hub_files)}")
    for path in hub_files:
        meta, body = parse_md(path)
        hid = meta.get("id") or path.stem
        if hid not in hub_ids:
            err(f"hub file {path.name}: unknown hub id {hid!r}")
        # Ordered atom ids as markdown list
        listed = re.findall(r"^- ([a-z0-9-]+)\s*$", body, re.M)
        if not listed:
            err(f"hub {hid}: no atom id list")
        for aid in listed:
            if aid not in atoms:
                err(f"hub {hid}: unknown atom {aid!r}")

    # Articles
    for path in sorted(ARTICLES.glob("*.md")):
        meta, _body = parse_md(path)
        for aid in as_list(meta.get("atoms")):
            if aid not in atoms:
                err(f"article {path.stem}: unknown atom {aid!r}")
        for h in as_list(meta.get("hubs")):
            if h not in hub_ids:
                err(f"article {path.stem}: unknown hub {h!r}")
        for r in as_list(meta.get("roles")):
            if r not in roles:
                err(f"article {path.stem}: unknown role {r!r}")

    # Glossary
    glossary_path = ROOT / "glossary.yaml"
    if glossary_path.exists():
        try:
            from glossary import load_glossary  # noqa: WPS433

            g_terms = load_glossary(glossary_path)
        except Exception as e:  # noqa: BLE001 — surface as validation error
            err(f"glossary.yaml: {e}")
            g_terms = []
        seen_gids: set[str] = set()
        for t in g_terms:
            gid = t["id"]
            if gid in seen_gids:
                err(f"glossary: duplicate id {gid!r}")
            seen_gids.add(gid)
            aid = t.get("atomId")
            if aid and aid not in atoms:
                err(f"glossary {gid}: unknown atomId {aid!r}")
            art = t.get("articleId")
            if art:
                art_path = ARTICLES / f"{art}.md"
                if not art_path.exists():
                    err(f"glossary {gid}: unknown articleId {art!r}")
    else:
        err("glossary.yaml missing")

    # Hotspot atom refs
    for hot_path in sorted(DIAGRAMS.glob("*.hotspots.yaml")):
        data = safe_load(hot_path.read_text(encoding="utf-8")) or {}
        if not isinstance(data, dict):
            err(f"{hot_path.name}: hotspots root must be a mapping")
            continue
        alt = data.get("alt")
        if not alt:
            err(f"{hot_path.name}: missing alt")
        hotspots = data.get("hotspots") or data.get("regions") or []
        for hs in hotspots:
            if not isinstance(hs, dict):
                err(f"{hot_path.name}: hotspot not a mapping")
                continue
            aid = hs.get("atomId") or hs.get("atom")
            if not aid:
                err(f"{hot_path.name}: hotspot missing atomId")
            elif aid not in atoms:
                err(f"{hot_path.name}: hotspot unknown atom {aid!r}")
        svg = DIAGRAMS / (hot_path.name.replace(".hotspots.yaml", ".svg"))
        if not svg.exists():
            err(f"{hot_path.name}: companion svg missing")

    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        print(f"\n{len(errors)} validation error(s)", file=sys.stderr)
        raise SystemExit(1)

    print(f"OK: {len(atoms)} atoms, {len(hub_files)} hubs, manifest v{manifest.get('version')}")


if __name__ == "__main__":
    main()
