#!/usr/bin/env python3
"""Serve Help with the live Review API contract, backed by local `gh` auth."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from anchored_replace import (  # noqa: E402
    normalize as normalize_text,
    replace_in_after_atom_html,
    replace_in_atom_file,
    replace_in_diagram_alt,
)
from help_build_id import (  # noqa: E402
    read_build_id_file,
    stamp_help_html,
    write_build_id_files,
)
from review_blocks import content_hash  # noqa: E402
WEB = ROOT / "web"
AFTER_EDITS_DIR = ROOT / ".help-review-server" / "after-edits"
NO_STORE_SUFFIXES = (".html", ".js", ".css", ".json", ".txt", ".map")
REPO = "carlheinmostert/myclick-help"
REVIEW_LABEL = "help-review"
SYSTEM_LABEL = "help-review:system"
READY_LABEL = "help-review:ready"
AWAITING_CARL_LABEL = "help-review:awaiting-carl"
AWAITING_AGENT_LABEL = "help-review:awaiting-agent"
FIX_LABEL = "help-review:fix-this"
DISCUSS_LABEL = "help-review:discuss-this"
REPLACE_LABEL = "help-review:replace-this"
ANNOTATION_TYPES = {"fix-this", "discuss-this", "replace-this"}
BODY_START = "<!-- myclick-help-review:v1\n"
BODY_END = "\n-->"
COMPARISON_START = "<!-- myclick-help-review-comparison:v1\n"
COMPARISON_END = "\n-->"
NOTE_START = "\n\n## Reviewer note\n\n"
NOTE_END = "\n\n## Original block snapshot\n\n"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9:-]{0,127}$")
BLOCK_RE = re.compile(r"^b-[a-f0-9]{12}$")
HASH_RE = re.compile(r"^[a-f0-9]{64}$")
COMMIT_RE = re.compile(r"^[a-f0-9]{40}$")
ALLOWED_HUB_IDS = {
    "getting-oriented",
    "photographing",
    "looking-after-people",
    "running-a-click",
    "receiving-streams",
    "school",
    "legal",
}
ALLOWED_ARTICLE_IDS = {
    "getting-started",
    "school-walkthrough",
}


def workflow_cli(command: str, *args: str) -> dict:
    result = subprocess.run(
        ["node", str(ROOT / "scripts" / "review_workflow_cli.js"), command, *args],
        cwd=str(ROOT),
        check=False,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        message = (result.stderr or result.stdout or "workflow command failed").strip()
        raise ValueError(message)
    return json.loads(result.stdout) if result.stdout.strip() else {}


def gh(method: str, endpoint: str, fields: dict | None = None) -> object:
    command = ["gh", "api", "--method", method, endpoint]
    for key, value in (fields or {}).items():
        if isinstance(value, list):
            for item in value:
                command.extend(["-f", f"{key}[]={item}"])
        else:
            command.extend(["-f", f"{key}={value}"])
    result = subprocess.run(command, check=True, text=True, capture_output=True)
    return json.loads(result.stdout) if result.stdout.strip() else {}


def gh_pages(endpoint: str) -> list:
    output = []
    for page in range(1, 101):
        separator = "&" if "?" in endpoint else "?"
        values = gh("GET", f"{endpoint}{separator}per_page=100&page={page}")
        if not isinstance(values, list):
            raise ValueError("GitHub paginated response must be an array")
        output.extend(values)
        if len(values) < 100:
            return output
    raise ValueError("GitHub conversation exceeds the supported pagination limit")


def current_user() -> dict:
    user = gh("GET", "/user")
    permission = gh(
        "GET",
        f"/repos/{REPO}/collaborators/{quote(str(user['login']))}/permission",
    )
    if permission.get("permission") not in {"admin", "maintain", "write", "triage", "read"}:
        raise PermissionError("gh account is not an approved myclick-help collaborator")
    return {"login": user["login"], "name": user.get("name") or user["login"]}


def ensure_label(name: str, color: str, description: str) -> None:
    try:
        gh(
            "POST",
            f"/repos/{REPO}/labels",
            {"name": name, "color": color, "description": description},
        )
    except subprocess.CalledProcessError as error:
        if "422" not in error.stderr and "already_exists" not in error.stderr:
            raise


def parse_annotation(body: str) -> dict | None:
    start = body.find(BODY_START)
    end = body.find(BODY_END, start + len(BODY_START))
    if start < 0 or end < 0:
        return None
    try:
        return json.loads(body[start + len(BODY_START) : end])
    except json.JSONDecodeError:
        return None


def parse_reviewer_note(body: str) -> str:
    start = body.find(NOTE_START)
    if start < 0:
        return ""
    start += len(NOTE_START)
    end = body.find(NOTE_END, start)
    return body[start : end if end >= 0 else None].replace("\0", "").strip()[:8000]


def validate_annotation(value: dict) -> dict:
    annotation_type = value.get("type", "fix-this")
    if annotation_type not in ANNOTATION_TYPES:
        raise ValueError("invalid annotation type")
    # Replace this auto-fills the audit comment — do not require it up front
    # (empty comment was rolling back optimistic UI on every Replace).
    required = [
        "compositionId",
        "blockId",
        "packVersion",
        "contentHash",
        "originalSnapshot",
    ]
    if annotation_type != "replace-this":
        required.append("comment")
    for key in required:
        if not isinstance(value.get(key), str) or not value[key].strip():
            raise ValueError(f"{key} is required")
    if not ID_RE.fullmatch(value["compositionId"]):
        raise ValueError("invalid compositionId")
    if not BLOCK_RE.fullmatch(value["blockId"]):
        raise ValueError("invalid blockId")
    if not HASH_RE.fullmatch(value["contentHash"]):
        raise ValueError("invalid contentHash")
    replacement = str(value.get("replacement") or "").replace("\0", "").strip()
    if annotation_type == "replace-this":
        if not replacement:
            raise ValueError("replacement is required")
        if len(replacement) > 4000:
            raise ValueError("replacement is too long")
        if str(value.get("mediaIdentity") or "").strip():
            raise ValueError("Replace this only works on text selections")
        if not str(value.get("quote") or "").strip():
            raise ValueError("Replace this requires a selected quote")
    limits = {
        "quote": 4000,
        "prefix": 256,
        "suffix": 256,
        "mediaIdentity": 256,
        "originalSnapshot": 16000,
        "comment": 8000,
        "pageUrl": 2048,
        "replacement": 4000,
    }
    clean = {"schemaVersion": 1}
    for key in (
        "compositionId",
        "atomId",
        "blockId",
        "quote",
        "prefix",
        "suffix",
        "mediaIdentity",
        "packVersion",
        "contentHash",
        "originalSnapshot",
        "type",
        "comment",
        "pageUrl",
    ):
        content = str(value.get(key) or "").replace("\0", "").strip()
        if len(content) > limits.get(key, 128):
            raise ValueError(f"{key} is too long")
        clean[key] = content
    if annotation_type == "replace-this":
        clean["replacement"] = replacement
        if not clean["comment"]:
            clean["comment"] = (
                "Replaced in place.\n\n**Before:** "
                + clean["quote"]
                + "\n\n**After:** "
                + replacement
            )
    if value.get("atomSnapshot"):
        clean["atomSnapshot"] = validate_atom_snapshot(
            value["atomSnapshot"], clean.get("atomId")
        )
    return clean


def load_local_pack() -> dict:
    pack_path = WEB / "pack" / "pack.json"
    if not pack_path.is_file():
        raise ValueError("local Help pack is missing; run build_pack.py")
    return json.loads(pack_path.read_text(encoding="utf-8"))


def verify_block_hash(atom_id: str, block_id: str, content_hash: str) -> dict:
    pack = load_local_pack()
    atom = next((item for item in pack.get("atoms", []) if item.get("id") == atom_id), None)
    if not atom:
        raise ValueError(f"atom not found in local pack: {atom_id}")
    block = next(
        (item for item in atom.get("blocks", []) if item.get("id") == block_id),
        None,
    )
    if block:
        if block.get("contentHash") != content_hash:
            raise ValueError(
                "block content hash has drifted — refresh the page and try Replace this again"
            )
        return {"pack": pack, "atom": atom, "block": block, "kind": "text"}
    diagram = next(
        (
            item
            for item in pack.get("diagrams", [])
            if item.get("reviewBlockId") == block_id
        ),
        None,
    )
    if diagram:
        if diagram.get("contentHash") != content_hash:
            raise ValueError(
                "block content hash has drifted — refresh the page and try Replace this again"
            )
        return {
            "pack": pack,
            "atom": atom,
            "block": {
                "id": block_id,
                "contentHash": diagram.get("contentHash"),
                "snapshot": diagram.get("alt") or diagram.get("id"),
            },
            "kind": "diagram",
            "diagram": diagram,
        }
    raise ValueError("block is not present in the current Help pack")


def rebuild_local_pack() -> dict:
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_pack.py")], check=True)
    return load_local_pack()


def after_edit_path(atom_id: str) -> Path:
    AFTER_EDITS_DIR.mkdir(parents=True, exist_ok=True)
    return AFTER_EDITS_DIR / f"{atom_id}.json"


def load_after_edit(atom_id: str) -> dict | None:
    path = after_edit_path(atom_id)
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    atom = value.get("atom") if isinstance(value, dict) else None
    if not isinstance(atom, dict) or atom.get("id") != atom_id:
        return None
    return value


def save_after_edit(atom_id: str, issue_number: int | None, atom: dict) -> None:
    path = after_edit_path(atom_id)
    payload = {
        "atomId": atom_id,
        "issueNumber": issue_number,
        "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "atom": atom,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def apply_replace_to_after_atom(
    atom: dict,
    annotation: dict,
    issue_number: int | None = None,
) -> dict:
    """Persist Replace this on a preview-only After atom (not in local pack)."""
    block_id = annotation["blockId"]
    body_html = str(atom.get("bodyHtml") or "")
    if not body_html:
        raise ValueError("After atom has no bodyHtml to replace")
    content_hash_before = annotation["contentHash"]
    blocks = list(atom.get("blocks") or [])
    block = next((item for item in blocks if item.get("id") == block_id), None)
    if not block:
        raise ValueError("block is not present in the After atom")
    if block.get("contentHash") != content_hash_before:
        raise ValueError(
            "block content hash has drifted — refresh the page and try Replace this again"
        )
    updated_body, plain, block_hash = replace_in_after_atom_html(
        body_html,
        block_id,
        annotation["quote"],
        annotation["replacement"],
        annotation.get("prefix") or "",
        annotation.get("suffix") or "",
    )
    updated_blocks = []
    for item in blocks:
        if item.get("id") != block_id:
            updated_blocks.append(item)
            continue
        updated_blocks.append(
            {
                **item,
                "snapshot": plain,
                "contentHash": block_hash,
            }
        )
    atom_hash = content_hash(updated_body)
    updated_atom = {
        **atom,
        "bodyHtml": updated_body,
        "blocks": updated_blocks,
        "contentHash": atom_hash,
    }
    save_after_edit(annotation["atomId"], issue_number, updated_atom)
    return {
        "annotation": annotation,
        "packVersion": str(atom.get("packVersion") or annotation.get("packVersion") or ""),
        "atom": {
            "id": updated_atom["id"],
            "contentHash": atom_hash,
            "title": updated_atom.get("title"),
            "bodyHtml": updated_body,
            "blocks": updated_blocks,
            "hubs": updated_atom.get("hubs") or [],
            "articles": updated_atom.get("articles") or [],
            "summary": updated_atom.get("summary") or "",
            "diagram": updated_atom.get("diagram"),
            "diagrams": updated_atom.get("diagrams"),
        },
        "block": {
            "id": block_id,
            "contentHash": block_hash,
            "snapshot": plain,
        },
        "beforeQuote": normalize_text(annotation["quote"]),
        "afterQuote": normalize_text(annotation["replacement"]),
        "appliedLocally": True,
        "afterEdit": True,
    }


def apply_local_replace(value: dict) -> dict:
    annotation = validate_annotation({**value, "type": "replace-this"})
    atom_id = annotation.get("atomId") or ""
    if not atom_id:
        raise ValueError("Replace this requires an atomId")
    pack = load_local_pack()
    pack_atom = next(
        (item for item in pack.get("atoms", []) if item.get("id") == atom_id),
        None,
    )
    if not pack_atom:
        # Preview-only / missing-pack atoms: edit the durable After snapshot
        # overlay so refresh keeps the replacement.
        issue_number = None
        try:
            issue_number = int(
                (value.get("pageUrl") or "").split("issue=")[-1].split("&")[0]
            )
        except (TypeError, ValueError):
            issue_number = None
        if not issue_number or issue_number < 1:
            # Fall back to comparisonIssue from atomSnapshot provenance later.
            issue_number = None
        overlay = load_after_edit(atom_id)
        if overlay and isinstance(overlay.get("atom"), dict):
            atom = overlay["atom"]
            if issue_number is None:
                issue_number = overlay.get("issueNumber")
        else:
            snap = annotation.get("atomSnapshot")
            if isinstance(snap, dict) and snap.get("id") == atom_id and snap.get("bodyHtml"):
                atom = snap
            elif issue_number:
                atom = after_atom_for_issue(issue_number)["atom"]
            else:
                raise ValueError(
                    f"atom not found in local pack: {atom_id}. "
                    "Open the topic with its comparison issue= link, then try Replace this again."
                )
        return apply_replace_to_after_atom(atom, annotation, issue_number)

    verified = verify_block_hash(
        atom_id, annotation["blockId"], annotation["contentHash"]
    )
    if verified.get("kind") == "diagram":
        diagram = verified["diagram"]
        replace_in_diagram_alt(
            diagram["id"],
            annotation["quote"],
            annotation["replacement"],
            annotation.get("prefix") or "",
            annotation.get("suffix") or "",
        )
    else:
        replace_in_atom_file(
            atom_id,
            annotation["quote"],
            annotation["replacement"],
            annotation.get("prefix") or "",
            annotation.get("suffix") or "",
        )
    pack = rebuild_local_pack()
    atom = next((item for item in pack.get("atoms", []) if item.get("id") == atom_id), None)
    if not atom:
        raise ValueError("atom missing after rebuild")
    block = next(
        (item for item in atom.get("blocks", []) if item.get("id") == annotation["blockId"]),
        None,
    )
    diagram_out = None
    if verified.get("kind") == "diagram":
        diagram_out = next(
            (
                item
                for item in pack.get("diagrams", [])
                if item.get("reviewBlockId") == annotation["blockId"]
            ),
            None,
        )
        if diagram_out:
            block = {
                "id": annotation["blockId"],
                "contentHash": diagram_out.get("contentHash"),
                "snapshot": diagram_out.get("alt") or diagram_out.get("id"),
            }
    # Block id may churn if the paragraph changed enough; prefer same id, else report atom.
    result = {
        "annotation": annotation,
        "packVersion": pack.get("version"),
        "atom": {
            "id": atom["id"],
            "contentHash": atom.get("contentHash"),
            "title": atom.get("title"),
            "bodyHtml": atom.get("bodyHtml"),
            "blocks": atom.get("blocks") or [],
        },
        "block": block,
        "beforeQuote": normalize_text(annotation["quote"]),
        "afterQuote": normalize_text(annotation["replacement"]),
        "appliedLocally": True,
    }
    if diagram_out:
        result["diagram"] = {
            "id": diagram_out.get("id"),
            "alt": diagram_out.get("alt"),
            "reviewBlockId": diagram_out.get("reviewBlockId"),
            "contentHash": diagram_out.get("contentHash"),
        }
    return result


def comparison_child_annotation(value: dict, comparison: dict) -> dict:
    if value.get("comparisonSide") != "after":
        raise ValueError("only the trusted After comparison can receive new comments")
    parent = int(value.get("parentIssueNumber") or 0)
    if parent < 1 or parent != comparison["issueNumber"]:
        raise ValueError("comparison parent issue does not match")
    atom_id = str(value.get("atomId") or "").strip()
    if atom_id != comparison["atomId"]:
        raise ValueError("comparison atom does not match")
    block_id = str(value.get("blockId") or "").strip()
    after = comparison["after"]["atom"]
    target = next(
        (block for block in after.get("blocks", []) if block.get("id") == block_id),
        None,
    )
    media_identity = str(value.get("mediaIdentity") or "").replace("\0", "").strip()
    diagrams = diagram_snapshots_for(after)
    matched_diagram = next(
        (
            diagram
            for diagram in diagrams
            if diagram.get("reviewBlockId") == block_id
        ),
        None,
    )
    if not target and matched_diagram:
        expected_media = f"diagram:{matched_diagram['id']}"
        if media_identity and media_identity != expected_media:
            raise ValueError("media identity does not match durable After snapshot")
        media_identity = expected_media
        target = {
            "id": block_id,
            "contentHash": matched_diagram["contentHash"],
            "snapshot": matched_diagram.get("alt") or matched_diagram["id"],
        }
    if not target:
        raise ValueError("block is not present in the durable After snapshot")
    if media_identity:
        if media_identity.startswith("diagram:"):
            diagram = next(
                (
                    item
                    for item in diagrams
                    if f"diagram:{item['id']}" == media_identity
                ),
                None,
            )
            if not diagram or block_id != diagram.get("reviewBlockId"):
                raise ValueError(
                    "media identity is not present in the durable After snapshot"
                )
        else:
            icon_match = re.fullmatch(
                r"concept-icon:([a-z0-9][a-z0-9:-]{0,127})", media_identity
            )
            icon_id = icon_match.group(1) if icon_match else ""
            if not icon_id or not re.search(
                rf"""data-icon-id=["']{re.escape(icon_id)}["']""",
                after.get("bodyHtml") or "",
            ):
                raise ValueError(
                    "media identity is not present in the durable After snapshot"
                )
    snapshot = str(target.get("snapshot") or media_identity).replace("\0", "").strip()
    if not snapshot:
        raise ValueError("durable After block snapshot is empty")
    quote_text = str(value.get("quote") or snapshot).replace("\0", "").strip()
    normalized_snapshot = " ".join(snapshot.split())
    normalized_quote = " ".join(quote_text.split())
    offset = normalized_snapshot.find(normalized_quote)
    if offset < 0:
        raise ValueError("selected quote is not present in the durable After block")
    prefix = str(value.get("prefix") or "").replace("\0", "").strip()
    suffix = str(value.get("suffix") or "").replace("\0", "").strip()
    if prefix and not normalized_snapshot[: max(0, offset)].rstrip().endswith(
        " ".join(prefix.split())
    ):
        raise ValueError("selected prefix does not match the durable After block")
    if suffix and not normalized_snapshot[offset + len(normalized_quote) :].lstrip().startswith(
        " ".join(suffix.split())
    ):
        raise ValueError("selected suffix does not match the durable After block")
    annotation = validate_annotation(
        {
            "compositionId": f"atom:{atom_id}",
            "atomId": atom_id,
            "blockId": block_id,
            "quote": quote_text,
            "prefix": prefix,
            "suffix": suffix,
            "mediaIdentity": media_identity,
            "packVersion": f"preview-pr-{comparison['pullRequest']['number']}",
            "contentHash": target["contentHash"],
            "originalSnapshot": snapshot,
            "atomSnapshot": after,
            "type": value.get("type"),
            "comment": value.get("comment"),
            "pageUrl": "",
        }
    )
    annotation["reviewContext"] = {
        "kind": "comparison-after",
        "parentIssueNumber": parent,
        "batchId": comparison["batchId"],
        "pullRequest": comparison["pullRequest"],
        "preview": comparison["preview"],
        "commits": comparison["commits"],
    }
    return annotation


