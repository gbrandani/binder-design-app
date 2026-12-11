#!/usr/bin/env python3
"""The Learn chapters stay true to the files they quote.

Run:  python3 -I tests/test_learn_reference.py     (standard library only, no network)
- the table of the chapter `reference-data` is exactly the output of server/tools/make_reference_table.py (from data/demo/reference.json);
- the numbers of the shuffled-control paragraph and the counts agree with reference.json;
- every figure drawn on a Learn page exists and is the one the drawing script produces;
- every [[learn:...]] and [[tutorial:...]] link of the chapters and steps names an existing page;
- the chapter order is a list 1..n without gaps (the story order).
"""
import json
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "server" / "tools"))
import make_reference_table as mrt  # noqa: E402
import make_learn_figures as mlf  # noqa: E402

CH = REPO / "web" / "learn" / "chapters"
ST = REPO / "web" / "tutorial" / "steps"


def front(path):
    t = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", t, re.S)
    meta = dict(ln.split(":", 1) for ln in m.group(1).split("\n") if ":" in ln)
    return {k.strip(): v.strip() for k, v in meta.items()}, m.group(2)


class ReferenceChapter(unittest.TestCase):
    def test_table_is_the_generated_one(self):
        _, body = front(CH / "reference-data.md")
        self.assertIn(mrt.table(), body, "the table of reference-data.md differs from make_reference_table.py (rerun it and paste)")

    def test_counts_agree_with_the_data_file(self):
        ref = json.loads((REPO / "data/demo/reference.json").read_text(encoding="utf-8"))
        _, body = front(CH / "reference-data.md")
        d = ref["dataset"]
        for needle in ("3,611", "386", "3,225", "15 target", "20 experiments"):
            self.assertIn(needle, body)
            self.assertIn(needle.split()[0], d)
        A, N = ref["populations"]["all_eligible_weighted"], ref["populations"]["not_preselected"]
        self.assertIn(f"{A['experiments']} experiments", body)
        self.assertIn(f"{N['experiments']} experiments", body)
        self.assertEqual(A["experiments"] - N["experiments"], 6)
        self.assertIn("6 look as if", body)
        self.assertEqual(ref["populations"]["shuffled"]["designs"], 200)
        self.assertIn("200 designs", body)

    def test_non_binders_lie_between_binders_and_shuffled(self):
        # the page says: "the non-binders lie between the binders and this end" (the shuffled column)
        ref = json.loads((REPO / "data/demo/reference.json").read_text(encoding="utf-8"))
        for k in mrt.SHOWN:
            r = ref["metrics"][k]
            for pop in ("all_eligible_weighted", "not_preselected"):
                b, n, s = (r["binders"][pop]["median"], r["non_binders"][pop]["median"], r["shuffled"]["median"])
                self.assertTrue(min(b, s) <= n <= max(b, s), f"{k} {pop}: {b} {n} {s}")


class Figures(unittest.TestCase):
    def test_figures_on_disk_are_the_drawn_ones(self):
        for name, fn in mlf.FIGURES.items():
            p = mlf.OUT / name
            self.assertTrue(p.is_file(), name)
            self.assertEqual(p.read_text(encoding="utf-8"), fn(), f"{name} differs from make_learn_figures.py")

    def test_every_figure_used_exists(self):
        used = set()
        for f in list(CH.glob("*.md")) + list(ST.glob("*.md")):
            for m in re.finditer(r"!\[[^\]]+\]\(((?:learn|tutorial)/figures/[a-z0-9_-]+\.(?:svg|png))\s+\"", f.read_text(encoding="utf-8")):
                used.add(m.group(1))
                self.assertTrue((REPO / "web" / m.group(1)).is_file(), f"{f.name}: {m.group(1)}")
        on_disk = {"learn/figures/" + p.name for p in mlf.OUT.iterdir() if p.suffix in (".svg", ".png")}
        self.assertEqual(used, on_disk, "every figure file is used, and every figure used is in the folder")

    def test_every_figure_file_has_a_source_row(self):
        rows = (mlf.OUT / "SOURCES.md").read_text(encoding="utf-8")
        for p in mlf.OUT.iterdir():
            if p.suffix in (".svg", ".png"):
                self.assertIn(f"| `{p.name}` |", rows, f"{p.name} has no row in web/learn/figures/SOURCES.md")


class Links(unittest.TestCase):
    def test_links_name_existing_pages(self):
        learn = {p.stem for p in CH.glob("*.md")}
        tut = {p.stem for p in ST.glob("*.md")}
        for f in list(CH.glob("*.md")) + list(ST.glob("*.md")):
            for kind, name in re.findall(r"\[\[(learn|tutorial):([a-z0-9_-]+)\]\]", f.read_text(encoding="utf-8")):
                self.assertIn(name, learn if kind == "learn" else tut, f"{f.name}: [[{kind}:{name}]]")

    def test_story_order_has_no_gaps(self):
        orders = sorted(int(front(p)[0]["order"]) for p in CH.glob("*.md"))
        self.assertEqual(orders, list(range(1, len(orders) + 1)))
        ids = {int(front(p)[0]["order"]): front(p)[0]["id"] for p in CH.glob("*.md")}
        self.assertEqual(ids[1], "the-problem")
        self.assertEqual([ids[k] for k in sorted(ids)][-3:], ["reference-data", "metrics", "failure-modes"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
