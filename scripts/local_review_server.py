#!/usr/bin/env python3
"""Serve Help with the live Review API contract, backed by local `gh` auth."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
REPO = "carlheinmostert/myclick-help"
REVIEW_LABEL = "help-review"
SYSTEM_LABEL = "help-review:system"
READY_LABEL = "help-review:ready"
AWAITING_CARL_LABEL = "help-review:awaiting-carl"
AWAITING_AGENT_LABEL = "help-review:awaiting-agent"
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
}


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
    required = (
        "compositionId",
        "blockId",
        "packVersion",
        "contentHash",
        "originalSnapshot",
        "comment",
    )
    for key in required:
        if not isinstance(value.get(key), str) or not value[key].strip():
            raise ValueError(f"{key} is required")
    if not ID_RE.fullmatch(value["compositionId"]):
        raise ValueError("invalid compositionId")
    if not BLOCK_RE.fullmatch(value["blockId"]):
        raise ValueError("invalid blockId")
    if not HASH_RE.fullmatch(value["contentHash"]):
        raise ValueError("invalid contentHash")
    if value.get("type", "fix-this") not in {"fix-this", "discuss-this"}:
        raise ValueError("invalid annotation type")
    limits = {
        "quote": 4000,
        "prefix": 256,
        "suffix": 256,
        "mediaIdentity": 256,
        "originalSnapshot": 16000,
        "comment": 8000,
        "pageUrl": 2048,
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
    if value.get("atomSnapshot"):
        clean["atomSnapshot"] = validate_atom_snapshot(
            value["atomSnapshot"], clean.get("atomId")
        )
    return clean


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
    if value.get("diagramSnapshot"):
        clean["diagramSnapshot"] = value["diagramSnapshot"]
    return clean


def review_target_metadata(
    value: dict, expected_id: str, allowed_hubs: set[str] | None = None
) -> dict:
    allowed = allowed_hubs or ALLOWED_HUB_IDS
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
    return {"id": atom["id"], "title": atom["title"], "hubs": hubs}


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


def issue_list(composition: str) -> list[dict]:
    issues = gh_pages(
        f"/repos/{REPO}/issues?state=all&labels={quote(REVIEW_LABEL)}",
    )
    output = []
    for issue in issues:
        annotation = parse_annotation(issue.get("body") or "")
        if not annotation or annotation.get("compositionId") != composition:
            continue
        annotation["comment"] = parse_reviewer_note(issue.get("body") or "")
        comments = gh_pages(
            f"/repos/{REPO}/issues/{issue['number']}/comments",
        )
        comparisons = [
            metadata
            for comment in comments
            if (metadata := parse_comparison_metadata(comment.get("body") or ""))
            and metadata["issueNumber"] == issue["number"]
        ]
        labels = {label["name"] for label in issue.get("labels", [])}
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
        output.append(
            {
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
                "comparison": comparisons[-1] if comparisons else None,
                "annotation": annotation,
                "comments": [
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
                        comments, key=lambda item: item.get("created_at") or ""
                    )
                ],
            }
        )
    return output


def comparison_for_issue(number: int) -> dict:
    issue = require_review_issue(number)
    annotation = parse_annotation(issue.get("body") or "") or {}
    comments = gh_pages(f"/repos/{REPO}/issues/{number}/comments")
    comparisons = [
        metadata
        for comment in comments
        if (metadata := parse_comparison_metadata(comment.get("body") or ""))
        and metadata["issueNumber"] == number
        and metadata["atomId"] == annotation.get("atomId")
    ]
    if not comparisons:
        raise RuntimeError(
            "This Ready-for-review thread has no durable comparison snapshot. "
            "Re-run help-handle-comments."
        )
    threads = issue_list(annotation["compositionId"])
    return {
        "comparison": comparisons[-1],
        "thread": next(
            (thread for thread in threads if thread["number"] == number), None
        ),
    }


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
        and annotation.get("type") in {"fix-this", "discuss-this"}
    )
    valid_type = bool(
        annotation
        and (
            (
                annotation.get("type") == "fix-this"
                and "help-review:fix-this" in labels
            )
            or (
                annotation.get("type") == "discuss-this"
                and "help-review:discuss-this" in labels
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
        return {"schemaVersion": 1, "atoms": {}}
    try:
        value = json.loads(issue.get("body") or "")
        return value if value.get("schemaVersion") == 1 else {"schemaVersion": 1, "atoms": {}}
    except (json.JSONDecodeError, AttributeError):
        return {"schemaVersion": 1, "atoms": {}}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB), **kwargs)

    def json_response(self, status: int, value: object) -> None:
        payload = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store, private")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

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
                data = baseline_data(baseline_issue())
                return self.json_response(
                    HTTPStatus.OK,
                    {
                        "threads": issue_list(composition),
                        "baseline": data["atoms"].get(atom),
                    },
                )
            if action == "dashboard":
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
                    if ownership["awaitingCarl"]:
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
                            else annotation.get("atomSnapshot")
                        )
                        try:
                            target_atom = review_target_metadata(
                                snapshot, annotation["atomId"]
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
            if action == "create-thread":
                annotation = validate_annotation(value)
                ensure_label(REVIEW_LABEL, "2f6f6a", "Help Review Mode conversation")
                type_label = (
                    "help-review:discuss-this"
                    if annotation["type"] == "discuss-this"
                    else "help-review:fix-this"
                )
                ensure_label(type_label, "b45a2a", "Help review annotation type")
                ensure_label(
                    AWAITING_AGENT_LABEL,
                    "4f6d9a",
                    "The next reply or change belongs to the agent",
                )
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
                        "labels": [REVIEW_LABEL, type_label, AWAITING_AGENT_LABEL],
                    },
                )
                return self.json_response(
                    HTTPStatus.CREATED,
                    {"number": issue["number"], "url": issue["html_url"]},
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
            if action == "mark-reviewed":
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
                issue = baseline_issue()
                data = baseline_data(issue)
                baseline = {
                    "atomId": atom,
                    "packVersion": str(value.get("packVersion", ""))[:32],
                    "contentHash": value["contentHash"],
                    "reviewer": user["login"],
                    "blocks": blocks,
                }
                if value.get("atomSnapshot"):
                    baseline["atomSnapshot"] = validate_atom_snapshot(
                        value["atomSnapshot"], atom
                    )
                data["atoms"][atom] = baseline
                ensure_label(SYSTEM_LABEL, "6b7280", "Help Review Mode internal state")
                if issue:
                    gh(
                        "PATCH",
                        f"/repos/{REPO}/issues/{issue['number']}",
                        {"body": json.dumps(data, indent=2)},
                    )
                else:
                    gh(
                        "POST",
                        f"/repos/{REPO}/issues",
                        {
                            "title": "[Help review] Reviewer baselines",
                            "body": json.dumps(data, indent=2),
                            "labels": [SYSTEM_LABEL],
                        },
                    )
                return self.json_response(HTTPStatus.OK, {"baseline": baseline})
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "unknown action"})
        except Exception as error:  # noqa: BLE001
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": str(error)})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_pack.py")], check=True)
    current_user()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Help Review Mode: http://127.0.0.1:{args.port}/atom.html?id=what-myclick-is&review=1")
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
