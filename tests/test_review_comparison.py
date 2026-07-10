import unittest

from scripts.record_review_comparison import atom_snapshot, preview_allowed


class ReviewComparisonTests(unittest.TestCase):
    def test_atom_snapshot_keeps_full_atom_and_block_text(self):
        pack = {
            "atoms": [
                {
                    "id": "one",
                    "title": "One",
                    "summary": "Summary",
                    "hubs": ["start"],
                    "bodyHtml": (
                        '<p data-help-block-id="b-111111111111" '
                        'data-help-content-hash="'
                        + "a" * 64
                        + '">Complete <strong>block</strong>.</p>'
                    ),
                    "contentHash": "b" * 64,
                    "blocks": [
                        {
                            "id": "b-111111111111",
                            "tag": "p",
                            "contentHash": "a" * 64,
                        }
                    ],
                }
            ],
            "diagrams": [],
        }
        snapshot = atom_snapshot(pack, "one")
        self.assertEqual(snapshot["blocks"][0]["snapshot"], "Complete block.")
        self.assertEqual(snapshot["bodyHtml"], pack["atoms"][0]["bodyHtml"])

    def test_preview_allowlist_rejects_ssrf_shapes(self):
        self.assertTrue(
            preview_allowed(
                "https://myclick-abc-carlheinmosterts-projects.vercel.app/help/pack/pack.json",
                True,
            )
        )
        self.assertFalse(
            preview_allowed("https://myclick.camera.evil.test/help/pack/pack.json", True)
        )
        self.assertFalse(preview_allowed("http://127.0.0.1/private"))


if __name__ == "__main__":
    unittest.main()
