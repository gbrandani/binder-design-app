#!/usr/bin/env python3
"""The sources of a help page: 'refs' holds R-numbers of docs/references.md and the builder turns them into links.

Run:  python3 -I tests/test_help_refs.py     (standard library only, no network)
Each test makes a page in a temporary folder and runs the builder's own functions on it.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server" / "tools"))
import build_help as bh  # noqa: E402

PAGE = """---
id: t
question: A test question?
topic: Testing
also: another way
keywords: test
{refs}status: draft
---
Short answer.
"""


class Refs(unittest.TestCase):
    def build(self, refs_line):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "t.md").write_text(PAGE.format(refs=refs_line), encoding="utf-8")
        problems = []
        page = bh.parse_page(tmp / "t.md", problems, bh.read_references())
        return page, problems

    def test_numbers_become_links(self):
        page, problems = self.build("refs: R1; R2\n")
        self.assertEqual(problems, [])
        self.assertEqual([r["id"] for r in page["refs"]], ["R1", "R2"])
        self.assertTrue(all(r["url"].startswith("https://") for r in page["refs"]), page["refs"])

    def test_unknown_number_refused(self):
        _, problems = self.build("refs: R1; R999\n")
        self.assertTrue(any("R999" in p for p in problems), problems)

    def test_free_text_refused(self):
        _, problems = self.build("refs: see the paper\n")
        self.assertTrue(any("not an entry" in p for p in problems), problems)

    def test_refs_are_optional(self):
        page, problems = self.build("")
        self.assertEqual(problems, [])
        self.assertEqual(page["refs"], [])

    def test_references_file_has_the_entries_pages_use(self):
        refs = bh.read_references()
        for r in ("R1", "R2", "R12", "R13", "R14"):
            self.assertIn(r, refs)
        self.assertIn("github.com/RosettaCommons/RFD4-Proteina", refs["R1"]["url"])
        self.assertIn("biorxiv.org", refs["R2"]["url"])
        self.assertIn("10.64898/2026.06.03.729735", refs["R13"]["url"])
        self.assertIn("github.com/RosettaCommons/atomworks", refs["R14"]["url"])

    def test_every_real_page_names_only_known_numbers(self):
        problems = []
        refs = bh.read_references()
        for p in sorted(bh.QDIR.glob("*.md")):
            bh.parse_page(p, problems, refs)
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
