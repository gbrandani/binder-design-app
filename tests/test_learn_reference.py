#!/usr/bin/env python3
"""The Learn chapters stay true to the files they quote.

Run:  python3 -I tests/test_learn_reference.py     (standard library only, no network)
- the tables of the chapter `reference-data` are exactly the output of server/tools/make_reference_table.py (from data/demo/reference.json) and of
  pipeline/benchmark/summary_by_target.py --markdown (the per-target and the pooled table, from results/2026-12-benchmark-reference/);
- the numbers of designs in the source table of that chapter add up to the totals;
- the numbers of the shuffled-control paragraph and the counts agree with reference.json;
- every figure drawn on a Learn page exists and is the one the drawing script produces;
- every [[learn:...]] and [[tutorial:...]] link of the chapters and steps names an existing page;
- the chapter order is a list 1..n without gaps (the story order);
- the numbers typed into the Tutorial steps (the four PD-L1 designs, times, memory, lengths, the failure cases, the reference medians) are those of the demo data, rounded as the pages round them;
- the references: every [[ref:key]] is defined in web/learn/references.txt, every entry is cited, the numbers in learn.json follow the first citation,
  every entry has a link, and a doi named in the text is in the link.
"""
import json
import math
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "server" / "tools"))
import make_reference_table as mrt  # noqa: E402
import make_learn_figures as mlf  # noqa: E402
sys.path.insert(0, str(REPO / "pipeline" / "benchmark"))
import summary_by_target as sbt  # noqa: E402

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
        self.assertIn("the 7 of these that are not pre-selected", body)
        self.assertEqual(ref["populations"]["shuffled"]["designs"], 200)
        self.assertIn("200 designs", body)

    def test_per_target_and_pooled_tables_are_the_generated_ones(self):
        _, body = front(CH / "reference-data.md")
        self.assertIn(sbt.per_target_table(), body, "the per-target table differs from summary_by_target.py --markdown")
        self.assertIn(sbt.pooled_table(), body, "the pooled table differs from summary_by_target.py --markdown")

    def test_source_table_adds_up(self):
        # rows of the table "Source | Targets (binders / non-binders used here) | Definition": every "(b / n)" pair, summed over the table
        _, body = front(CH / "reference-data.md")
        rows = [ln for ln in body.split("\n") if re.match(r"^\| (Cao|Watson|Bennett|Adaptyv|Johansen|V\u00e1zquez)", ln)]
        self.assertEqual(len(rows), 6)
        pairs = re.findall(r"\((\d[\d,]*) / (\d[\d,]*)(?: and (\d+) / (\d+))?\)", "\n".join(rows))
        b = n = 0
        for b1, n1, b2, n2 in pairs:
            b += int(b1.replace(",", "")) + (int(b2) if b2 else 0)
            n += int(n1.replace(",", "")) + (int(n2) if n2 else 0)
        self.assertEqual((b, n), (386, 3225))

    def test_number_of_preselected_experiments(self):
        # "It identifies 8 of the 20 experiments": the experiments marked prefiltered_source in the table of the analysis
        import csv
        with open(REPO / "results/2026-12-benchmark-reference/descriptive_real/values_per_design.tsv", encoding="utf-8") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        rows = [r for r in rows if r["group"] != "shuffled"]
        sources = {r["source"]: (r["eligible_stratum"], r["prefiltered_source"]) for r in rows}
        self.assertEqual(len(sources), 20)
        self.assertEqual(sum(1 for v in sources.values() if v[1] == "1"), 8)
        self.assertEqual(sum(1 for v in sources.values() if v[0] == "1"), 13)
        self.assertEqual(sum(1 for v in sources.values() if v == ("1", "0")), 7)
        _, body = front(CH / "reference-data.md")
        self.assertIn("It identifies 8 of the 20 experiments", body)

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

    def test_the_first_figure_draws_a_real_protein_as_the_text_says(self):
        """The letters and the ribbon come from one design of the examples; the alt text of the chapter says 'four helices' and the 24 letters."""
        import json
        seq = json.loads((mlf.EXAMPLE / "sequence.json").read_text())["binder"]
        m = mlf.build(str(mlf.EXAMPLE / "design.pdb"), "A")
        self.assertEqual(m["n"], len(seq))
        helices = [j - i + 1 for kind, i, j in mlf.runs(m["ss"]) if kind == "H"]
        self.assertEqual(helices, [15, 13, 14, 14], "the figure's description names these helices")
        text = (REPO / "web" / "learn" / "chapters" / "the-problem.md").read_text(encoding="utf-8")
        self.assertIn("four helices", text)
        self.assertIn("first 24 letters", text)
        svg = (mlf.OUT / "folding-and-design.svg").read_text(encoding="utf-8")
        for ch in seq[:8]:
            self.assertIn(f">{ch}</text>", svg)
        self.assertNotIn("not a real protein", svg + text)
        self.assertLess(len(svg), 80_000, "the figure stays small")

    def test_the_ribbon_rules_recognise_an_ideal_helix_and_a_strand(self):
        """An ideal alpha helix (radius 2.3 A, rise 1.5 A, 100 degrees per residue) is a helix; a zigzag with 3.3 A rise per residue is a strand."""
        helix = [(2.3 * math.cos(math.radians(100 * k)), 2.3 * math.sin(math.radians(100 * k)), 1.5 * k) for k in range(20)]
        ss = mlf.clean(mlf.secondary(helix))
        self.assertGreaterEqual(ss.count("H"), 14)
        strand = [((-1) ** k * 0.9, 0.0, 3.3 * k) for k in range(12)]
        ss = mlf.clean(mlf.secondary(strand))
        self.assertGreaterEqual(ss.count("E"), 8)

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
        self.assertEqual([ids[k] for k in sorted(ids)][-5:], ["reference-data", "metrics", "failure-modes", "settings", "references"])


