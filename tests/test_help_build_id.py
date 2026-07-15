"""Tests for Help build-id stamping / cache-bust HTML."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from help_build_id import build_label_html, stamp_help_html  # noqa: E402


SAMPLE = """<!DOCTYPE html>
<html lang="en">
<head>
  <link rel="stylesheet" href="help-theme.css" />
  <script src="build-id.js"></script>
</head>
<body>
  <main>Hello</main>
  <script src="app.js"></script>
  <script src="review-core.js"></script>
  <script src="review.js"></script>
</body>
</html>
"""


class StampHelpHtmlTests(unittest.TestCase):
    def test_inlines_label_and_fingerprints_assets(self) -> None:
        bid = "0.5.0+52f3346"
        stamped = stamp_help_html(SAMPLE, bid)
        self.assertIn(build_label_html(bid), stamped)
        self.assertIn('window.__HELP_BUILD__="0.5.0+52f3346"', stamped)
        self.assertIn('href="help-theme.css?v=0.5.0%2B52f3346"', stamped)
        self.assertIn('src="app.js?v=0.5.0%2B52f3346"', stamped)
        self.assertIn('src="review.js?v=0.5.0%2B52f3346"', stamped)
        self.assertIn('src="review-core.js?v=0.5.0%2B52f3346"', stamped)
        self.assertIn('src="build-id.js?v=0.5.0%2B52f3346"', stamped)

    def test_replaces_existing_label(self) -> None:
        html = SAMPLE.replace(
            "<body>",
            '<body>\n  <div id="help-build-label" class="help-build-label">old</div>',
        )
        stamped = stamp_help_html(html, "1.0.0+abc")
        self.assertIn("Help build · 1.0.0+abc", stamped)
        self.assertNotIn(">old<", stamped)
        self.assertEqual(stamped.count('id="help-build-label"'), 1)


if __name__ == "__main__":
    unittest.main()
