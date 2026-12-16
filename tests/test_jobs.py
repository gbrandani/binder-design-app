"""Tests of server/jobs/structure.py, spec.py and the input side of run_job.py (standard library only, no network, no GPU).
Run:  python3 -I tests/test_jobs.py          Small synthetic files stand in for real uploads; the real-file checks are in the logbook entry
docs/logbook/2026-12-09_job-runner-step1.md.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server", "jobs"))
import structure as st  # noqa: E402
import spec  # noqa: E402
import local_index  # noqa: E402
import run_job  # noqa: E402


def pdb_line(rec, serial, name, alt, res, chain, num, icode, x, y, z, el):
    return f"{rec:<6}{serial:>5} {name:<4}{alt}{res:>3} {chain}{num:>4}{icode}   {x:>8.3f}{y:>8.3f}{z:>8.3f}{1.0:>6.2f}{0.0:>6.2f}          {el:>2}"


def residue_atoms(x0):
    # N, CA, C, O of one residue along the x axis (CA of consecutive residues 3.8 A apart)
    return [("N", x0 - 1.4, 0.0, 0.0, "N"), ("CA", x0, 0.0, 0.0, "C"), ("C", x0 + 1.5, 0.3, 0.0, "C"), ("O", x0 + 2.3, 1.0, 0.0, "O")]


def make_pdb():
    lines, serial = [], 0
    plan = [("ALA", 10, "", 0.0), ("GLY", 11, "", 3.8), ("SER", 12, "", 7.6), ("THR", 12, "A", 11.4), ("LEU", 13, "", 15.2), ("TRP", 20, "", 40.0)]  # 12 and 12A both exist; 13 -> 20 is a gap
    for res, num, ic, x0 in plan:
        for name, x, y, z, el in residue_atoms(x0):
            serial += 1
            lines.append(pdb_line("ATOM", serial, name, " ", res, "A", num, ic, x, y, z, el))
        if res == "ALA":  # a hydrogen and an alternative location that must be handled
            serial += 1
            lines.append(pdb_line("ATOM", serial, "HA", " ", res, "A", num, ic, x0, -1.0, 0.0, "H"))
            serial += 1
            lines.append(pdb_line("ATOM", serial, "CB", "A", res, "A", num, ic, x0, 0.0, 1.5, "C"))
            serial += 1
            lines.append(pdb_line("ATOM", serial, "CB", "B", res, "A", num, ic, x0, 0.0, 9.9, "C"))
    serial += 1
    lines.append(pdb_line("HETATM", serial, "O", " ", "HOH", "A", 301, "", 5.0, 5.0, 5.0, "O"))
    for name, x, y, z, el in residue_atoms(3.0):  # chain B, a second chain
        serial += 1
        lines.append(pdb_line("ATOM", serial, name, " ", "VAL", "B", 1, "", x, y + 20, z, el))
    lines.append("MODEL        2")  # a second model that must be ignored
    lines.append(pdb_line("ATOM", 999, "N", " ", "ALA", "A", 10, "", 0, 0, 0, "N"))
    return "\n".join(lines) + "\n"


def make_cif_from_pdb(pdb_text):
    """The same atoms as mmCIF, with different label and author numbering (label starts at 1), as a real RCSB file has."""
    chains = st.read_structure(pdb_text)
    cols = ["group_PDB", "id", "type_symbol", "label_atom_id", "label_alt_id", "label_comp_id", "label_asym_id", "label_entity_id", "label_seq_id",
            "pdbx_PDB_ins_code", "Cartn_x", "Cartn_y", "Cartn_z", "auth_seq_id", "auth_comp_id", "auth_asym_id", "auth_atom_id", "pdbx_PDB_model_num"]
    out = ["data_test", "loop_"] + [f"_atom_site.{c}" for c in cols]
    i = 0
    for c, rs in chains.items():
        for k, r in enumerate(rs, start=1):
            for a, (x, y, z, el) in r.atoms.items():
                i += 1
                out.append(" ".join(["ATOM", str(i), el, a, ".", r.name, "X" if c == "A" else "Y", "1", str(k), r.icode or "?", f"{x:.3f}", f"{y:.3f}", f"{z:.3f}", str(r.number), r.name, c, a, "1"]))
    out.append("#")
    return "\n".join(out) + "\n", chains


class ReadTests(unittest.TestCase):
    def setUp(self):
        self.pdb = make_pdb()
        self.chains = st.read_structure(self.pdb)

    def test_chains_residues_and_numbers(self):
        self.assertEqual(list(self.chains), ["A", "B"])
        self.assertEqual([r.label for r in self.chains["A"]], ["10", "11", "12", "12A", "13", "20"])  # insertion code kept; water ignored
        self.assertEqual(len(self.chains["B"]), 1)

    def test_first_model_hydrogens_and_altloc(self):
        a10 = self.chains["A"][0]
        self.assertNotIn("HA", a10.atoms)                      # hydrogen dropped
        self.assertEqual(a10.atoms["CB"][2], 1.5)              # first alternative location
        self.assertEqual(len(self.chains["A"]), 6)             # the second model added nothing

    def test_mmcif_gives_the_same_table_as_pdb(self):
        cif, chains = make_cif_from_pdb(self.pdb)
        got = st.read_structure(cif)
        key = lambda cs: {c: [(r.number, r.icode, r.name, sorted(r.atoms)) for r in rs] for c, rs in cs.items()}
        self.assertEqual(key(got), key(chains))
        self.assertTrue(all(a.atoms[n][:3] == b.atoms[n][:3] for c in got for a, b in zip(got[c], chains[c]) for n in a.atoms))

    def test_not_a_structure(self):
        with self.assertRaises(st.StructureError):
            st.read_structure("hello world\n")


class SelectTests(unittest.TestCase):
    def setUp(self):
        self.chains = st.read_structure(make_pdb())

    def test_range_uses_pdb_numbers_with_insertion_codes(self):
        sel = st.select(self.chains, "A", "11-13")
        self.assertEqual([r.label for r in sel], ["11", "12", "12A", "13"])
        self.assertEqual(st.gaps(sel), [])
        self.assertEqual([r.label for r in st.select(self.chains, "A", "12A-13")], ["12A", "13"])   # starts at the insertion-coded residue
        self.assertEqual([r.label for r in st.select(self.chains, "A", "12-12")], ["12"])           # plain 12 is not 12A

    def test_gap_is_reported_not_refused(self):
        sel = st.select(self.chains, "A", "10-20")
        g = st.gaps(sel)
        self.assertEqual(len(g), 1)
        self.assertEqual((g[0][0], g[0][1]), ("13", "20"))

    def test_refusals(self):
        for chain, rng in [("Z", "1-5"), ("A", "1-5"), ("A", "13-11"), ("A", "abc")]:
            with self.assertRaises(st.StructureError, msg=f"{chain} {rng}"):
                st.select(self.chains, chain, rng)

    def test_nonstandard_residue_refused(self):
        self.chains["A"][1].name = "MSE"
        with self.assertRaises(st.StructureError):
            st.select(self.chains, "A", "10-13")

    def test_missing_backbone_atom_refused(self):
        del self.chains["A"][1].atoms["O"]
        with self.assertRaises(st.StructureError):
            st.select(self.chains, "A", "10-13")


class WriteTests(unittest.TestCase):
    def test_clean_cif_is_numbered_from_one_and_keeps_the_table(self):
        chains = st.read_structure(make_pdb())
        sel = st.select(chains, "A", "11-13")
        text, table = st.write_clean_cif([("A", sel)], "my target!")
        self.assertTrue(text.startswith("data_my_target_"))
        self.assertEqual([(t["pdb_number"], t["icode"], t["model_number"]) for t in table], [(11, "", 1), (12, "", 2), (12, "A", 3), (13, "", 4)])
        again = st.read_structure(text)                         # our own file reads back
        self.assertEqual([r.label for r in again["A"]], ["11", "12", "12A", "13"])  # the original numbers (with the insertion code) are kept as author numbers
        label_ids = {line.split()[8] for line in text.splitlines() if line.startswith("ATOM")}
        self.assertEqual(label_ids, {"1", "2", "3", "4"})


class SpecTests(unittest.TestCase):
    def test_yaml_for_one_chain(self):
        y = spec.build_yaml("job1", "/data/jobs/j1/target.cif", [("A", 115)], (50, 120), [("A", 40, ["CG", "OH"])])
        self.assertIn('contig: "50-120, /0, A1-115"', y)
        self.assertIn("sel('A/*/40/[CG,OH]')", y)
        self.assertIn("C_CRDGRP: {1: [{select: \"sel('A/*/*/[N,CA,C,O]')\"}]}", y)

    def test_yaml_for_three_chains_one_group(self):
        y = spec.build_yaml("tnf", "/x/t.cif", [("A", 146), ("B", 146), ("C", 146)], (50, 120), [])
        self.assertIn('contig: "50-120, /0, A1-146, /0, B1-146, /0, C1-146"', y)
        self.assertEqual(y.count("C_CRDGRP"), 1)                # one coordinate group for the whole target
        self.assertNotIn("C_HOT", y)

    def test_injection_is_refused(self):
        bad = [dict(name="a: b"), dict(name="x\ny"), dict(cif_path="/tmp/a.cif\nevil: 1"), dict(cif_path="relative.cif"),
               dict(target_chains=[("A;", 5)]), dict(target_chains=[("AB", 5)]), dict(hotspots=[("A", 2, ["CG'; rm"])]),
               dict(hotspots=[("A", 2, [])]), dict(hotspots=[("B", 2, ["CG"])]), dict(hotspots=[("A", 6, ["CG"])]), dict(length_range=(0, 5)), dict(length_range=(5, 5000))]
        for b in bad:
            kw = dict(name="x", cif_path="/tmp/a.cif", target_chains=[("A", 5)], length_range=(10, 20), hotspots=[])
            kw.update(b)
            with self.assertRaises(spec.SpecError, msg=str(b)):
                spec.build_yaml(**kw)

    def test_length_text(self):
        self.assertEqual(spec.parse_length_range("50-120"), (50, 120))
        self.assertEqual(spec.parse_length_range(" 80 "), (80, 80))
        for t in ["", "a-b", "120-50", "0", "-5"]:
            with self.assertRaises(spec.SpecError, msg=t):
                spec.parse_length_range(t)


class PrepareTests(unittest.TestCase):
    """run_job.prepare: upload + choices in PDB numbering -> clean file, table, YAML in model numbering (chains renamed B, C, ... so the model names the binder A)."""

    def setUp(self):
        self.text = make_pdb()

    def prep(self, targets, hotspots, length=(50, 120)):
        return run_job.prepare(self.text, targets, hotspots, length, "job1", "/x/target_clean.cif")

    def test_chain_is_renamed_and_hotspots_use_model_numbers(self):
        cif, table, yaml, hot, warn, tc = self.prep([("A", "11-13")], [("A", "12A", ["CA", "O"]), ("A", "13", ["N"])])
        self.assertEqual(tc, [("B", 4)])                                        # four residues 11, 12, 12A, 13 -> chain B, model numbers 1 to 4
        self.assertEqual(hot, [("B", 3, ["CA", "O"]), ("B", 4, ["N"])])         # 12A is the third residue, 13 the fourth
        self.assertIn('contig: "50-120, /0, B1-4"', yaml)
        self.assertIn("sel('B/*/3/[CA,O]')", yaml)
        self.assertNotIn("sel('A", yaml)
        self.assertEqual([(r["upload_chain"], r["chain"], r["pdb_number"], r["icode"], r["model_number"]) for r in table][2], ("A", "B", 12, "A", 3))
        self.assertEqual(warn, [])

    def test_two_chains_become_b_and_c_in_the_given_order(self):
        _, table, yaml, _, _, tc = self.prep([("B", "1-1"), ("A", "10-11")], [("A", "11", ["CA"])])
        self.assertEqual(tc, [("B", 1), ("C", 2)])                              # the first target given gets B whatever its id in the upload
        self.assertIn('contig: "50-120, /0, B1-1, /0, C1-2"', yaml)
        self.assertIn("sel('C/*/2/[CA]')", yaml)
        self.assertEqual({(r["upload_chain"], r["chain"]) for r in table}, {("B", "B"), ("A", "C")})

    def test_gap_becomes_a_warning(self):
        *_, warn, _ = self.prep([("A", "13-20")], [])
        self.assertEqual(len(warn), 1)
        self.assertIn("13", warn[0])

    def test_refusals(self):
        bad = [dict(targets=[("A", "11-13"), ("A", "10-10")], hotspots=[]),                 # one range per chain
               dict(targets=[("A", "11-13")], hotspots=[("A", "10", ["CA"])]),             # residue 10 is outside the selected range
               dict(targets=[("A", "11-13")], hotspots=[("A", "12", ["CB"])]),             # SER 12 has no CB in the file
               dict(targets=[("A", "11-13")], hotspots=[("B", "1", ["CA"])]),              # chain B is not a target chain
               dict(targets=[("A", "11-13")], hotspots=[("A", "12", ["CA"])], length=(0, 5)),
               dict(targets=[], hotspots=[])]
        for kw in bad:
            kw.setdefault("length", (50, 120))
            with self.assertRaises((spec.SpecError, st.StructureError), msg=str(kw)):
                self.prep(kw["targets"], kw["hotspots"], kw["length"])

    def test_hotspot_argument(self):
        self.assertEqual(run_job.parse_hotspot_arg("A:56:CG,OH"), ("A", "56", ["CG", "OH"]))
        self.assertEqual(run_job.parse_hotspot_arg("B:52A:N"), ("B", "52A", ["N"]))
        for t in ["A:56", "A:56:", "AB:56:CG", "A:x:CG", "A:56:cg", "A:56:CG;rm", "A:56:CG,"]:
            with self.assertRaises(spec.SpecError, msg=t):
                run_job.parse_hotspot_arg(t)


class FailureReasonTests(unittest.TestCase):
    def test_reasons_are_read_from_the_logs(self):
        import pathlib, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            self.assertIn("cause was not found", run_job.design_failure_reason(d))
            (d / "run.log").write_text("torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 1.20 GiB. GPU 0 has a total capacity of 7.78 GiB of which")
            self.assertIn("out of GPU memory", run_job.design_failure_reason(d))
            self.assertIn("1.20 GiB", run_job.design_failure_reason(d))
            (d / "run.log").write_text("torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 512.00 MiB. GPU 0 has a total capacity of 7.78 GiB of which")
            self.assertIn("512.00 MiB", run_job.design_failure_reason(d))
            (d / "run.log").write_text("GUARD KILL: runtime > 3000 s\n")
            self.assertIn("stopped by the safety guard (runtime > 3000 s)", run_job.design_failure_reason(d))
            # the failure of the first live run (2026-12-16): a system library missing in the image, then a Python error that follows from it
            (d / "run.log").write_text("")
            (d / "time.log").write_text("*** Open Babel Error  in openLib\n Error: libXrender.so.1: cannot open shared object file: No such file or directory\n"
                                        "Traceback (most recent call last):\n  File \"/opt/rfd4/env/bin/rfd4-generate\", line 10, in <module>\n    sys.exit(generate())\n"
                                        "ValueError: not enough values to unpack (expected 2, got 1)\nCommand exited with non-zero status 1\n")
            r = run_job.design_failure_reason(d)
            self.assertIn("system library libXrender.so.1 is missing", r)
            self.assertIn(f"logs/{d.name}/time.log", r)
            # a Python error without a missing library: the last error line is named
            (d / "time.log").write_text("Traceback (most recent call last):\n  File \"x.py\", line 1, in <module>\nKeyError: 'a'\n\nDuring handling of the above exception, another exception occurred:\n\n"
                                        "Traceback (most recent call last):\n  File \"y.py\", line 2, in <module>\nFileNotFoundError: [Errno 2] No such file or directory: '/x'\nCommand exited with non-zero status 1\n")
            r = run_job.design_failure_reason(d)
            self.assertIn("FileNotFoundError: [Errno 2] No such file or directory: '/x'", r)
            self.assertNotIn("KeyError", r)


class LocalIndexTests(unittest.TestCase):
    def test_only_finished_jobs_are_listed_and_targets_come_from_the_job(self):
        import json, pathlib, tempfile

        def job(i, status, n_designs):
            return dict(id=i, status=status, target=i + "_target", variant="recipe", title="T " + i, designs=[dict(id=f"seed{k}") for k in range(n_designs)], failed_calls=[dict(seed=9)],
                        inputs=dict(binder_length_range="50-120", target_chains=[dict(id="B", residues=5)], hotspots=[dict(chain="B", res_id=2, res_name="ALA", atoms=["CB"])], hotspot_atoms=1))
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            for i, status, n in (("b_done", "done", 2), ("a_failed", "failed", 0), ("c_running", "running", 0), ("a_done", "done", 1)):
                (d / "jobs" / i).mkdir(parents=True)
                (d / "jobs" / i / "job.json").write_text(json.dumps(job(i, status, n)))
            ix = local_index.write_index(d)
            self.assertEqual([j["id"] for j in ix["jobs"]], ["a_done", "b_done"])              # sorted, finished only
            self.assertEqual([j["n_designs"] for j in ix["jobs"]], [1, 2])
            self.assertEqual(ix["jobs"][0]["path"], "jobs/a_done/job.json")
            self.assertEqual([t["id"] for t in ix["targets"]], ["a_done_target", "b_done_target"])
            self.assertEqual(ix["targets"][0]["chains"], [dict(id="B", residues=5)])
            self.assertEqual(json.loads((d / "index.json").read_text()), ix)
            self.assertTrue((d / "metrics.json").exists())


if __name__ == "__main__":
    unittest.main(verbosity=1)