class TutorialNumbers(unittest.TestCase):
    """The numbers typed into the Tutorial steps are the numbers of the demo data (rounded as the pages round them)."""

    @staticmethod
    def job(name):
        out = {}
        for d in sorted((REPO / "data/demo/jobs" / name / "designs").iterdir()):
            out[d.name] = json.loads((d / "metrics.json").read_text(encoding="utf-8"))
        return out

    @staticmethod
    def step(name):
        return front(ST / f"{name}.md")[1]

    def test_four_pdl1_designs_table(self):
        pd = self.job("pdl1__recipe")
        body = self.step("read-the-numbers")
        rows = [ln for ln in body.split("\n") if re.match(r"\| seed\d+ \|", ln)]
        self.assertEqual(len(rows), 4)
        for ln in rows:
            c = [x.strip() for x in ln.strip("|").split("|")]
            m = pd[c[0]]["metrics"]
            self.assertEqual(c[1:], [str(m["binder_length"]), f"{m['plddt_binder']:.3f}", f"{m['binder_fold_rmsd']:.2f}", f"{m['binder_placement_rmsd']:.2f}",
                                     f"{m['ipae_mean']:.2f}", f"{m['ipsae_d0res']:.3f}"], c[0])

    def test_reference_medians_in_step_8(self):
        ref = json.loads((REPO / "data/demo/reference.json").read_text(encoding="utf-8"))["metrics"]
        a = "all_eligible_weighted"
        body = self.step("read-the-numbers")
        self.assertIn(f"{ref['ipae_mean']['binders'][a]['median']:.1f} Å for binders and {ref['ipae_mean']['non_binders'][a]['median']:.1f} Å for non-binders", body)
        self.assertIn(f"{ref['plddt_binder']['binders'][a]['median']:.3f} and {ref['plddt_binder']['non_binders'][a]['median']:.3f}", body)

    def test_lengths_times_and_memory_in_step_4(self):
        body = self.step("length-and-seeds")
        pd, tnf = self.job("pdl1__recipe"), self.job("38_TNFalpha__recipe")
        self.assertEqual([pd[f"seed{s}"]["metrics"]["binder_length"] for s in (101, 102, 103, 104)], [113, 89, 71, 104])
        self.assertIn("113, 89, 71 and 104 residues", body)
        for job, wall, mem in ((pd, "60 to 98 s", "3147 to 3588"), (tnf, "415 to 451 s", "7282 to 7685")):
            w = [d["generation"]["wall_s"] for d in job.values()]
            g = [d["generation"]["gpu_peak_MiB"] for d in job.values()]
            self.assertIn(f"{min(w):.0f} to {max(w):.0f} s", wall)
            self.assertIn(wall, body)
            self.assertIn(f"{min(g)} to {max(g)}", mem)
            self.assertIn(mem, body)

    def test_second_opinion_and_failure_cases(self):
        pd, cd, bh = self.job("pdl1__recipe"), self.job("05_CD45__recipe"), self.job("29_BHRF1__recipe")
        s7 = self.step("second-opinion")
        self.assertIn(f"{pd['seed104']['metrics']['binder_placement_rmsd']:.2f} Å from the design", s7)
        self.assertIn(f"{pd['seed104']['metrics']['ipae_mean']:.2f} Å", s7)
        self.assertIn(f"{pd['seed101']['metrics']['binder_placement_rmsd']:.2f} Å", s7)
        s9 = self.step("what-went-wrong")
        def span(job, key, nd):
            v = [d["metrics"][key] for d in job.values()]
            return f"{min(v):.{nd}f} to {max(v):.{nd}f}"
        self.assertIn("binder pLDDT " + span(cd, "plddt_binder", 3), s9)
        self.assertIn("binder fold RMSD " + span(cd, "binder_fold_rmsd", 2), s9)
        self.assertIn("binder placement RMSD " + span(cd, "binder_placement_rmsd", 1), s9)
        self.assertIn("mean interface PAE " + f"{min(d['metrics']['ipae_mean'] for d in cd.values()):.0f} to {max(d['metrics']['ipae_mean'] for d in cd.values()):.0f}", s9)
        b4 = bh["seed104"]["metrics"]
        others = [d["metrics"] for k, d in bh.items() if k != "seed104"]
        self.assertIn(f"binder fold RMSD {b4['binder_fold_rmsd']:.2f} Å, binder pLDDT {b4['plddt_binder']:.3f}", s9)
        self.assertIn(f"{min(m['binder_fold_rmsd'] for m in others):.2f} to {max(m['binder_fold_rmsd'] for m in others):.2f} Å and {min(m['plddt_binder'] for m in others):.3f} to {max(m['plddt_binder'] for m in others):.3f}", s9)
        p1 = pd["seed101"]["metrics"]
        self.assertIn(f"binder placement RMSD {p1['binder_placement_rmsd']:.2f} Å, mean interface PAE {p1['ipae_mean']:.2f} Å, ipTM {p1['iptm']:.3f}", s9)
        self.assertEqual(cd["seed104"]["metrics"]["epitope_recovery"], 1.0)
        self.assertIn(f"{cd['seed104']['metrics']['binder_placement_rmsd']:.0f} Å", s9)