def validate_atom_snapshot(value: dict, expected_id: str | None = None) -> dict:
    if not isinstance(value, dict):
        raise ValueError("full atom snapshot is required")
    atom_id = str(value.get("id") or "").strip()
    content_hash = str(value.get("contentHash") or "").strip()
    if not ID_RE.fullmatch(atom_id) or (expected_id and atom_id != expected_id):
        raise ValueError("invalid atom snapshot id")
    if not HASH_RE.fullmatch(content_hash):
        raise ValueError("invalid atom snapshot hash")
    blocks = value.get("blocks")
    if not isinstance(blocks, list) or len(blocks) > 300:
        raise ValueError("invalid atom snapshot blocks")
    clean_blocks = []
    for block in blocks:
        block_id = str(block.get("id") or "")
        block_hash = str(block.get("contentHash") or "")
        if not BLOCK_RE.fullmatch(block_id) or not HASH_RE.fullmatch(block_hash):
            raise ValueError("invalid atom snapshot block")
        clean_blocks.append(
            {
                "id": block_id,
                "tag": str(block.get("tag") or "")[:16],
                "contentHash": block_hash,
                "snapshot": str(block.get("snapshot") or "").replace("\0", "")[:16000],
            }
        )
    clean = {
        "id": atom_id,
        "title": str(value.get("title") or "").replace("\0", "").strip()[:512],
        "summary": str(value.get("summary") or "").replace("\0", "").strip()[:4000],
        "hubs": [
            str(hub)[:128]
            for hub in value.get("hubs", [])
            if ID_RE.fullmatch(str(hub))
        ],
        "bodyHtml": str(value.get("bodyHtml") or "").replace("\0", "")[:120000],
        "contentHash": content_hash,
        "blocks": clean_blocks,
    }
    if isinstance(value.get("articles"), list):
        clean["articles"] = [
            str(article_id)[:128]
            for article_id in value["articles"]
            if ID_RE.fullmatch(str(article_id))
        ]
    raw_diagrams = value.get("diagramSnapshots")
    if isinstance(raw_diagrams, list):
        source_diagrams = raw_diagrams
    elif value.get("diagramSnapshot"):
        source_diagrams = [value["diagramSnapshot"]]
    else:
        source_diagrams = []
    if source_diagrams:
        if len(source_diagrams) > 20:
            raise ValueError("too many diagram snapshots")
        clean["diagramSnapshots"] = [
            validate_diagram_snapshot(diagram) for diagram in source_diagrams
        ]
    return clean


