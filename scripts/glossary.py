"""Load glossary.yaml and wrap known terms in Help HTML at pack build time."""

from __future__ import annotations

import re
from html import escape
from pathlib import Path

from help_yaml import safe_load

ROOT = Path(__file__).resolve().parents[1]
GLOSSARY_PATH = ROOT / "glossary.yaml"

_SKIP_TAGS = frozenset({"a", "code", "pre", "script", "style", "button", "textarea"})
_TAG_RE = re.compile(r"</?([a-zA-Z][\w:-]*)(?:\s[^>]*)?/?>")
_GLOSSARY_OPEN_RE = re.compile(
    r'^<span\b[^>]*\bclass=(["\'])[^"\']*\bglossary-term\b[^"\']*\1',
    re.I,
)


def load_glossary(path: Path | None = None) -> list[dict]:
    p = path or GLOSSARY_PATH
    if not p.exists():
        return []
    data = safe_load(p.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError("glossary.yaml root must be a mapping")
    terms = data.get("terms") or []
    if not isinstance(terms, list):
        raise ValueError("glossary.yaml terms must be a list")
    out: list[dict] = []
    for t in terms:
        if not isinstance(t, dict):
            raise ValueError("glossary term must be a mapping")
        tid = t.get("id")
        forms = t.get("forms") or []
        definition = (t.get("definition") or "").strip()
        if not tid or not forms or not definition:
            raise ValueError(f"glossary term missing id/forms/definition: {t!r}")
        if not isinstance(forms, list) or not all(
            isinstance(f, str) and f.strip() for f in forms
        ):
            raise ValueError(f"glossary term {tid!r}: forms must be non-empty strings")
        entry: dict = {
            "id": str(tid),
            "forms": [f.strip() for f in forms],
            "definition": definition,
        }
        if t.get("atomId"):
            entry["atomId"] = str(t["atomId"])
        if t.get("articleId"):
            entry["articleId"] = str(t["articleId"])
        if t.get("iconId"):
            entry["iconId"] = str(t["iconId"])
        if t.get("iconRequired") is not None:
            entry["iconRequired"] = bool(t["iconRequired"])
        # `coined` marks a Help-only word for a surface the app does not label. The
        # shell says so in the popup, so a reader never goes hunting the screen for
        # a control called "film strip". Absent means "unmarked", not "app label".
        if t.get("coined") is not None:
            entry["coined"] = bool(t["coined"])
        out.append(entry)
    return out


def _form_regex(form: str) -> str:
    if re.fullmatch(r"[\w]+", form):
        return r"\b" + re.escape(form) + r"\b"
    parts = [re.escape(p) for p in form.split()]
    return r"\b" + r"\s+".join(parts) + r"\b"


def _compile_forms(terms: list[dict]) -> tuple[re.Pattern[str], list[str]]:
    """Longest forms first so multi-word phrases win over short tokens."""
    pairs: list[tuple[str, str]] = []
    for t in terms:
        for form in t["forms"]:
            pairs.append((form, t["id"]))
    pairs.sort(key=lambda x: len(x[0]), reverse=True)
    alts: list[str] = []
    ids: list[str] = []
    for i, (form, tid) in enumerate(pairs):
        alts.append(f"(?P<g{i}>{_form_regex(form)})")
        ids.append(tid)
    return re.compile("|".join(alts)), ids


def _wrap_text(
    text: str, mega: re.Pattern[str], ids: list[str], terms: list[dict]
) -> str:
    if not text:
        return text

    def repl(m: re.Match[str]) -> str:
        tid = ""
        for name, val in m.groupdict().items():
            if val is not None and name.startswith("g"):
                tid = ids[int(name[1:])]
                break
        matched = m.group(0)
        term = next((t for t in terms if t["id"] == tid), None)
        icon_attr = ""
        if term and term.get("iconId"):
            icon_attr = f' data-icon-id="{escape(term["iconId"], quote=True)}"'
        return (
            f'<span class="glossary-term" tabindex="0" role="button" '
            f'data-glossary-id="{escape(tid, quote=True)}"{icon_attr}>{matched}</span>'
        )

    return mega.sub(repl, text)


def apply_glossary(html: str, terms: list[dict] | None = None) -> str:
    """Wrap glossary forms in HTML text nodes; skip links, code, existing terms."""
    if terms is None:
        terms = load_glossary()
    if not terms or not html:
        return html
    mega, ids = _compile_forms(terms)
    out: list[str] = []
    skip_stack: list[str] = []
    pos = 0
    for m in _TAG_RE.finditer(html):
        text = html[pos : m.start()]
        if text:
            out.append(text if skip_stack else _wrap_text(text, mega, ids, terms))
        tag = m.group(0)
        name = m.group(1).lower()
        out.append(tag)
        closing = tag.startswith("</")
        self_close = tag.endswith("/>") or name in {
            "br",
            "hr",
            "img",
            "meta",
            "link",
            "input",
        }
        if closing:
            if skip_stack and skip_stack[-1] == name:
                skip_stack.pop()
        elif not self_close:
            enter_skip = name in _SKIP_TAGS or (
                name == "span" and _GLOSSARY_OPEN_RE.match(tag) is not None
            )
            if enter_skip:
                skip_stack.append(name)
        pos = m.end()
    trailing = html[pos:]
    if trailing:
        out.append(trailing if skip_stack else _wrap_text(trailing, mega, ids, terms))
    return "".join(out)


def glossary_for_pack(terms: list[dict] | None = None) -> list[dict]:
    if terms is None:
        terms = load_glossary()
    return terms
