from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NavigationAtomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pack = json.loads(
            (ROOT / "dist" / "pack" / "pack.json").read_text(encoding="utf-8")
        )
        cls.atom = next(
            atom for atom in cls.pack["atoms"] if atom["id"] == "navigating-the-app"
        )

    def test_atom_is_ordered_immediately_after_first_open(self) -> None:
        hub = next(
            hub for hub in self.pack["hubs"] if hub["id"] == "getting-oriented"
        )
        first_open = hub["atomIds"].index("first-open")
        self.assertEqual(hub["atomIds"][first_open + 1], "navigating-the-app")
        article = next(
            article
            for article in self.pack["articles"]
            if article["id"] == "getting-started"
        )
        first_open = article["atomIds"].index("first-open")
        self.assertEqual(article["atomIds"][first_open + 1], "navigating-the-app")

    def test_atom_has_broad_orientation_metadata_and_two_diagrams(self) -> None:
        self.assertEqual(
            self.atom["screens"],
            ["home", "camera", "light-table", "stream", "settings", "help"],
        )
        self.assertEqual(
            set(self.atom["roles"]),
            {"new", "member", "photographer", "receiver", "guardian", "school-staff"},
        )
        self.assertEqual(
            self.atom["diagrams"],
            ["app-navigation-ring", "floating-toolbar-anatomy"],
        )
        diagram_ids = {diagram["id"] for diagram in self.pack["diagrams"]}
        self.assertTrue(set(self.atom["diagrams"]).issubset(diagram_ids))

    def test_copy_is_founder_length_and_rejects_retired_navigation_models(self) -> None:
        source = (ROOT / "atoms" / "navigating-the-app.md").read_text(encoding="utf-8")
        body = source.split("---", 2)[2]
        words = re.findall(r"\b[\w’'-]+\b", re.sub(r"\[[^\]]+\]\([^)]+\)", "", body))
        self.assertGreaterEqual(len(words), 400)
        self.assertLessEqual(len(words), 600)
        lower = body.lower()
        self.assertNotIn("cross-drag", lower)
        self.assertNotIn("drill-in", lower)
        self.assertNotIn("drill-out", lower)
        self.assertNotIn("depth breadcrumb", lower)
        self.assertNotIn("top nav chip", lower)
        self.assertIn("no edge-swipe navigation", lower)
        self.assertNotIn("viewfinder chip", lower)
        self.assertIn("my clicks", lower)
        self.assertIn("{{diagram:app-navigation-ring}}", source)
        self.assertLess(
            source.index("{{diagram:app-navigation-ring}}"),
            source.index("## Bean handles show the next room"),
        )
        self.assertGreater(
            source.index("{{diagram:app-navigation-ring}}"),
            source.index("three main rooms"),
        )

    def test_bean_handle_glossary_and_icon_ship_in_pack(self) -> None:
        term = next(term for term in self.pack["glossary"] if term["id"] == "bean-handles")
        self.assertEqual(term["atomId"], "navigating-the-app")
        self.assertEqual(term["iconId"], "bean-handles")
        icon = next(
            icon for icon in self.pack["conceptIcons"] if icon["id"] == "bean-handles"
        )
        self.assertEqual(icon["appSource"], "PeanutHandle")
        self.assertEqual(icon["webRelationship"], "adaptation")


if __name__ == "__main__":
    unittest.main()