def validate_diagram_snapshot(diagram: dict) -> dict:
    if not isinstance(diagram, dict):
        raise ValueError("invalid diagram snapshot")
    diagram_id = str(diagram.get("id") or "").strip()
    review_block_id = str(diagram.get("reviewBlockId") or "").strip()
    diagram_hash = str(diagram.get("contentHash") or "").strip()
    if (
        not ID_RE.fullmatch(diagram_id)
        or not BLOCK_RE.fullmatch(review_block_id)
        or not HASH_RE.fullmatch(diagram_hash)
    ):
        raise ValueError("invalid diagram snapshot")
    return {
        "id": diagram_id,
        "alt": str(diagram.get("alt") or "").replace("\0", "")[:4000],
        "svg": str(diagram.get("svg") or "").replace("\0", "")[:120000],
        "reviewBlockId": review_block_id,
        "contentHash": diagram_hash,
        "hotspots": list(diagram.get("hotspots") or [])[:100],
    }


def diagram_snapshots_for(atom: dict | None) -> list[dict]:
    if not isinstance(atom, dict):
        return []
    snapshots = atom.get("diagramSnapshots")
    if isinstance(snapshots, list) and snapshots:
        return snapshots
    singular = atom.get("diagramSnapshot")
    return [singular] if singular else []


