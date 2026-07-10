#!/usr/bin/env python3
"""Stable Help block identities and snapshot metadata."""

from __future__ import annotations

import hashlib
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "review-blocks.json"
TAG_RE = re.compile(r"<(p|h[1-3]|li|table)(\s[^>]*)?>.*?</\1>", re.DOTALL)
TEXT_RE = re.compile(r"<[^>]+>")


def content_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def plain_text(html: str) -> str:
    return re.sub(r"\s+", " ", TEXT_RE.sub("", html)).strip()


def load_registry() -> dict:
    if not REGISTRY.exists():
        return {"schemaVersion": 1, "compositions": {}}
    value = json.loads(REGISTRY.read_text(encoding="utf-8"))
    if value.get("schemaVersion") != 1 or not isinstance(value.get("compositions"), dict):
        raise ValueError("review-blocks.json has an unsupported schema")
    return value


def _new_id(composition_id: str, text: str, used: set[str]) -> str:
    seed = f"{composition_id}\0{text}"
    candidate = "b-" + content_hash(seed)[:12]
    suffix = 2
    while candidate in used:
        candidate = "b-" + content_hash(f"{seed}\0{suffix}")[:12]
        suffix += 1
    return candidate


def assign_blocks(composition_id: str, html: str, registry: dict) -> tuple[str, list[dict]]:
    """Assign persistent ids, retaining ids across ordinary edits and moves."""
    old = list(registry["compositions"].get(composition_id, []))
    used: set[str] = set()
    current: list[dict] = []
    matches = list(TAG_RE.finditer(html))

    for match in matches:
        block_html = match.group(0)
        text = plain_text(block_html)
        tag = match.group(1)
        exact = next(
            (
                item
                for item in old
                if item["id"] not in used
                and item.get("tag") == tag
                and item.get("snapshot") == text
            ),
            None,
        )
        selected = exact
        if selected is None and text:
            candidates = [
                (
                    SequenceMatcher(None, text, item.get("snapshot", "")).ratio(),
                    item,
                )
                for item in old
                if item["id"] not in used and item.get("tag") == tag
            ]
            if candidates:
                score, item = max(candidates, key=lambda pair: pair[0])
                if score >= 0.58:
                    selected = item
        block_id = (
            selected["id"]
            if selected
            else _new_id(composition_id, f"{tag}\0{text}", used | {i["id"] for i in old})
        )
        used.add(block_id)
        current.append(
            {
                "id": block_id,
                "tag": tag,
                "snapshot": text,
                "contentHash": content_hash(text),
            }
        )

    registry["compositions"][composition_id] = current
    rendered = html
    for match, block in reversed(list(zip(matches, current))):
        original = match.group(0)
        opening_end = original.index(">")
        opening = original[:opening_end]
        attrs = (
            f' data-help-block-id="{block["id"]}"'
            f' data-help-content-hash="{block["contentHash"]}"'
        )
        replacement = opening + attrs + original[opening_end:]
        rendered = rendered[: match.start()] + replacement + rendered[match.end() :]
    return rendered, current


def save_registry(registry: dict) -> None:
    REGISTRY.write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
