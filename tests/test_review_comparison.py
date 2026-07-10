import unittest

from scripts.record_review_comparison import atom_snapshot, preview_allowed
from scripts.local_review_server import validate_comparison_metadata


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

    def test_local_server_accepts_new_atom_not_present_before(self):
        empty_atom = {
            "id": "navigating-the-app",
            "title": "Navigating the app",
            "summary": "Not present in your reviewed version.",
            "hubs": ["getting-oriented"],
            "bodyHtml": "<p>Not present in your reviewed version.</p>",
            "contentHash": "a" * 64,
            "blocks": [],
        }
        metadata = validate_comparison_metadata(
            {
                "schemaVersion": 1,
                "batchId": "new-atom-review",
                "atomId": "navigating-the-app",
                "issueNumber": 16,
                "pullRequest": {
                    "number": 15,
                    "url": "https://github.com/carlheinmostert/myclick-help/pull/15",
                },
                "preview": {
                    "baseUrl": "https://myclick-new-atom-carlheinmosterts-projects.vercel.app",
                    "packUrl": "https://myclick-new-atom-carlheinmosterts-projects.vercel.app/help/pack/pack.json",
                    "packSha256": "b" * 64,
                },
                "commits": {"base": "c" * 40, "head": "d" * 40},
                "before": {"source": "not-present", "atom": empty_atom},
                "after": {"atom": empty_atom},
                "createdAt": "2026-07-10T08:00:00.000Z",
            }
        )
        self.assertEqual(metadata["before"]["source"], "not-present")


if __name__ == "__main__":
    unittest.main()