def visible_review_comments(comments: list[dict]) -> list[dict]:
    return [
        comment
        for comment in comments or []
        if not parse_comparison_metadata(str(comment.get("body") or ""))
    ]


def review_target_metadata(
    value: dict,
    expected_id: str,
    allowed_hubs: set[str] | None = None,
    allowed_articles: set[str] | None = None,
) -> dict:
    allowed = allowed_hubs or ALLOWED_HUB_IDS
    allowed_article_ids = allowed_articles or ALLOWED_ARTICLE_IDS
    raw_hubs = value.get("hubs") if isinstance(value, dict) else None
    if (
        not isinstance(raw_hubs, list)
        or not raw_hubs
        or any(
            not isinstance(hub, str)
            or not ID_RE.fullmatch(hub)
            or hub not in allowed
            for hub in raw_hubs
        )
    ):
        raise ValueError("review target must name only current Help hubs")
    atom = validate_atom_snapshot(value, expected_id)
    hubs = list(dict.fromkeys(atom["hubs"]))
    raw_articles = value.get("articles") if isinstance(value, dict) else None
    if raw_articles is None:
        raw_articles = []
    if not isinstance(raw_articles, list) or any(
        not isinstance(article_id, str)
        or not ID_RE.fullmatch(article_id)
        or article_id not in allowed_article_ids
        for article_id in raw_articles
    ):
        raise ValueError("review target must name only current Help reading paths")
    articles = list(dict.fromkeys(raw_articles))
    return {
        "id": atom["id"],
        "title": atom["title"],
        "hubs": hubs,
        "articles": articles,
    }


def preview_url_allowed(value: str, pack_only: bool = False) -> bool:
    parsed = urlparse(value)
    preview_host = bool(
        re.fullmatch(
            r"myclick-[a-z0-9-]+-carlheinmosterts-projects\.vercel\.app",
            parsed.hostname or "",
        )
    )
    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or ((parsed.hostname or "") != "myclick.camera" and not preview_host)
    ):
        return False
    if pack_only and not re.fullmatch(
        r"/help/pack/[a-zA-Z0-9._-]+\.json", parsed.path
    ):
        return False
    if not pack_only and parsed.path not in {"", "/"}:
        return False
    return True


def validate_comparison_metadata(value: dict) -> dict:
    if not isinstance(value, dict):
        raise ValueError("comparison metadata must be an object")
    atom_id = str(value.get("atomId") or "")
    issue_number = int(value.get("issueNumber") or 0)
    pull = value.get("pullRequest") or {}
    preview = value.get("preview") or {}
    commits = value.get("commits") or {}
    pull_number = int(pull.get("number") or 0)
    pull_url = str(pull.get("url") or "")
    if not ID_RE.fullmatch(atom_id) or issue_number < 1:
        raise ValueError("invalid comparison issue identity")
    if (
        pull_number < 1
        or pull_url
        != f"https://github.com/{REPO}/pull/{pull_number}"
    ):
        raise ValueError("invalid comparison pull request")
    base_url = str(preview.get("baseUrl") or "")
    pack_url = str(preview.get("packUrl") or "")
    if not preview_url_allowed(base_url) or not preview_url_allowed(pack_url, True):
        raise ValueError("preview URL is not allowlisted")
    if urlparse(base_url).netloc != urlparse(pack_url).netloc:
        raise ValueError("preview sources do not share an origin")
    pack_hash = str(preview.get("packSha256") or "")
    base_commit = str(commits.get("base") or "")
    head_commit = str(commits.get("head") or "")
    if (
        not HASH_RE.fullmatch(pack_hash)
        or not COMMIT_RE.fullmatch(base_commit)
        or not COMMIT_RE.fullmatch(head_commit)
    ):
        raise ValueError("invalid preview source identity")
    before = value.get("before") or {}
    source = str(before.get("source") or "")
    if source not in {"last-reviewed", "comment-created", "not-present"}:
        raise ValueError("invalid before source")
    return {
        "schemaVersion": 1,
        "batchId": str(value.get("batchId") or "")[:128],
        "atomId": atom_id,
        "issueNumber": issue_number,
        "pullRequest": {"number": pull_number, "url": pull_url},
        "preview": {
            "baseUrl": base_url.rstrip("/"),
            "packUrl": pack_url,
            "packSha256": pack_hash,
        },
        "commits": {"base": base_commit, "head": head_commit},
        "before": {
            "source": source,
            "atom": validate_atom_snapshot(before.get("atom"), atom_id),
        },
        "after": {
            "atom": validate_atom_snapshot(
                (value.get("after") or {}).get("atom"), atom_id
            )
        },
        "createdAt": str(value.get("createdAt") or "")[:64],
    }


def parse_comparison_metadata(body: str) -> dict | None:
    start = body.find(COMPARISON_START)
    end = body.find(COMPARISON_END, start + len(COMPARISON_START))
    if start < 0 or end < 0:
        return None
    try:
        return validate_comparison_metadata(
            json.loads(body[start + len(COMPARISON_START) : end])
        )
    except (ValueError, TypeError, json.JSONDecodeError):
        return None


def issue_body(annotation: dict) -> str:
    metadata = dict(annotation)
    comment = metadata.pop("comment")
    return (
        BODY_START
        + json.dumps(metadata, separators=(",", ":"))
        + BODY_END
        + "\n\n## Reviewer note\n\n"
        + comment
        + "\n\n## Original block snapshot\n\n> "
        + annotation["originalSnapshot"].replace("\n", "\n> ")
    )


def thread_ownership(issue: dict) -> dict:
    if issue.get("state") == "closed":
        return {"awaitingCarl": False, "awaitingAgent": False}
    labels = {label["name"] for label in issue.get("labels", [])}
    awaiting_carl = AWAITING_CARL_LABEL in labels or READY_LABEL in labels
    return {
        "awaitingCarl": awaiting_carl,
        "awaitingAgent": not awaiting_carl and AWAITING_AGENT_LABEL in labels,
    }


def thread_for_created_issue(issue: dict) -> dict:
    annotation = parse_annotation(issue.get("body") or "")
    if not annotation:
        raise ValueError("created review issue is missing annotation metadata")
    annotation["comment"] = parse_reviewer_note(issue.get("body") or "")
    ownership = thread_ownership(issue)
    if issue.get("state") == "closed":
        state_label = "Resolved"
    elif ownership["awaitingCarl"]:
        state_label = "Ready for your review"
    elif ownership["awaitingAgent"]:
        state_label = "Awaiting agent"
    else:
        state_label = "Open conversation"
    return {
        "number": issue["number"],
        "state": issue["state"],
        "stateLabel": state_label,
        "url": issue["html_url"],
        "author": {
            "login": issue["user"]["login"],
            "displayName": issue["user"].get("name") or issue["user"]["login"],
            "avatarUrl": issue["user"].get("avatar_url") or "",
            "association": (issue.get("author_association") or "").lower(),
        },
        "createdAt": issue["created_at"],
        "updatedAt": issue["updated_at"],
        **ownership,
        "annotation": annotation,
        "comments": [],
        "commentsLoaded": True,
    }


