from __future__ import annotations

import copy
import unittest

from scripts.review_blocks import assign_blocks, content_hash


class ReviewBlocksTests(unittest.TestCase):
    def test_hash_is_deterministic(self) -> None:
        self.assertEqual(content_hash("same"), content_hash("same"))
        self.assertNotEqual(content_hash("same"), content_hash("different"))

    def test_ids_survive_text_edits_and_moves(self) -> None:
        registry = {"schemaVersion": 1, "compositions": {}}
        first_html, first = assign_blocks(
            "atom:test",
            "<p>The camera keeps your people clear.</p>\n<p>Other faces are obscured.</p>",
            registry,
        )
        self.assertIn('data-help-block-id="', first_html)
        first_ids = [block["id"] for block in first]

        second_html, second = assign_blocks(
            "atom:test",
            "<p>Other faces stay obscured.</p>\n<p>The camera keeps your people clear.</p>",
            copy.deepcopy(registry),
        )
        self.assertIn(first_ids[0], second_html)
        self.assertEqual([second[1]["id"], second[0]["id"]], first_ids)

    def test_new_block_gets_new_id(self) -> None:
        registry = {"schemaVersion": 1, "compositions": {}}
        _, first = assign_blocks("atom:test", "<p>Existing paragraph.</p>", registry)
        _, second = assign_blocks(
            "atom:test",
            "<p>Existing paragraph.</p>\n<p>A genuinely new block.</p>",
            registry,
        )
        self.assertEqual(first[0]["id"], second[0]["id"])
        self.assertNotEqual(first[0]["id"], second[1]["id"])


if __name__ == "__main__":
    unittest.main()
