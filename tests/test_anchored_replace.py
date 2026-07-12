#!/usr/bin/env python3
"""Tests for Review Mode anchored markdown replace."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import anchored_replace  # noqa: E402


class AnchoredReplaceTests(unittest.TestCase):
    def test_plain_projection_strips_emphasis_and_links(self) -> None:
        plain, index_map = anchored_replace.plain_projection(
            "See **Clicks** and [docs](https://example.com)."
        )
        self.assertEqual(plain, "See Clicks and docs.")
        self.assertEqual(len(plain), len(index_map))

    def test_replace_preserves_bold_wrappers(self) -> None:
        md = "Faces **myClick** recognises stay clear."
        out = anchored_replace.apply_anchored_replace(md, "myClick", "the app")
        self.assertEqual(out, "Faces **the app** recognises stay clear.")

    def test_prefix_disambiguates_duplicate_quotes(self) -> None:
        md = "Click once. Later Click again."
        out = anchored_replace.apply_anchored_replace(
            md, "Click", "Tap", prefix="Later", suffix="again"
        )
        self.assertEqual(out, "Click once. Later Tap again.")

    def test_replace_in_after_atom_html_updates_hash(self) -> None:
        html = (
            '<p data-help-block-id="b-abc" data-help-content-hash="x">'
            "Use the tab bar to move around the app.</p>"
        )
        body, plain, digest = anchored_replace.replace_in_after_atom_html(
            html, "b-abc", "the app", "the application"
        )
        self.assertIn("the application", body)
        self.assertNotIn("around the app.<", body)
        self.assertEqual(plain, "Use the tab bar to move around the application.")
        self.assertEqual(len(digest), 64)
        self.assertIn(digest, body)

    def test_missing_quote_fails_loud(self) -> None:
        with self.assertRaisesRegex(ValueError, "not found"):
            anchored_replace.apply_anchored_replace("Hello world", "goodbye", "x")

    def test_ambiguous_quote_fails_loud(self) -> None:
        with self.assertRaisesRegex(ValueError, "more than one"):
            anchored_replace.apply_anchored_replace("Click and Click", "Click", "Tap")

    def test_replace_in_atom_file_writes_body(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            atoms = Path(tmp) / "atoms"
            atoms.mkdir()
            path = atoms / "demo.md"
            path.write_text(
                "---\nid: demo\ntitle: Demo\nhubs: [getting-oriented]\n---\n\n"
                "The chip shows every active Click.\n",
                encoding="utf-8",
            )
            with mock.patch.object(anchored_replace, "ATOMS", atoms), mock.patch.object(
                anchored_replace, "ROOT", Path(tmp)
            ):
                result = anchored_replace.replace_in_atom_file(
                    "demo",
                    "every active Click",
                    "every trusted Click",
                )
            updated = path.read_text(encoding="utf-8")
            self.assertIn("every trusted Click", updated)
            self.assertNotIn("every active Click", updated)
            self.assertEqual(result["afterQuote"], "every trusted Click")

    def test_replace_in_diagram_alt(self):
        with tempfile.TemporaryDirectory() as tmp:
            diagrams = Path(tmp) / "assets" / "diagrams"
            diagrams.mkdir(parents=True)
            path = diagrams / "demo.hotspots.yaml"
            path.write_text(
                'alt: "A Click groups people and a recognition roster."\n'
                "diagramId: demo\n"
                "hotspots: []\n",
                encoding="utf-8",
            )
            with mock.patch.object(anchored_replace, "ROOT", Path(tmp)):
                result = anchored_replace.replace_in_diagram_alt(
                    "demo",
                    "recognition roster",
                    "trusted roster",
                )
            updated = path.read_text(encoding="utf-8")
            self.assertIn("trusted roster", updated)
            self.assertNotIn("recognition roster", updated)
            self.assertEqual(result["afterQuote"], "trusted roster")


if __name__ == "__main__":
    unittest.main()
