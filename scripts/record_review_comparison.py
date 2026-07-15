#!/usr/bin/env python3
"""Attach durable Before/After atom snapshots to a Help review issue."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

REPO = "carlheinmostert/myclick-help"
ISSUE_MARKER = "<!-- myclick-help-review:v1\n"
COMPARISON_MARKER = "<!-- myclick-help-review-comparison:v1\n"
MARKER_END = "\n-->"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9:-]{0,127}$")
HASH_RE = re.compile(r"^[a-f0-9]{64}$")
BLOCK_RE = re.compile(r"^b-[a-f0-9]{12}$")


def command(*args: str) -> str:
    result = subprocess.run(args, check=True, text=True, capture_output=True)
    return result.stdout


def gh_json(*args: str) -> object:
    return json.loads(command("gh", *args))


def parse_marker(body: str, marker: str) -> dict | None:
    start = body.find(marker)
    end = body.find(MARKER_END, start + len(marker))
    if start < 0 or end < 0:
        return None
    return json.loads(body[start + len(marker) : end])


class BlockText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str | None] = []
        self.text: dict[str, list[str]] = {}

    def handle_starttag(self, _tag: str, attrs: list[tuple[str, str | None]]) -> None:
        block_id = dict(attrs).get("data-help-block-id")
        self.stack.append(block_id)
        if block_id:
            self.text.setdefault(block_id, [])

    def handle_endtag(self, _tag: str) -> None:
        if self.stack:
            self.stack.pop()

    def handle_data(self, data: str) -> None:
        for block_id in reversed(self.stack):
            if block_id:
                self.text.setdefault(block_id, []).append(data)
                return


def atom_snapshot(pack: dict, atom_id: str) -> dict:
    atom = next((item for item in pack.get("atoms", []) if item.get("id") == atom_id), None)
    if not atom:
        raise ValueError(f"atom {atom_id!r} does not exist in pack")
    parser = BlockText()
    parser.feed(atom.get("bodyHtml") or "")
    snapshot = {
        key: atom.get(key)
        for key in ("id", "title", "summary", "hubs", "bodyHtml", "contentHash")
    }
    snapshot["blocks"] = []
    for block in atom.get("blocks", []):
        block_id = block.get("id")
        if not BLOCK_RE.fullmatch(str(block_id or "")):
            raise ValueError("pack contains an invalid review block id")
        item = dict(block)
        item["snapshot"] = " ".join(
            "".join(parser.text.get(block_id, [])).split()
        )
        snapshot["blocks"].append(item)
    diagram_ids = []
    if isinstance(atom.get("diagrams"), list):
        diagram_ids = [str(item) for item in atom["diagrams"] if item]
    elif atom.get("diagram"):
        diagram_ids = [str(atom["diagram"])]
    snapshots = []
    for diagram_id in diagram_ids:
        diagram = next(
            (item for item in pack.get("diagrams", []) if item.get("id") == diagram_id),
            None,
        )
        if diagram:
            snapshots.append(diagram)
    if snapshots:
        snapshot["diagramSnapshots"] = snapshots
    snapshot["articles"] = [
        str(article.get("id"))
        for article in pack.get("articles", [])
        if atom_id in (article.get("atomIds") or [])
        and ID_RE.fullmatch(str(article.get("id") or ""))
    ]
    return snapshot


def not_present_snapshot(after: dict) -> dict:
    atom_id = str(after.get("id") or "")
    if not ID_RE.fullmatch(atom_id):
        raise ValueError("new atom has an invalid id")
    return {
        "id": atom_id,
        "title": str(after.get("title") or ""),
        "summary": "Not present in your reviewed version.",
        "hubs": list(after.get("hubs") or []),
        "articles": list(after.get("articles") or []),
        "bodyHtml": "",
        "contentHash": hashlib.sha256(
            f"not-present:{atom_id}".encode("utf-8")
        ).hexdigest(),
        "blocks": [],
    }


def baseline_snapshot(atom_id: str) -> dict | None:
    issues = gh_json(
        "issue",
        "list",
        "--repo",
        REPO,
        "--state",
        "all",
        "--label",
        "help-review:system",
        "--json",
        "title,body",
    )
    issue = next(
        (item for item in issues if item["title"] == "[Help review] Reviewer baselines"),
        None,
    )
    if not issue:
        return None
    try:
        return json.loads(issue["body"]).get("atoms", {}).get(atom_id)
    except (json.JSONDecodeError, AttributeError):
        return None


def preview_allowed(value: str, pack_only: bool = False) -> bool:
    parsed = urlparse(value)
    host = parsed.hostname or ""
    allowed = host == "myclick.camera" or bool(
        re.fullmatch(
            r"myclick-[a-z0-9-]+-carlheinmosterts-projects\.vercel\.app", host
        )
    )
    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or not allowed
    ):
        return False
    if pack_only:
        return bool(
            re.fullmatch(r"/help/pack/[a-zA-Z0-9._-]+\.json", parsed.path)
        )
    return parsed.path in {"", "/"}


def load_pack(path: Path) -> tuple[dict, str]:
    payload = path.read_bytes()
    value = json.loads(payload)
    return value, hashlib.sha256(payload).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--issue", type=int, required=True)
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--before-pack", type=Path, required=True)
    parser.add_argument("--after-pack", type=Path, required=True)
    parser.add_argument("--preview-base", required=True)
    parser.add_argument("--preview-pack")
    parser.add_argument("--batch-id", required=True)
    parser.add_argument("--post", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    issue = gh_json(
        "issue",
        "view",
        str(args.issue),
        "--repo",
        REPO,
        "--json",
        "body,labels,state",
    )
    labels = {item["name"] for item in issue["labels"]}
    annotation = parse_marker(issue["body"], ISSUE_MARKER)
    if (
        not annotation
        or "help-review" not in labels
        or annotation.get("schemaVersion") != 1
        or not ID_RE.fullmatch(str(annotation.get("atomId") or ""))
    ):
        raise SystemExit("issue is not a valid atom Help review thread")
    atom_id = annotation["atomId"]
    before_pack, _ = load_pack(args.before_pack)
    after_pack, after_hash = load_pack(args.after_pack)
    after = atom_snapshot(after_pack, atom_id)
    baseline = baseline_snapshot(atom_id)
    if baseline and baseline.get("atomSnapshot"):
        before = {"source": "last-reviewed", "atom": baseline["atomSnapshot"]}
    elif annotation.get("atomSnapshot"):
        before = {"source": "comment-created", "atom": annotation["atomSnapshot"]}
    elif not any(
        item.get("id") == atom_id for item in before_pack.get("atoms", [])
    ):
        before = {"source": "not-present", "atom": not_present_snapshot(after)}
    else:
        before = {
            "source": "comment-created",
            "atom": atom_snapshot(before_pack, atom_id),
        }

    pr = gh_json(
        "pr",
        "view",
        str(args.pr),
        "--repo",
        REPO,
        "--json",
        "url,baseRefOid,headRefOid,state",
    )
    pack_url = args.preview_pack or (
        args.preview_base.rstrip("/") + "/help/pack/pack.json"
    )
    if not preview_allowed(args.preview_base) or not preview_allowed(pack_url, True):
        raise SystemExit("preview URL is outside the Help Review allowlist")
    metadata = {
        "schemaVersion": 1,
        "batchId": args.batch_id,
        "atomId": atom_id,
        "issueNumber": args.issue,
        "pullRequest": {"number": args.pr, "url": pr["url"]},
        "preview": {
            "baseUrl": args.preview_base.rstrip("/"),
            "packUrl": pack_url,
            "packSha256": after_hash,
        },
        "commits": {"base": pr["baseRefOid"], "head": pr["headRefOid"]},
        "before": before,
        "after": {"atom": after},
        "createdAt": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    }
    body = (
        COMPARISON_MARKER
        + json.dumps(metadata, separators=(",", ":"), ensure_ascii=False)
        + MARKER_END
        + "\n\nComparison snapshots attached for Help Review Mode."
    )
    if args.output:
        args.output.write_text(body + "\n", encoding="utf-8")
    if args.post:
        command(
            "gh",
            "issue",
            "comment",
            str(args.issue),
            "--repo",
            REPO,
            "--body",
            body,
        )
    else:
        print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
