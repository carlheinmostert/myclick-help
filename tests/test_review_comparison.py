import json
import unittest
from pathlib import Path

from scripts.record_review_comparison import (
    atom_snapshot,
    not_present_snapshot,
    preview_allowed,
)
from scripts.local_review_server import (
    ALLOWED_HUB_IDS,
    comparison_child_annotation,
    review_target_metadata,
    validate_comparison_metadata,
    visible_review_comments,
)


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

    def test_review_target_metadata_requires_a_current_manifest_hub(self):
        atom = {
            "id": "navigating-the-app",
            "title": "Navigating the app",
            "summary": "Move around myClick.",
            "hubs": ["getting-oriented"],
            "bodyHtml": "",
            "contentHash": "a" * 64,
            "blocks": [],
        }
        self.assertEqual(
            review_target_metadata(atom, "navigating-the-app"),
            {
                "id": "navigating-the-app",
                "title": "Navigating the app",
                "hubs": ["getting-oriented"],
                "articles": [],
            },
        )
        self.assertIn("getting-oriented", ALLOWED_HUB_IDS)
        atom["hubs"] = ["getting-oriented", "not-current"]
        with self.assertRaisesRegex(ValueError, "current Help hub"):
            review_target_metadata(atom, "navigating-the-app")

    def test_review_api_hub_allowlist_matches_built_manifest(self):
        pack = json.loads(
            (Path(__file__).parents[1] / "dist/pack/pack.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(
            ALLOWED_HUB_IDS,
            {hub["id"] for hub in pack["hubs"]},
        )

    def test_not_present_snapshot_keeps_new_atom_target_metadata(self):
        after = {
            "id": "navigating-the-app",
            "title": "Navigating the app",
            "summary": "Move around myClick.",
            "hubs": ["getting-oriented"],
            "bodyHtml": "<p>Use the tab bar.</p>",
            "contentHash": "a" * 64,
            "blocks": [],
        }
        before = not_present_snapshot(after)
        self.assertEqual(before["id"], after["id"])
        self.assertEqual(before["title"], after["title"])
        self.assertEqual(before["hubs"], after["hubs"])
        self.assertEqual(before["summary"], "Not present in your reviewed version.")
        self.assertEqual(before["blocks"], [])

    def test_local_server_derives_comparison_child_from_after_snapshot(self):
        after = {
            "id": "navigating-the-app",
            "title": "Navigating the app",
            "summary": "Move around myClick.",
            "hubs": ["getting-oriented"],
            "bodyHtml": "",
            "contentHash": "a" * 64,
            "blocks": [
                {
                    "id": "b-123456789abc",
                    "tag": "p",
                    "contentHash": "b" * 64,
                    "snapshot": "Use the tab bar.",
                }
            ],
        }
        comparison = validate_comparison_metadata(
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
                    "packSha256": "c" * 64,
                },
                "commits": {"base": "d" * 40, "head": "e" * 40},
                "before": {
                    "source": "not-present",
                    "atom": {
                        **after,
                        "bodyHtml": "",
                        "contentHash": "f" * 64,
                        "blocks": [],
                    },
                },
                "after": {"atom": after},
                "createdAt": "2026-07-10T08:00:00.000Z",
            }
        )
        annotation = comparison_child_annotation(
            {
                "parentIssueNumber": 16,
                "comparisonSide": "after",
                "atomId": "navigating-the-app",
                "blockId": "b-123456789abc",
                "quote": "tab bar",
                "type": "fix-this",
                "comment": "Clarify this.",
            },
            comparison,
        )
        self.assertEqual(annotation["originalSnapshot"], "Use the tab bar.")
        self.assertEqual(annotation["reviewContext"]["pullRequest"]["number"], 15)
        with self.assertRaisesRegex(ValueError, "trusted After"):
            comparison_child_annotation(
                {
                    **annotation,
                    "parentIssueNumber": 16,
                    "comparisonSide": "before",
                    "comment": "Forged.",
                },
                comparison,
            )

    def test_local_server_preserves_plural_and_legacy_diagram_snapshots(self):
        atom = {
            "id": "navigating-the-app",
            "title": "Navigating the app",
            "summary": "Move around myClick.",
            "hubs": ["getting-oriented"],
            "bodyHtml": "",
            "contentHash": "a" * 64,
            "blocks": [],
        }
        diagrams = [
            {
                "id": "app-navigation-ring",
                "alt": "App navigation ring",
                "svg": (
                    '<svg viewBox="0 0 10 10"><title>App navigation ring</title>'
                    '<path d="M0 0h10v10z"/></svg>'
                ),
                "reviewBlockId": "b-123456789abc",
                "contentHash": "b" * 64,
                "hotspots": [
                    {
                        "x": 0,
                        "y": 0,
                        "w": 0.5,
                        "h": 0.5,
                        "label": "Open",
                        "atomId": "what-is-a-click",
                    }
                ],
            },
            {
                "id": "floating-toolbar-anatomy",
                "alt": "Floating toolbar anatomy",
                "svg": (
                    '<svg viewBox="0 0 10 10"><title>Floating toolbar anatomy</title>'
                    '<circle cx="5" cy="5" r="4"/></svg>'
                ),
                "reviewBlockId": "b-abcdefabcdef",
                "contentHash": "c" * 64,
                "hotspots": [],
            },
        ]
        from scripts.local_review_server import validate_atom_snapshot

        plural = validate_atom_snapshot({**atom, "diagramSnapshots": diagrams})
        self.assertEqual(
            [item["id"] for item in plural["diagramSnapshots"]],
            ["app-navigation-ring", "floating-toolbar-anatomy"],
        )
        legacy = validate_atom_snapshot({**atom, "diagramSnapshot": diagrams[0]})
        self.assertEqual(len(legacy["diagramSnapshots"]), 1)
        self.assertEqual(legacy["diagramSnapshots"][0]["id"], "app-navigation-ring")

    def test_local_server_hides_only_successfully_parsed_machine_comments(self):
        atom = {
            "id": "navigating-the-app",
            "title": "Navigating the app",
            "summary": "Move around myClick.",
            "hubs": ["getting-oriented"],
            "bodyHtml": "",
            "contentHash": "a" * 64,
            "blocks": [],
        }
        metadata = {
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
            "before": {"source": "not-present", "atom": atom},
            "after": {"atom": atom},
            "createdAt": "2026-07-10T08:00:00.000Z",
        }
        machine = (
            "<!-- myclick-help-review-comparison:v1\n"
            + json.dumps(metadata)
            + "\n-->"
        )
        malformed = "<!-- myclick-help-review-comparison:v1\n{not json}\n-->"
        comments = [
            {"id": 1, "body": "Human first"},
            {"id": 2, "body": machine},
            {"id": 3, "body": malformed},
            {"id": 4, "body": "Human last"},
        ]
        self.assertEqual(
            [comment["id"] for comment in visible_review_comments(comments)],
            [1, 3, 4],
        )


if __name__ == "__main__":
    unittest.main()