class References(unittest.TestCase):
    CITE = re.compile(r"\[\[ref:([a-z0-9_,]+)\]\]")

    def entries(self):
        out = {}
        for ln in (REPO / "web/learn/references.txt").read_text(encoding="utf-8").splitlines():
            if ln.strip() and not ln.startswith("#"):
                key, text, url = [x.strip() for x in ln.split(" | ")]
                out[key] = (text, url)
        return out

    def test_every_citation_is_defined_and_every_entry_cited(self):
        E = self.entries()
        cited = []
        for p in sorted(CH.glob("*.md"), key=lambda q: int(front(q)[0]["order"])):
            for m in self.CITE.finditer(front(p)[1]):
                for k in m.group(1).split(","):
                    self.assertIn(k, E, f"{p.name}: [[ref:{k}]] is not in references.txt")
                    cited.append(k)
        self.assertEqual(set(cited), set(E), "an entry of references.txt is cited nowhere")

    def test_numbers_follow_first_citation(self):
        learn = json.loads((REPO / "web/learn/learn.json").read_text(encoding="utf-8"))
        first = []
        for c in learn["chapters"]:
            for m in re.finditer(r"\[\[ref:([0-9,]+)\]\]", c["body"]):
                first += [int(x) for x in m.group(1).split(",")]
        seen = []
        for n in first:
            if n not in seen:
                seen.append(n)
        self.assertEqual(seen, list(range(1, len(seen) + 1)), "the numbers appear in the order 1, 2, 3 ... as first cited")
        self.assertEqual([r["n"] for r in learn["references"]], list(range(1, len(seen) + 1)))
        self.assertFalse(any("[[ref:" in c["body"] and re.search(r"\[\[ref:[a-z]", c["body"]) for c in learn["chapters"]), "no key is left in learn.json")

    def test_links_and_dois(self):
        for key, (text, url) in self.entries().items():
            self.assertTrue(url.startswith("https://"), key)
            for doi in re.findall(r"doi:(10\.[^\s,;]+?)[.,;]?(?:\s|$)", text):
                self.assertIn(doi.rstrip("."), url, f"{key}: the doi of the text is not in the link")


if __name__ == "__main__":
    unittest.main(verbosity=1)