_REVIEW_ISSUES_CACHE: dict[str, object] = {"at": 0.0, "issues": []}
_REVIEW_ISSUES_TTL_S = 30.0


def _timing(label: str, started: float, extra: str = "") -> None:
    ms = int((time.time() - started) * 1000)
    suffix = f" {extra}" if extra else ""
    print(f"[help-review-timing] {label} {ms}ms{suffix}", flush=True)


def invalidate_review_caches() -> None:
    _REVIEW_ISSUES_CACHE["at"] = 0.0
    _REVIEW_ISSUES_CACHE["issues"] = []


def list_review_issues() -> list[dict]:
    now = time.time()
    if (
        _REVIEW_ISSUES_CACHE["issues"]
        and now - float(_REVIEW_ISSUES_CACHE["at"]) < _REVIEW_ISSUES_TTL_S
    ):
        return list(_REVIEW_ISSUES_CACHE["issues"])  # type: ignore[arg-type]
    started = time.time()
    issues = gh_pages(
        f"/repos/{REPO}/issues?state=all&labels={quote(REVIEW_LABEL)}",
    )
    _timing("listReviewIssues", started, f"count={len(issues)}")
    _REVIEW_ISSUES_CACHE["at"] = time.time()
    _REVIEW_ISSUES_CACHE["issues"] = issues
    return issues


def thread_summary_from_issue(issue: dict) -> dict | None:
    annotation = parse_annotation(issue.get("body") or "")
    if not annotation:
        return None
    annotation["comment"] = parse_reviewer_note(issue.get("body") or "")
    ownership = thread_ownership(issue)
    state_label = (
        "Resolved"
        if issue["state"] == "closed"
        else "Ready for your review"
        if ownership["awaitingCarl"]
        else "Awaiting agent"
        if ownership["awaitingAgent"]
        else "Open conversation"
    )
    return {
        "number": issue["number"],
        "state": issue["state"],
        "stateLabel": state_label,
        "url": issue["html_url"],
        "author": {
            "login": issue["user"]["login"],
            "displayName": issue["user"].get("name") or issue["user"]["login"],
            "avatarUrl": issue["user"].get("avatar_url") or "",
            "association": (issue.get("author_association") or "").lower(),
        },
        "createdAt": issue["created_at"],
        "updatedAt": issue["updated_at"],
        **ownership,
        "comparison": None,
        "annotation": annotation,
        "comments": [],
        "commentsLoaded": False,
    }


def hydrate_thread_comments(thread: dict) -> dict:
    if thread.get("commentsLoaded"):
        return thread
    started = time.time()
    comments = gh_pages(
        f"/repos/{REPO}/issues/{thread['number']}/comments",
    )
    comparisons = [
        metadata
        for comment in comments
        if (metadata := parse_comparison_metadata(comment.get("body") or ""))
        and metadata["issueNumber"] == thread["number"]
    ]
    thread["comparison"] = comparisons[-1] if comparisons else None
    thread["comments"] = [
        {
            "id": comment["id"],
            "author": {
                "login": comment["user"]["login"],
                "displayName": comment["user"].get("name")
                or comment["user"]["login"],
                "avatarUrl": comment["user"].get("avatar_url") or "",
                "association": (
                    comment.get("author_association") or ""
                ).lower(),
            },
            "body": comment.get("body") or "",
            "createdAt": comment["created_at"],
            "updatedAt": comment["updated_at"],
            "url": comment["html_url"],
        }
        for comment in sorted(
            visible_review_comments(comments),
            key=lambda item: item.get("created_at") or "",
        )
    ]
    thread["commentsLoaded"] = True
    _timing("hydrateThreadComments", started, f"issue={thread['number']}")
    return thread


def issue_list_summaries(composition: str) -> list[dict]:
    started = time.time()
    output = []
    for issue in list_review_issues():
        annotation = parse_annotation(issue.get("body") or "")
        if not annotation or annotation.get("compositionId") != composition:
            continue
        summary = thread_summary_from_issue(issue)
        if summary:
            output.append(summary)
    _timing(
        "listThreadSummaries",
        started,
        f"composition={composition} count={len(output)}",
    )
    return output


def issue_list(composition: str, *, include_comments: bool = True) -> list[dict]:
    output = issue_list_summaries(composition)
    if not include_comments:
        return output
    started = time.time()
    # Parallelize remaining comment fetches when full detail is requested.
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=min(8, max(1, len(output)))) as pool:
        list(pool.map(hydrate_thread_comments, output))
    _timing(
        "listThreads.hydrate",
        started,
        f"composition={composition} count={len(output)}",
    )
    return output


def get_thread(number: int) -> dict:
    issue = require_review_issue(number)
    thread = thread_summary_from_issue(issue)
    if not thread:
        raise ValueError("issue is missing review annotation")
    return hydrate_thread_comments(thread)


def comparison_metadata_for_issue(number: int, atom_id: str) -> dict:
    comments = gh_pages(f"/repos/{REPO}/issues/{number}/comments")
    comparisons = [
        metadata
        for comment in comments
        if (metadata := parse_comparison_metadata(comment.get("body") or ""))
        and metadata["issueNumber"] == number
        and metadata["atomId"] == atom_id
    ]
    if not comparisons:
        raise RuntimeError(
            "This Ready-for-review thread has no durable comparison snapshot. "
            "Re-run help-handle-comments."
        )
    return comparisons[-1]


def comparison_for_issue(number: int) -> dict:
    issue = require_review_issue(number)
    annotation = parse_annotation(issue.get("body") or "") or {}
    comparison = comparison_metadata_for_issue(number, annotation["atomId"])
    threads = issue_list(annotation["compositionId"])
    return {
        "comparison": comparison,
        "thread": next(
            (thread for thread in threads if thread["number"] == number), None
        ),
        "threads": [
            thread
            for thread in threads
            if thread["number"] == number
            or review_context_matches(
                thread["annotation"].get("reviewContext"), comparison
            )
        ],
    }


def after_atom_for_issue(number: int) -> dict:
    """Lean After payload for missing-pack hydration (no thread list)."""
    issue = require_review_issue(number)
    annotation = parse_annotation(issue.get("body") or "") or {}
    atom_id = annotation.get("atomId")
    if not atom_id:
        raise ValueError("review issue is missing atomId")
    comparison = comparison_metadata_for_issue(number, atom_id)
    after = comparison.get("after") if isinstance(comparison.get("after"), dict) else {}
    atom = after.get("atom") if isinstance(after, dict) else None
    if not isinstance(atom, dict) or atom.get("id") != atom_id:
        raise RuntimeError(
            "This Ready-for-review thread has no durable comparison After atom. "
            "Re-run help-handle-comments."
        )
    # Local Replace this overlays win so refresh keeps in-place edits.
    overlay = load_after_edit(atom_id)
    if overlay and isinstance(overlay.get("atom"), dict):
        overlay_atom = overlay["atom"]
        if overlay_atom.get("id") == atom_id and overlay_atom.get("bodyHtml"):
            atom = overlay_atom
    return {
        "atom": atom,
        "issueNumber": number,
        "atomId": atom_id,
        "source": "comparison-after",
    }


