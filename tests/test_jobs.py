"""Tests of server/jobs/structure.py and server/jobs/spec.py (standard library only, no network, no GPU).
Run:  python3 -I tests/test_jobs.py          Small synthetic files stand in for real uploads; the real-file checks are in the logbook entry
docs/logbook/2026-12-09_job-runner-step1.md.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server", "jobs"))
import structure as st  # noqa: E402
import spec  # noqa: E402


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


if __name__ == "__main__":
    unittest.main(verbosity=1)
