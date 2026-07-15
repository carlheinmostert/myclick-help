"""Anchored text replace in Help atom markdown (Review Mode Replace this)."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATOMS = ROOT / "atoms"
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.DOTALL)

# Inline markers that disappear from rendered plain text (approx. md_to_html).
LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
EMPH_RE = re.compile(r"(\*\*|__|\*|_|`)")


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def parse_atom_markdown(path: Path) -> tuple[str, str, str]:
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError(f"bad frontmatter: {path.name}")
    return match.group(1), match.group(2), text


def atom_path(atom_id: str) -> Path:
    path = ATOMS / f"{atom_id}.md"
    if not path.is_file():
        raise ValueError(f"atom source not found: {atom_id}")
    return path


def plain_projection(markdown: str) -> tuple[str, list[int]]:
    """Map rendered-ish plain text back onto markdown character indexes.

    Glossary spans are HTML-only (applied at pack build), so source words stay bare.
    Inline emphasis and links are stripped so quotes from the rendered atom can match.
    """
    plain_chars: list[str] = []
    index_map: list[int] = []
    i = 0
    length = len(markdown)
    while i < length:
        link = LINK_RE.match(markdown, i)
        if link:
            label = link.group(1)
            for offset, ch in enumerate(label):
                plain_chars.append(ch)
                index_map.append(i + 1 + offset)  # inside [label]
            i = link.end()
            continue
        emph = EMPH_RE.match(markdown, i)
        if emph:
            i = emph.end()
            continue
        plain_chars.append(markdown[i])
        index_map.append(i)
        i += 1

    raw = "".join(plain_chars)
    normalized_chars: list[str] = []
    normalized_to_md: list[int] = []
    pending_space = False
    started = False
    for idx, ch in enumerate(raw):
        if ch.isspace():
            if started:
                pending_space = True
            continue
        if pending_space:
            normalized_chars.append(" ")
            normalized_to_md.append(index_map[idx])
            pending_space = False
        normalized_chars.append(ch)
        normalized_to_md.append(index_map[idx])
        started = True
    return "".join(normalized_chars), normalized_to_md


def find_anchored_span(
    markdown: str,
    quote: str,
    prefix: str = "",
    suffix: str = "",
) -> tuple[int, int]:
    """Return inclusive markdown [start, end) for the anchored quote. Fail loud."""
    needle = normalize(quote)
    if not needle:
        raise ValueError("replacement quote is empty")
    plain, index_map = plain_projection(markdown)
    if not plain or not index_map:
        raise ValueError("atom markdown has no replaceable text")

    candidates: list[int] = []
    start = 0
    while True:
        hit = plain.find(needle, start)
        if hit < 0:
            break
        candidates.append(hit)
        start = hit + 1
    if not candidates:
        raise ValueError("selected quote was not found in the atom source")

    norm_prefix = normalize(prefix)
    norm_suffix = normalize(suffix)
    matched: list[int] = []
    for hit in candidates:
        before = plain[:hit].rstrip()
        after = plain[hit + len(needle) :].lstrip()
        prefix_ok = (not norm_prefix) or before.endswith(norm_prefix)
        suffix_ok = (not norm_suffix) or after.startswith(norm_suffix)
        if prefix_ok and suffix_ok:
            matched.append(hit)
    if not matched:
        raise ValueError("selected quote context (prefix/suffix) does not match the atom source")
    if len(matched) > 1 and (norm_prefix or norm_suffix):
        # Still ambiguous even with context — fail loud rather than guess.
        raise ValueError("selected quote matches more than one place in the atom source")
    if len(matched) > 1:
        raise ValueError("selected quote matches more than one place; select with more context")

    hit = matched[0]
    end_plain = hit + len(needle) - 1
    md_start = index_map[hit]
    md_end = index_map[end_plain] + 1
    return md_start, md_end


def preserve_wrapping(original_slice: str, replacement: str) -> str:
    """Keep surrounding emphasis wrappers when the whole slice is wrapped."""
    text = original_slice
    for marker in ("**", "__", "`", "*", "_"):
        width = len(marker)
        if len(text) < 2 * width:
            continue
        if not (text.startswith(marker) and text.endswith(marker)):
            continue
        if replacement.startswith(marker) and replacement.endswith(marker):
            return replacement
        inner = text[width:-width]
        if not inner or inner.startswith(marker) or inner.endswith(marker):
            continue
        return marker + replacement + marker
    return replacement


def apply_anchored_replace(
    markdown: str,
    quote: str,
    replacement: str,
    prefix: str = "",
    suffix: str = "",
) -> str:
    start, end = find_anchored_span(markdown, quote, prefix, suffix)
    original_slice = markdown[start:end]
    next_text = preserve_wrapping(original_slice, replacement)
    if original_slice == next_text:
        raise ValueError("replacement is identical to the current text")
    return markdown[:start] + next_text + markdown[end:]


def plain_projection_html(html: str) -> tuple[str, list[int]]:
    """Map rendered plain text onto HTML character indexes (tags skipped)."""
    plain_chars: list[str] = []
    index_map: list[int] = []
    i = 0
    length = len(html)
    while i < length:
        if html[i] == "<":
            end = html.find(">", i)
            if end < 0:
                break
            i = end + 1
            continue
        plain_chars.append(html[i])
        index_map.append(i)
        i += 1

    raw = "".join(plain_chars)
    normalized_chars: list[str] = []
    normalized_to_html: list[int] = []
    pending_space = False
    started = False
    for idx, ch in enumerate(raw):
        if ch.isspace():
            if started:
                pending_space = True
            continue
        if pending_space:
            normalized_chars.append(" ")
            normalized_to_html.append(index_map[idx])
            pending_space = False
        normalized_chars.append(ch)
        normalized_to_html.append(index_map[idx])
        started = True
    return "".join(normalized_chars), normalized_to_html


def find_anchored_span_html(
    html: str,
    quote: str,
    prefix: str = "",
    suffix: str = "",
) -> tuple[int, int]:
    needle = normalize(quote)
    if not needle:
        raise ValueError("replacement quote is empty")
    plain, index_map = plain_projection_html(html)
    if not plain or not index_map:
        raise ValueError("block HTML has no replaceable text")

    candidates: list[int] = []
    start = 0
    while True:
        hit = plain.find(needle, start)
        if hit < 0:
            break
        candidates.append(hit)
        start = hit + 1
    if not candidates:
        raise ValueError("selected quote was not found in the After block")

    norm_prefix = normalize(prefix)
    norm_suffix = normalize(suffix)
    matched: list[int] = []
    for hit in candidates:
        before = plain[:hit].rstrip()
        after = plain[hit + len(needle) :].lstrip()
        prefix_ok = (not norm_prefix) or before.endswith(norm_prefix)
        suffix_ok = (not norm_suffix) or after.startswith(norm_suffix)
        if prefix_ok and suffix_ok:
            matched.append(hit)
    if not matched:
        raise ValueError("selected quote context (prefix/suffix) does not match the After block")
    if len(matched) > 1:
        raise ValueError("selected quote matches more than one place; select with more context")

    hit = matched[0]
    end_plain = hit + len(needle) - 1
    html_start = index_map[hit]
    html_end = index_map[end_plain] + 1
    return html_start, html_end


def apply_anchored_replace_html(
    html: str,
    quote: str,
    replacement: str,
    prefix: str = "",
    suffix: str = "",
) -> str:
    start, end = find_anchored_span_html(html, quote, prefix, suffix)
    original_slice = html[start:end]
    # Do not preserve HTML wrappers across text-only replacements.
    next_text = str(replacement or "")
    if normalize(original_slice) == normalize(next_text) and original_slice == next_text:
        raise ValueError("replacement is identical to the current text")
    if not next_text:
        raise ValueError("replacement text is required")
    return html[:start] + next_text + html[end:]


_BLOCK_HTML_RE = re.compile(
    r"(<(?P<tag>p|h[1-3]|li|td|th)(?P<attrs>[^>]*\sdata-help-block-id=\"(?P<id>[^\"]+)\"[^>]*)>)"
    r"(?P<inner>.*?)"
    r"(</(?P=tag)>)",
    re.DOTALL | re.IGNORECASE,
)


def replace_in_after_atom_html(
    body_html: str,
    block_id: str,
    quote: str,
    replacement: str,
    prefix: str = "",
    suffix: str = "",
) -> tuple[str, str, str]:
    """Replace quote inside one After-atom block.

    Returns (bodyHtml, newPlainSnapshot, newBlockContentHash).
    """
    matches = list(_BLOCK_HTML_RE.finditer(body_html))
    target = next((match for match in matches if match.group("id") == block_id), None)
    if not target:
        raise ValueError(f"block not found in After atom body: {block_id}")
    updated_inner = apply_anchored_replace_html(
        target.group("inner"), quote, replacement, prefix, suffix
    )
    plain = normalize(re.sub(r"<[^>]+>", "", updated_inner))
    new_hash = hashlib.sha256(plain.encode("utf-8")).hexdigest()
    attrs = target.group("attrs")
    if re.search(r'data-help-content-hash="[^"]*"', attrs):
        attrs = re.sub(
            r'data-help-content-hash="[^"]*"',
            f'data-help-content-hash="{new_hash}"',
            attrs,
            count=1,
        )
    else:
        attrs = attrs + f' data-help-content-hash="{new_hash}"'
    opening = "<" + target.group("tag") + attrs + ">"
    closing = "</" + target.group("tag") + ">"
    updated_block = opening + updated_inner + closing
    updated_body = body_html[: target.start()] + updated_block + body_html[target.end() :]
    return updated_body, plain, new_hash


def replace_in_atom_file(
    atom_id: str,
    quote: str,
    replacement: str,
    prefix: str = "",
    suffix: str = "",
) -> dict:
    """Edit atoms/<id>.md in place. Returns before/after paths metadata."""
    path = atom_path(atom_id)
    frontmatter, body, original = parse_atom_markdown(path)
    updated_body = apply_anchored_replace(body, quote, replacement, prefix, suffix)
    updated = f"---\n{frontmatter}\n---\n\n{updated_body.strip()}\n"
    if updated == original:
        raise ValueError("replacement did not change the atom source")
    path.write_text(updated, encoding="utf-8")
    return {
        "atomId": atom_id,
        "path": str(path.relative_to(ROOT)),
        "beforeQuote": normalize(quote),
        "afterQuote": normalize(replacement),
    }


_DIAGRAM_ALT_RE = re.compile(
    r'^(?P<head>alt:\s*)(?P<q>["\'])(?P<alt>.*?)(?P=q)\s*$',
    re.MULTILINE,
)


def diagram_hotspots_path(diagram_id: str) -> Path:
    path = ROOT / "assets" / "diagrams" / f"{diagram_id}.hotspots.yaml"
    if not path.is_file():
        raise ValueError(f"diagram hotspots not found: {diagram_id}")
    return path


def replace_in_diagram_alt(
    diagram_id: str,
    quote: str,
    replacement: str,
    prefix: str = "",
    suffix: str = "",
) -> dict:
    """Edit the quoted `alt` caption in assets/diagrams/<id>.hotspots.yaml."""
    path = diagram_hotspots_path(diagram_id)
    original = path.read_text(encoding="utf-8")
    match = _DIAGRAM_ALT_RE.search(original)
    if not match:
        raise ValueError("diagram hotspots missing a quoted alt caption")
    alt = match.group("alt")
    updated_alt = apply_anchored_replace(alt, quote, replacement, prefix, suffix)
    orig_q = match.group("q")
    if orig_q == '"' and '"' not in updated_alt:
        q = '"'
    elif orig_q == "'" and "'" not in updated_alt:
        q = "'"
    elif '"' not in updated_alt:
        q = '"'
    elif "'" not in updated_alt:
        q = "'"
    else:
        raise ValueError("replacement would break the diagram caption quoting")
    line = f"{match.group('head')}{q}{updated_alt}{q}"
    updated = original[: match.start()] + line + original[match.end() :]
    if updated == original:
        raise ValueError("replacement did not change the diagram caption")
    path.write_text(updated, encoding="utf-8")
    return {
        "diagramId": diagram_id,
        "path": str(path.relative_to(ROOT)),
        "beforeQuote": normalize(quote),
        "afterQuote": normalize(replacement),
    }
