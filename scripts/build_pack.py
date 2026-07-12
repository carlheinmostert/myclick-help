#!/usr/bin/env python3
"""Build versioned Help content pack into dist/pack/."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from concept_icons import icon_assets_for_pack, load_concept_icons  # noqa: E402
from glossary import apply_glossary, glossary_for_pack, load_glossary  # noqa: E402
from help_yaml import safe_load  # noqa: E402
from review_blocks import assign_blocks, content_hash, load_registry, save_registry  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ATOMS = ROOT / "atoms"
HUBS = ROOT / "hubs"
ARTICLES = ROOT / "articles"
DIAGRAMS = ROOT / "assets" / "diagrams"
MANIFEST = ROOT / "manifest.yaml"
OUT = ROOT / "dist" / "pack"

FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.DOTALL)


def die(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def parse_md(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    m = FRONTMATTER_RE.match(text)
    if not m:
        die(f"bad frontmatter: {path}")
    meta = safe_load(m.group(1))
    if not isinstance(meta, dict):
        die(f"bad frontmatter mapping: {path}")
    return meta, m.group(2).strip()


def md_to_html(md: str) -> str:
    """Tiny markdown subset → semantic HTML (stdlib only)."""
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    in_ul = False
    in_ol = False
    in_table = False
    table_rows: list[list[str]] = []

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    def flush_table() -> None:
        nonlocal in_table, table_rows
        if not table_rows:
            in_table = False
            return
        out.append('<table class="help-table">')
        for ri, row in enumerate(table_rows):
            tag = "th" if ri == 0 else "td"
            # skip markdown separator row
            if ri == 1 and all(re.fullmatch(r":?-+:?", c.strip()) for c in row):
                continue
            out.append("<tr>" + "".join(f"<{tag}>{inline(c.strip())}</{tag}>" for c in row) + "</tr>")
        out.append("</table>")
        table_rows = []
        in_table = False

    def inline(s: str) -> str:
        s = escape(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
        return s

    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("|") and line.strip().endswith("|"):
            close_lists()
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            table_rows.append(cells)
            in_table = True
            i += 1
            continue
        if in_table:
            flush_table()

        if not line.strip():
            close_lists()
            i += 1
            continue

        diagram_m = re.fullmatch(r"\{\{diagram:([a-z0-9-]+)\}\}", line.strip())
        if diagram_m:
            close_lists()
            diagram_id = diagram_m.group(1)
            out.append(
                f'<div class="help-diagram-mount" data-diagram-id="{escape(diagram_id)}"></div>'
            )
            i += 1
            continue

        hm = re.match(r"^(#{1,3})\s+(.*)$", line)
        if hm:
            close_lists()
            level = len(hm.group(1))
            out.append(f"<h{level}>{inline(hm.group(2))}</h{level}>")
            i += 1
            continue

        if re.match(r"^[-*]\s+", line):
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            item = re.sub(r"^[-*]\s+", "", line)
            out.append(f"<li>{inline(item)}</li>")
            i += 1
            continue

        if re.match(r"^\d+\.\s+", line):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            item = re.sub(r"^\d+\.\s+", "", line)
            out.append(f"<li>{inline(item)}</li>")
            i += 1
            continue

        close_lists()
        # paragraph: gather until blank
        buf = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(
            r"^(#{1,3}\s+|[-*]\s+|\d+\.\s+|\|)", lines[i]
        ):
            buf.append(lines[i])
            i += 1
        out.append(f"<p>{inline(' '.join(x.strip() for x in buf))}</p>")

    close_lists()
    if in_table:
        flush_table()
    return "\n".join(out)


def as_list(val) -> list:
    if val is None:
        return []
    if isinstance(val, list):
        return val
    return [val]


def main() -> None:
    # Validate first
    import subprocess

    rc = subprocess.call([sys.executable, str(ROOT / "scripts" / "validate_corpus.py")])
    if rc != 0:
        die("validation failed; refusing to build")

    manifest = safe_load(MANIFEST.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        die("bad manifest")
    version = str(manifest.get("version", "0.0.0"))

    try:
        glossary_terms = load_glossary()
        concept_icons = load_concept_icons()
        icon_assets = icon_assets_for_pack(concept_icons)
        block_registry = load_registry()
    except ValueError as e:
        die(str(e))

    atoms_out = []
    for path in sorted(ATOMS.glob("*.md")):
        meta, body = parse_md(path)
        diagram_ids = as_list(meta.get("diagrams") or meta.get("diagram"))
        body_html, blocks = assign_blocks(
            f"atom:{meta['id']}",
            apply_glossary(md_to_html(body), glossary_terms),
            block_registry,
        )
        atoms_out.append(
            {
                "id": meta["id"],
                "title": meta["title"],
                "hubs": as_list(meta.get("hubs")),
                "screens": as_list(meta.get("screens")),
                "roles": as_list(meta.get("roles")),
                "intents": as_list(meta.get("intents")),
                "summary": meta.get("summary", ""),
                # `diagram` remains as the first item for older pack consumers.
                "diagram": diagram_ids[0] if diagram_ids else None,
                "diagrams": diagram_ids,
                "bodyMarkdown": body,
                "bodyHtml": body_html,
                "contentHash": content_hash(body),
                "blocks": [
                    {"id": b["id"], "tag": b["tag"], "contentHash": b["contentHash"]}
                    for b in blocks
                ],
            }
        )

    hubs_out = []
    for path in sorted(HUBS.glob("*.md")):
        meta, body = parse_md(path)
        atom_ids = re.findall(r"^- ([a-z0-9-]+)\s*$", body, re.M)
        # intro = body before ## Topics
        intro = body.split("## Topics")[0].strip()
        intro_html, blocks = assign_blocks(
            f"hub:{meta.get('id') or path.stem}",
            apply_glossary(md_to_html(intro), glossary_terms),
            block_registry,
        )
        hubs_out.append(
            {
                "id": meta.get("id") or path.stem,
                "title": meta.get("title") or path.stem,
                "introMarkdown": intro,
                "introHtml": intro_html,
                "contentHash": content_hash(intro + "\n" + "\n".join(atom_ids)),
                "blocks": [
                    {"id": b["id"], "tag": b["tag"], "contentHash": b["contentHash"]}
                    for b in blocks
                ],
                "atomIds": atom_ids,
            }
        )
    # Sort hubs by manifest order
    order = {
        (h["id"] if isinstance(h, dict) else h): i
        for i, h in enumerate(manifest.get("hubs", []))
    }
    hubs_out.sort(key=lambda h: order.get(h["id"], 999))

    articles_out = []
    for path in sorted(ARTICLES.glob("*.md")):
        meta, body = parse_md(path)
        body_html, blocks = assign_blocks(
            f"article:{meta.get('id') or path.stem}",
            apply_glossary(md_to_html(body), glossary_terms),
            block_registry,
        )
        articles_out.append(
            {
                "id": meta.get("id") or path.stem,
                "title": meta.get("title") or path.stem,
                "summary": meta.get("summary", ""),
                "hubs": as_list(meta.get("hubs")),
                "roles": as_list(meta.get("roles")),
                "atomIds": as_list(meta.get("atoms")),
                "bodyMarkdown": body,
                "bodyHtml": body_html,
                "contentHash": content_hash(body),
                "blocks": [
                    {"id": b["id"], "tag": b["tag"], "contentHash": b["contentHash"]}
                    for b in blocks
                ],
            }
        )

    diagrams_out = []
    for svg_path in sorted(DIAGRAMS.glob("*.svg")):
        if svg_path.name == "kit.svg":
            continue
        hot_path = DIAGRAMS / f"{svg_path.stem}.hotspots.yaml"
        hotspots = []
        alt = ""
        if hot_path.exists():
            hot = safe_load(hot_path.read_text(encoding="utf-8")) or {}
            if not isinstance(hot, dict):
                die(f"bad hotspots: {hot_path.name}")
            alt = hot.get("alt", "")
            hotspots = hot.get("hotspots") or hot.get("regions") or []
        diagrams_out.append(
            {
                "id": svg_path.stem,
                "alt": alt,
                "svg": svg_path.read_text(encoding="utf-8"),
                "reviewBlockId": "b-" + content_hash("diagram:" + svg_path.stem)[:12],
                "contentHash": content_hash(svg_path.read_text(encoding="utf-8")),
                "hotspots": hotspots,
            }
        )

    pack = {
        "schemaVersion": 2,
        "version": version,
        "name": manifest.get("name", "myclick-help"),
        "title": manifest.get("title", "myClick Help"),
        "manifest": {
            "hubs": manifest.get("hubs"),
            "roles": manifest.get("roles"),
            "screens": manifest.get("screens"),
            "publish": manifest.get("publish"),
            "isolation": manifest.get("isolation"),
        },
        "glossary": glossary_for_pack(glossary_terms),
        "conceptIcons": [
            {
                **icon,
                "reviewBlockId": "b-" + content_hash("concept-icon:" + icon["id"])[:12],
                "contentHash": content_hash(json.dumps(icon, sort_keys=True)),
            }
            for icon in concept_icons
        ],
        "iconAssets": icon_assets,
        "atoms": atoms_out,
        "hubs": hubs_out,
        "articles": articles_out,
        "diagrams": diagrams_out,
    }
    save_registry(block_registry)

    OUT.mkdir(parents=True, exist_ok=True)
    pack_name = f"pack-v{version}.json"
    pack_path = OUT / pack_name
    payload = json.dumps(pack, ensure_ascii=False, indent=2) + "\n"
    pack_path.write_text(payload, encoding="utf-8")
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()

    latest = {
        "version": version,
        "url": pack_name,
        "sha256": digest,
        "atomCount": len(atoms_out),
        "hubCount": len(hubs_out),
    }
    (OUT / "latest.json").write_text(
        json.dumps(latest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Convenience copy for local web shell
    (OUT / "pack.json").write_text(payload, encoding="utf-8")

    # Mirror into web/pack so `python3 -m http.server` from web/ works
    web_pack = ROOT / "web" / "pack"
    web_pack.mkdir(parents=True, exist_ok=True)
    (web_pack / pack_name).write_text(payload, encoding="utf-8")
    (web_pack / "pack.json").write_text(payload, encoding="utf-8")
    (web_pack / "latest.json").write_text(
        json.dumps(latest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"Built {pack_path.relative_to(ROOT)} ({len(atoms_out)} atoms)")
    print(f"latest.json → version={version} sha256={digest[:16]}…")


if __name__ == "__main__":
    main()