def review_context_matches(context: object, comparison: dict) -> bool:
    if not isinstance(context, dict):
        return False
    return (
        context.get("kind") == "comparison-after"
        and context.get("parentIssueNumber") == comparison["issueNumber"]
        and context.get("batchId") == comparison["batchId"]
        and context.get("pullRequest") == comparison["pullRequest"]
        and context.get("preview") == comparison["preview"]
        and context.get("commits") == comparison["commits"]
    )


def require_review_issue(number: int) -> dict:
    if number < 1:
        raise ValueError("invalid issue number")
    issue = gh("GET", f"/repos/{REPO}/issues/{number}")
    labels = {label["name"] for label in issue.get("labels", [])}
    annotation = parse_annotation(issue.get("body") or "")
    valid_schema = bool(
        annotation
        and annotation.get("schemaVersion") == 1
        and ID_RE.fullmatch(str(annotation.get("compositionId") or ""))
        and BLOCK_RE.fullmatch(str(annotation.get("blockId") or ""))
        and HASH_RE.fullmatch(str(annotation.get("contentHash") or ""))
        and annotation.get("type") in ANNOTATION_TYPES
    )
    valid_type = bool(
        annotation
        and (
            (
                annotation.get("type") == "fix-this"
                and FIX_LABEL in labels
            )
            or (
                annotation.get("type") == "discuss-this"
                and DISCUSS_LABEL in labels
            )
            or (
                annotation.get("type") == "replace-this"
                and REPLACE_LABEL in labels
            )
        )
    )
    if (
        not valid_schema
        or REVIEW_LABEL not in labels
        or SYSTEM_LABEL in labels
        or not valid_type
    ):
        raise PermissionError("issue is not a Help review conversation")
    return issue


def baseline_issue() -> dict | None:
    issues = gh(
        "GET",
        f"/repos/{REPO}/issues?state=all&labels={quote(SYSTEM_LABEL)}&per_page=20",
    )
    return next(
        (issue for issue in issues if issue["title"] == "[Help review] Reviewer baselines"),
        None,
    )


def baseline_data(issue: dict | None) -> dict:
    if not issue:
        return {"schemaVersion": 2, "atoms": {}}
    try:
        value = json.loads(issue.get("body") or "")
        if not isinstance(value, dict) or not isinstance(value.get("atoms"), dict):
            return {"schemaVersion": 2, "atoms": {}}
        return {"schemaVersion": 2, "atoms": value["atoms"]}
    except (json.JSONDecodeError, AttributeError, TypeError):
        return {"schemaVersion": 2, "atoms": {}}


def write_baselines(data: dict, issue: dict | None) -> None:
    ensure_label(SYSTEM_LABEL, "6b7280", "Help Review Mode internal state")
    body = json.dumps(data, indent=2)
    if issue:
        gh("PATCH", f"/repos/{REPO}/issues/{issue['number']}", {"body": body})
    else:
        gh(
            "POST",
            f"/repos/{REPO}/issues",
            {
                "title": "[Help review] Reviewer baselines",
                "body": body,
                "labels": [SYSTEM_LABEL],
            },
        )


