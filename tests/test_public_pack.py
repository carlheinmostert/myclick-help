from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PublicPackBoundaryTests(unittest.TestCase):
    def test_pack_has_structure_but_no_private_review_state(self) -> None:
        pack_path = ROOT / "dist" / "pack" / "pack.json"
        raw = pack_path.read_text(encoding="utf-8")
        pack = json.loads(raw)
        self.assertEqual(pack["schemaVersion"], 2)
        self.assertTrue(pack["atoms"][0]["blocks"])
        for private_marker in (
            "myclick-help-review:v1",
            "help-review:",
            "Reviewer baselines",
            '"reviewer"',
            '"issueNumber"',
        ):
            self.assertNotIn(private_marker, raw)


if __name__ == "__main__":
    unittest.main()
