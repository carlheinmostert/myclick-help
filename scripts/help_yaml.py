#!/usr/bin/env python3
"""Indentation YAML subset for myclick-help (stdlib). Good enough for our files."""

from __future__ import annotations

from typing import Any, List, Optional, Tuple


def _strip_comment(s: str) -> str:
    if s.startswith('"') or s.startswith("'"):
        return s
    if " #" in s:
        return s.split(" #", 1)[0].rstrip()
    return s


def _scalar(raw: str) -> Any:
    s = _strip_comment(raw.strip())
    if not s:
        return ""
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        return s[1:-1]
    if s in ("true", "True"):
        return True
    if s in ("false", "False"):
        return False
    if s in ("null", "Null", "~"):
        return None
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        items = []
        buf = ""
        q = None
        for ch in inner + ",":
            if q:
                buf += ch if ch != q else ch
                if ch == q:
                    q = None
                continue
            if ch in "\"'":
                q = ch
                buf += ch
                continue
            if ch == ",":
                piece = buf.strip()
                if piece:
                    items.append(_scalar(piece))
                buf = ""
                continue
            buf += ch
        return items
    if s.isdigit() or (s[0] == "-" and s[1:].isdigit()):
        return int(s)
    try:
        if "." in s or "e" in s.lower():
            return float(s)
    except ValueError:
        pass
    return s


class _Line:
    __slots__ = ("indent", "text")

    def __init__(self, indent: int, text: str) -> None:
        self.indent = indent
        self.text = text


def _lines(text: str) -> List[_Line]:
    out: List[_Line] = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        out.append(_Line(indent, raw.strip()))
    return out


def safe_load(text: str) -> Any:
    lines = _lines(text)
    if not lines:
        return {}
    value, _ = _parse(lines, 0, 0)
    return value


def _parse(lines: List[_Line], idx: int, min_indent: int) -> Tuple[Any, int]:
    if idx >= len(lines) or lines[idx].indent < min_indent:
        return None, idx
    if lines[idx].text.startswith("- "):
        return _parse_list(lines, idx, lines[idx].indent)
    return _parse_map(lines, idx, lines[idx].indent)


def _parse_map(lines: List[_Line], idx: int, indent: int) -> Tuple[dict, int]:
    result: dict[str, Any] = {}
    while idx < len(lines):
        line = lines[idx]
        if line.indent != indent or line.text.startswith("- "):
            break
        if ":" not in line.text:
            raise ValueError(f"expected key:value, got {line.text!r}")
        key, _, rest = line.text.partition(":")
        key = key.strip()
        rest = rest.strip()
        idx += 1
        if rest:
            result[key] = _scalar(rest)
            continue
        if idx >= len(lines) or lines[idx].indent <= indent:
            result[key] = {}
            continue
        child, idx = _parse(lines, idx, indent + 1)
        result[key] = child if child is not None else {}
    return result, idx


def _parse_list(lines: List[_Line], idx: int, indent: int) -> Tuple[list, int]:
    items: list[Any] = []
    while idx < len(lines):
        line = lines[idx]
        if line.indent != indent or not line.text.startswith("- "):
            break
        body = line.text[2:]
        idx += 1
        if ":" in body:
            key, _, rest = body.partition(":")
            key = key.strip()
            rest = rest.strip()
            obj: dict[str, Any] = {}
            if rest:
                obj[key] = _scalar(rest)
            else:
                if idx < len(lines) and lines[idx].indent > indent:
                    child, idx = _parse(lines, idx, indent + 1)
                    obj[key] = child if child is not None else {}
                else:
                    obj[key] = {}
            # Sibling keys of this list item (indent > list indent, not a new "- ")
            while idx < len(lines) and lines[idx].indent > indent and not lines[idx].text.startswith(
                "- "
            ):
                # parse one map at the sibling key indent
                more, idx = _parse_map(lines, idx, lines[idx].indent)
                obj.update(more)
            items.append(obj)
        else:
            items.append(_scalar(body))
            # Rare: nested block under scalar list item — ignore for our corpus
    return items, idx