def upsert_atom_lifecycle(atom_id: str, patch: dict, reviewer: dict | None) -> dict:
    if not ID_RE.fullmatch(atom_id):
        raise ValueError("invalid atomId")
    issue = baseline_issue()
    data = baseline_data(issue)
    data["schemaVersion"] = 2
    existing = dict(data["atoms"].get(atom_id) or {})
    existing.update(patch)
    existing["atomId"] = atom_id
    existing["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if reviewer and reviewer.get("login"):
        existing["reviewer"] = reviewer["login"]
    status = existing.get("status")
    if status == "in-review":
        turn = existing.get("turn")
        existing["turn"] = (
            "waiting-for-agent" if turn == "waiting-for-agent" else "your-turn"
        )
    else:
        existing["turn"] = None
    data["atoms"][atom_id] = existing
    write_baselines(data, issue)
    return existing


def ensure_in_review(atom_id: str, reviewer: dict | None, turn: str = "your-turn") -> dict | None:
    if not atom_id or not ID_RE.fullmatch(atom_id):
        return None
    issue = baseline_issue()
    data = baseline_data(issue)
    existing = data["atoms"].get(atom_id) or {}
    if existing.get("status") == "in-review":
        return existing
    return upsert_atom_lifecycle(
        atom_id,
        {"status": "in-review", "turn": turn or "your-turn"},
        reviewer,
    )


def open_fix_threads_block_approve(atom_id: str) -> bool:
    issues = gh(
        "GET",
        f"/repos/{REPO}/issues?state=open&labels={quote(REVIEW_LABEL)}&per_page=100",
    )
    for issue in issues:
        annotation = parse_annotation(issue.get("body") or "") or {}
        if annotation.get("atomId") != atom_id:
            continue
        typ = annotation.get("type") or "fix-this"
        if typ in {"discuss-this", "replace-this"}:
            continue
        if typ == "fix-this":
            return True
    return False

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        self._cache_control_sent = False
        super().__init__(*args, directory=str(WEB), **kwargs)

    def _should_no_store(self, path: str) -> bool:
        lower = path.lower()
        if lower.startswith("/api/"):
            return True
        if any(lower.endswith(suffix) for suffix in NO_STORE_SUFFIXES):
            return True
        return "/pack/" in lower

    def end_headers(self) -> None:  # noqa: D102
        if not getattr(self, "_cache_control_sent", False):
            path = urlparse(self.path).path
            if self._should_no_store(path):
                self.send_header("Cache-Control", "no-store, private")
                self._cache_control_sent = True
        super().end_headers()

    def json_response(self, status: int, value: object) -> None:
        payload = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store, private")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(payload)))
        self._cache_control_sent = True
        self.end_headers()
        self.wfile.write(payload)

    def _resolve_web_file(self, url_path: str) -> Path | None:
        rel = urlparse(url_path).path
        if rel.endswith("/"):
            rel = rel + "index.html"
        rel = rel.lstrip("/")
        if not rel:
            rel = "index.html"
        candidate = (WEB / rel).resolve()
        try:
            candidate.relative_to(WEB.resolve())
        except ValueError:
            return None
        return candidate if candidate.is_file() else None

    def _serve_stamped_html(self) -> bool:
        file_path = self._resolve_web_file(self.path)
        if file_path is None or file_path.suffix.lower() != ".html":
            return False
        bid = read_build_id_file()
        body = stamp_help_html(
            file_path.read_text(encoding="utf-8"),
            bid,
        ).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Help-Build", bid)
        self.end_headers()
        self.wfile.write(body)
        return True

    def action(self) -> str:
        return parse_qs(urlparse(self.path).query).get("action", ["session"])[0]

    def read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length > 128_000:
            raise ValueError("request body is too large")
        value = json.loads(self.rfile.read(length) or b"{}")
        if not isinstance(value, dict):
            raise ValueError("request body must be an object")
        return value

    def do_GET(self) -> None:  # noqa: N802
        if urlparse(self.path).path != "/api/help-review":
            if self._serve_stamped_html():
                return
            return super().do_GET()
        try:
            user = current_user()
            action = self.action()
            if action == "login":
                target = parse_qs(urlparse(self.path).query).get("returnTo", ["/"])[0]
                parsed = urlparse(target)
                safe = parsed.path + (("?" + parsed.query) if parsed.query else "")
                self.send_response(302)
                self.send_header("Location", safe or "/")
                self.end_headers()
                return
            if action == "session":
                return self.json_response(
                    HTTPStatus.OK,
                    {"authenticated": True, "user": user, "csrf": "local-gh-auth"},
                )
            if action == "item":
                composition = self.headers.get("X-Help-Composition", "")
                if not ID_RE.fullmatch(composition):
                    raise ValueError("invalid composition")
                atom = composition[5:] if composition.startswith("atom:") else ""
                detail = parse_qs(urlparse(self.path).query).get("detail", ["0"])[0] == "1"
                started = time.time()
                threads = issue_list(composition, include_comments=detail)
                data = baseline_data(baseline_issue())
                _timing(
                    "item",
                    started,
                    f"detail={detail} threads={len(threads)}",
                )
                return self.json_response(
                    HTTPStatus.OK,
                    {
                        "threads": threads,
                        "baseline": data["atoms"].get(atom),
                    },
                )
            if action == "thread":
                number = int(
                    parse_qs(urlparse(self.path).query).get("issue", ["0"])[0]
                )
                return self.json_response(
                    HTTPStatus.OK,
                    {"thread": get_thread(number)},
                )
            if action == "dashboard":
                started = time.time()
                issues = gh(
                    "GET",
                    f"/repos/{REPO}/issues?state=open&labels={quote(REVIEW_LABEL)}&per_page=100",
                )
                comments = []
                for issue in issues:
                    annotation = parse_annotation(issue.get("body") or "")
                    if not annotation or not annotation.get("atomId"):
                        continue
                    ownership = thread_ownership(issue)
                    target_atom = None
                    if ownership["awaitingCarl"] or ownership["awaitingAgent"]:
                        snapshot = annotation.get("atomSnapshot")
                        if not snapshot and ownership["awaitingCarl"]:
                            # Preview-only Ready threads store After in comparison
                            # comments — fetch only when the issue body lacks it.
                            issue_comments = gh_pages(
                                f"/repos/{REPO}/issues/{issue['number']}/comments"
                            )
                            comparisons = [
                                metadata
                                for comment in issue_comments
                                if (
                                    metadata := parse_comparison_metadata(
                                        comment.get("body") or ""
                                    )
                                )
                                and metadata["issueNumber"] == issue["number"]
                                and metadata["atomId"] == annotation["atomId"]
                            ]
                            snapshot = (
                                comparisons[-1]["after"]["atom"]
                                if comparisons
                                else None
                            )
                        try:
                            target_atom = review_target_metadata(
                                snapshot,
                                annotation["atomId"],
                            )
                        except (TypeError, ValueError):
                            target_atom = None
                    comments.append(
                        {
                            "atomId": annotation["atomId"],
                            "blockId": annotation["blockId"],
                            "number": issue["number"],
                            "state": issue["state"],
                            "ready": ownership["awaitingCarl"],
                            **ownership,
                            "targetAtom": target_atom,
                            "annotation": {
                                "atomId": annotation["atomId"],
                                "blockId": annotation["blockId"],
                                "type": annotation["type"],
                            },
                        }
                    )
                _timing("dashboard", started, f"open={len(issues)}")
                return self.json_response(
                    HTTPStatus.OK,
                    {
                        "baselines": baseline_data(baseline_issue())["atoms"],
                        "threads": comments,
                    },
                )
            if action == "comparison":
                number = int(
                    parse_qs(urlparse(self.path).query).get("issue", ["0"])[0]
                )
                return self.json_response(
                    HTTPStatus.OK,
                    comparison_for_issue(number),
                )
            if action == "after-atom":
                number = int(
                    parse_qs(urlparse(self.path).query).get("issue", ["0"])[0]
                )
                return self.json_response(
                    HTTPStatus.OK,
                    after_atom_for_issue(number),
                )
            if action == "atom-actions":
                atom_id = parse_qs(urlparse(self.path).query).get("atomId", [""])[0]
                return self.json_response(
                    HTTPStatus.OK,
                    workflow_cli("atom-actions", atom_id),
                )
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "unknown action"})
        except Exception as error:  # noqa: BLE001
            self.json_response(
                HTTPStatus.FORBIDDEN
                if isinstance(error, PermissionError)
                else HTTPStatus.BAD_REQUEST,
                {"error": str(error)},
            )

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path != "/api/help-review":
            return self.json_response(HTTPStatus.NOT_FOUND, {"error": "not found"})
        try:
            user = current_user()
            if self.headers.get("X-Help-Review-CSRF") != "local-gh-auth":
                return self.json_response(HTTPStatus.FORBIDDEN, {"error": "CSRF check failed"})
            action = self.action()
            value = self.read_json()
            invalidate_review_caches()
            if action == "create-thread":
                if value.get("comparisonSide") or value.get("parentIssueNumber"):
                    parent = int(value.get("parentIssueNumber") or 0)
                    parent_issue = require_review_issue(parent)
                    ownership = thread_ownership(parent_issue)
                    if (
                        parent_issue.get("state") != "open"
                        or not ownership["awaitingCarl"]
                    ):
                        raise ValueError(
                            "parent review issue is not awaiting reviewer action"
                        )
                    parent_annotation = parse_annotation(
                        parent_issue.get("body") or ""
                    ) or {}
                    comparison = comparison_metadata_for_issue(
                        parent, parent_annotation.get("atomId") or ""
                    )
                    annotation = comparison_child_annotation(value, comparison)
                else:
                    annotation = validate_annotation(value)
                ensure_label(REVIEW_LABEL, "2f6f6a", "Help Review Mode conversation")
                if annotation["type"] == "discuss-this":
                    type_label = DISCUSS_LABEL
                elif annotation["type"] == "replace-this":
                    type_label = REPLACE_LABEL
                else:
                    type_label = FIX_LABEL
                ensure_label(type_label, "b45a2a", "Help review annotation type")
                labels = [REVIEW_LABEL, type_label]
                if annotation["type"] != "replace-this":
                    ensure_label(
                        AWAITING_AGENT_LABEL,
                        "4f6d9a",
                        "The next reply or change belongs to the agent",
                    )
                    labels.append(AWAITING_AGENT_LABEL)
                quote_text = (
                    annotation.get("quote")
                    or annotation.get("mediaIdentity")
                    or "whole block"
                )
                issue = gh(
                    "POST",
                    f"/repos/{REPO}/issues",
                    {
                        "title": f"[Help review] {annotation.get('atomId') or annotation['compositionId']}: {quote_text[:72]}",
                        "body": issue_body(annotation),
                        "labels": labels,
                    },
                )
                if annotation.get("type") == "replace-this":
                    gh(
                        "PATCH",
                        f"/repos/{REPO}/issues/{issue['number']}",
                        {"state": "closed", "state_reason": "completed"},
                    )
                    issue["state"] = "closed"
                elif annotation.get("type") == "discuss-this":
                    try:
                        workflow_cli(
                            "request-discuss",
                            str(issue["number"]),
                            str(user.get("login") or "local-reviewer"),
                        )
                    except ValueError:
                        pass
                atom_id = str(annotation.get("atomId") or "")
                if atom_id:
                    try:
                        ensure_in_review(atom_id, user, "your-turn")
                    except ValueError:
                        pass
                return self.json_response(
                    HTTPStatus.CREATED,
                    {
                        "number": issue["number"],
                        "url": issue["html_url"],
                        "thread": thread_for_created_issue(issue),
                    },
                )
            if action == "replace-text":
                applied = apply_local_replace(value)
                annotation = applied["annotation"]
                ensure_label(REVIEW_LABEL, "2f6f6a", "Help Review Mode conversation")
                ensure_label(
                    REPLACE_LABEL,
                    "6b7280",
                    "Immediate in-place text replacement (audit only)",
                )
                quote_text = annotation.get("quote") or "whole block"
                issue = gh(
                    "POST",
                    f"/repos/{REPO}/issues",
                    {
                        "title": (
                            f"[Help review] {annotation.get('atomId') or annotation['compositionId']}"
                            f": replace {quote_text[:56]}"
                        ),
                        "body": issue_body(annotation),
                        "labels": [REVIEW_LABEL, REPLACE_LABEL],
                    },
                )
                gh(
                    "PATCH",
                    f"/repos/{REPO}/issues/{issue['number']}",
                    {"state": "closed", "state_reason": "completed"},
                )
                issue["state"] = "closed"
                atom_id = str(annotation.get("atomId") or "")
                if atom_id:
                    try:
                        ensure_in_review(atom_id, user, "your-turn")
                    except ValueError:
                        pass
                return self.json_response(
                    HTTPStatus.CREATED,
                    {
                        "number": issue["number"],
                        "url": issue["html_url"],
                        "thread": thread_for_created_issue(issue),
                        "appliedLocally": True,
                        "afterEdit": bool(applied.get("afterEdit")),
                        "packVersion": applied["packVersion"],
                        "atom": applied["atom"],
                        "block": applied["block"],
                        "beforeQuote": applied["beforeQuote"],
                        "afterQuote": applied["afterQuote"],
                        **(
                            {"diagram": applied["diagram"]}
                            if applied.get("diagram")
                            else {}
                        ),
                    },
                )
            if action == "close-thread":
                number = int(value.get("issueNumber", 0))
                require_review_issue(number)
                gh(
                    "PATCH",
                    f"/repos/{REPO}/issues/{number}",
                    {"state": "closed", "state_reason": "completed"},
                )
                return self.json_response(HTTPStatus.OK, {"ok": True})
            if action == "reply-thread":
                number = int(value.get("issueNumber", 0))
                comment = str(value.get("comment") or "").replace("\0", "").strip()
                if not comment:
                    raise ValueError("comment is required")
                if len(comment) > 8000:
                    raise ValueError("comment is too long")
                issue = require_review_issue(number)
                ensure_label(
                    AWAITING_AGENT_LABEL,
                    "4f6d9a",
                    "The next reply or change belongs to the agent",
                )
                result = gh(
                    "POST",
                    f"/repos/{REPO}/issues/{number}/comments",
                    {"body": comment},
                )
                labels = [
                    label["name"]
                    for label in issue.get("labels", [])
                    if label["name"]
                    not in {READY_LABEL, AWAITING_CARL_LABEL, AWAITING_AGENT_LABEL}
                ]
                labels.append(AWAITING_AGENT_LABEL)
                gh(
                    "PATCH",
                    f"/repos/{REPO}/issues/{number}",
                    {"labels": labels},
                )
                return self.json_response(
                    HTTPStatus.CREATED,
                    {"id": result["id"], "url": result["html_url"]},
                )
            if action == "mark-reviewed" or action == "approve-atom":
                atom = str(value.get("atomId", ""))
                if not ID_RE.fullmatch(atom) or not HASH_RE.fullmatch(
                    str(value.get("contentHash", ""))
                ):
                    raise ValueError("invalid baseline")
                blocks = value.get("blocks")
                if not isinstance(blocks, list) or len(blocks) > 300:
                    raise ValueError("invalid baseline blocks")
                for block in blocks:
                    if not BLOCK_RE.fullmatch(str(block.get("id", ""))) or not HASH_RE.fullmatch(
                        str(block.get("contentHash", ""))
                    ):
                        raise ValueError("invalid baseline block")
                if open_fix_threads_block_approve(atom):
                    return self.json_response(
                        HTTPStatus.CONFLICT,
                        {
                            "error": (
                                "Resolve or delete open Fix this / Ready threads before Approve. "
                                "Discuss may remain."
                            )
                        },
                    )
                baseline = {
                    "atomId": atom,
                    "packVersion": str(value.get("packVersion", ""))[:32],
                    "contentHash": value["contentHash"],
                    "reviewer": user["login"],
                    "blocks": blocks,
                    "status": "approved",
                    "turn": None,
                    "approvedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
                if value.get("atomSnapshot"):
                    baseline["atomSnapshot"] = validate_atom_snapshot(
                        value["atomSnapshot"], atom
                    )
                issue = baseline_issue()
                data = baseline_data(issue)
                data["schemaVersion"] = 2
                data["atoms"][atom] = baseline
                write_baselines(data, issue)
                return self.json_response(
                    HTTPStatus.OK, {"baseline": baseline, "lifecycle": baseline}
                )
            if action == "start-review":
                atom = str(value.get("atomId", ""))
                if not ID_RE.fullmatch(atom):
                    raise ValueError("invalid atomId")
                patch = {"status": "in-review", "turn": "your-turn"}
                pack_version = str(value.get("packVersion") or "")[:32]
                content_hash = str(value.get("contentHash") or "")
                if pack_version:
                    patch["packVersion"] = pack_version
                if HASH_RE.fullmatch(content_hash):
                    patch["contentHash"] = content_hash
                lifecycle = upsert_atom_lifecycle(atom, patch, user)
                return self.json_response(HTTPStatus.OK, {"lifecycle": lifecycle})
            if action == "promote-thread":
                number = int(value.get("issueNumber", 0))
                return self.json_response(
                    HTTPStatus.OK,
                    workflow_cli("promote-thread", str(number)),
                )
            if action == "request-build":
                atom = str(value.get("atomId") or "")
                result = workflow_cli(
                    "request-build",
                    atom,
                    str(user.get("login") or "local-reviewer"),
                )
                if atom and ID_RE.fullmatch(atom):
                    try:
                        upsert_atom_lifecycle(
                            atom,
                            {"status": "in-review", "turn": "waiting-for-agent"},
                            user,
                        )
                    except ValueError:
                        pass
                return self.json_response(HTTPStatus.CREATED, result)
            if action == "cancel-build":
                atom = str(value.get("atomId") or "")
                result = workflow_cli(
                    "cancel-build",
                    atom,
                    str(user.get("login") or "local-reviewer"),
                )
                lifecycle = None
                if atom and ID_RE.fullmatch(atom):
                    try:
                        lifecycle = upsert_atom_lifecycle(
                            atom,
                            {"status": "in-review", "turn": "your-turn"},
                            user,
                        )
                    except ValueError:
                        pass
                if isinstance(result, dict):
                    if lifecycle is not None:
                        result = dict(result)
                        result["lifecycle"] = lifecycle
                return self.json_response(HTTPStatus.OK, result)
            if action == "request-publish":
                atom = str(value.get("atomId") or "")
                return self.json_response(
                    HTTPStatus.CREATED,
                    workflow_cli(
                        "request-publish",
                        atom,
                        str(user.get("login") or "local-reviewer"),
                    ),
                )
            if action == "request-discuss":
                number = int(value.get("issueNumber", 0))
                return self.json_response(
                    HTTPStatus.CREATED,
                    workflow_cli(
                        "request-discuss",
                        str(number),
                        str(user.get("login") or "local-reviewer"),
                    ),
                )
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "unknown action"})
        except Exception as error:  # noqa: BLE001
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": str(error)})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_pack.py")], check=True)
    build_id = write_build_id_files()
    current_user()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Help Review Mode: http://127.0.0.1:{args.port}/atom.html?id=what-myclick-is&review=1")
    print(f"Help build · {build_id}")
    print("Uses the authenticated `gh` account; Ctrl-C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
