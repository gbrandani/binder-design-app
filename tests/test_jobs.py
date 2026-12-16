"""Tests of server/jobs/structure.py, spec.py and the input side of run_job.py (standard library only, no network, no GPU).
Run:  python3 -I tests/test_jobs.py          Small synthetic files stand in for real uploads; the real-file checks are in the logbook entry
docs/logbook/2026-12-09_job-runner-step1.md.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server", "jobs"))
import structure as st  # noqa: E402
import full_log  # noqa: E402,F401
import spec  # noqa: E402
import local_index  # noqa: E402
import run_job  # noqa: E402


CIF_COLS = ["group_PDB", "id", "type_symbol", "label_atom_id", "label_alt_id", "label_comp_id", "label_asym_id", "label_entity_id", "label_seq_id",
            "pdbx_PDB_ins_code", "Cartn_x", "Cartn_y", "Cartn_z", "occupancy", "B_iso_or_equiv", "auth_seq_id", "auth_comp_id", "auth_asym_id", "auth_atom_id", "pdbx_PDB_model_num"]


def cif_text(rows, extra=""):
    """rows: dicts (group, atom, alt, comp, chain, num, icode, xyz, el, seq, model); an mmCIF file as RCSB writes it. seq: label_seq_id (None: a non-polymer, written '.')."""
    out = ["data_test", "#", "loop_"] + [f"_atom_site.{c}" for c in CIF_COLS]
    for i, r in enumerate(rows, start=1):
        x, y, z = r["xyz"]
        out.append(" ".join([r.get("group", "ATOM"), str(i), r.get("el") or r["atom"][0], r["atom"], r.get("alt", "."), r["comp"], r["chain"] + "x", "1",
                             "." if r.get("seq") is None and r.get("group") == "HETATM" else str(r.get("seq", r["num"])), r.get("icode") or "?",
                             f"{x:.3f}", f"{y:.3f}", f"{z:.3f}", "1.00", "0.00", str(r["num"]), r["comp"], r["chain"], r["atom"], str(r.get("model", 1))]))
    out.append("#")
    return "\n".join(out) + "\n" + extra


def residue_atoms(x0):
    # N, CA, C, O of one residue along the x axis (CA of consecutive residues 3.8 A apart)
    return [("N", x0 - 1.4, 0.0, 0.0, "N"), ("CA", x0, 0.0, 0.0, "C"), ("C", x0 + 1.5, 0.3, 0.0, "C"), ("O", x0 + 2.3, 1.0, 0.0, "O")]


def residue_rows(comp, chain, num, x0, icode="", group="ATOM", y=0.0, seq=None, skip=(), extra=()):
    rows = [dict(group=group, atom=n, comp=comp, chain=chain, num=num, icode=icode, xyz=(x, yy + y, z), el=el, seq=seq)
            for n, x, yy, z, el in residue_atoms(x0) if n not in skip]
    rows += [dict(group=group, atom=n, comp=comp, chain=chain, num=num, icode=icode, xyz=(x0 + dx, y + dy, dz), el=el, seq=seq) for n, dx, dy, dz, el in extra]
    return rows


def make_cif():
    rows = []
    plan = [("ALA", 10, "", 0.0), ("GLY", 11, "", 3.8), ("SER", 12, "", 7.6), ("THR", 12, "A", 11.4), ("LEU", 13, "", 15.2), ("TRP", 20, "", 40.0)]  # 12 and 12A both exist; 13 -> 20 is a gap
    for k, (res, num, ic, x0) in enumerate(plan, start=1):
        extra = ()
        if res == "ALA":  # a hydrogen and two alternative locations of CB that must be handled
            extra = (("HA", 0.0, -1.0, 0.0, "H"),)
        rows += residue_rows(res, "A", num, x0, ic, seq=k, extra=extra)
        if res == "ALA":
            rows.append(dict(atom="CB", alt="A", comp=res, chain="A", num=num, xyz=(x0, 0.0, 1.5), seq=k))
            rows.append(dict(atom="CB", alt="B", comp=res, chain="A", num=num, xyz=(x0, 0.0, 9.9), seq=k))
    rows.append(dict(group="HETATM", atom="O", comp="HOH", chain="A", num=301, xyz=(5.0, 5.0, 5.0), seq=None))  # water
    rows += residue_rows("VAL", "B", 1, 3.0, y=20.0, seq=1)  # chain B, a second chain
    rows.append(dict(atom="N", comp="ALA", chain="A", num=10, xyz=(0, 0, 0), seq=1, model=2))  # a second model that must be ignored
    return cif_text(rows)


class ReadTests(unittest.TestCase):
    def setUp(self):
        self.cif = make_cif()
        self.chains = st.read_structure(self.cif)

    def test_chains_residues_and_numbers(self):
        self.assertEqual(list(self.chains), ["A", "B"])
        self.assertEqual([r.label for r in self.chains["A"]], ["10", "11", "12", "12A", "13", "20"])  # insertion code kept; water ignored
        self.assertEqual(len(self.chains["B"]), 1)

    def test_first_model_hydrogens_and_altloc(self):
        a10 = self.chains["A"][0]
        self.assertNotIn("HA", a10.atoms)                      # hydrogen dropped
        self.assertEqual(a10.atoms["CB"][2], 1.5)              # first alternative location
        self.assertEqual(len(self.chains["A"]), 6)             # the second model added nothing

    def test_a_pdb_format_file_is_refused_with_a_way_out(self):
        pdb = "HEADER    TEST\n" + "ATOM      1  N   ALA A  10       0.000   0.000   0.000  1.00  0.00           N\n"
        with self.assertRaises(st.StructureError) as cm:
            st.read_structure(pdb)
        self.assertIn("PDB-format", str(cm.exception))
        self.assertIn("mmCIF", str(cm.exception))

    def test_two_names_at_one_position_give_one_residue(self):
        rows = residue_rows("ALA", "A", 1, 0.0, seq=1) + residue_rows("SER", "A", 2, 3.8, seq=2) + residue_rows("CYS", "A", 2, 3.8, seq=2) + residue_rows("ALA", "A", 3, 7.6, seq=3)
        for r in rows:
            r["alt"] = "A" if r["comp"] == "SER" else ("B" if r["comp"] == "CYS" else ".")
        chains = st.read_structure(cif_text(rows))
        self.assertEqual([(r.label, r.name) for r in chains["A"]], [("1", "ALA"), ("2", "SER"), ("3", "ALA")])   # the first name is kept
        self.assertEqual(st.breaks(chains["A"]), [])

    def test_a_ligand_that_has_a_sequence_number_is_not_a_residue(self):
        rows = residue_rows("ALA", "A", 1, 0.0, seq=1) + [dict(group="HETATM", atom="C1", comp="NAG", chain="A", num=401, xyz=(30.0, 0, 0), seq=2),
                                                          dict(group="HETATM", atom="O1", comp="NAG", chain="A", num=401, xyz=(31.0, 0, 0), seq=2)]
        self.assertEqual([r.label for r in st.read_structure(cif_text(rows))["A"]], ["1"])


class ModifiedResidueTests(unittest.TestCase):
    """A modified residue (HETATM in the chain) is part of the chain and is read as the standard residue it comes from; the target needs only its backbone (decided 2026-12-16, 4BHU)."""

    def chain_with(self, comp, extra=(), skip=(), parent_table=""):
        rows = residue_rows("ALA", "A", 1, 0.0, seq=1) + residue_rows(comp, "A", 2, 3.8, group="HETATM", seq=2, extra=extra, skip=skip) + residue_rows("ALA", "A", 3, 7.6, seq=3)
        return st.read_structure(cif_text(rows, parent_table))

    def test_selenomethionine_is_methionine_and_the_chain_is_continuous(self):
        chains = self.chain_with("MSE", extra=(("CB", 0, 1.5, 0, "C"), ("CG", 0, 2.5, 1, "C"), ("SE", 0, 3.5, 2, "SE"), ("CE", 0, 4.5, 3, "C"), ("XX", 9, 9, 9, "C")))
        r = chains["A"][1]
        self.assertEqual((r.orig_name, r.name), ("MSE", "MET"))
        self.assertEqual(sorted(r.atoms), ["C", "CA", "CB", "CE", "CG", "N", "O", "SD"])   # SE is the SD of methionine; the atom that methionine does not have is dropped
        self.assertEqual(st.breaks(chains["A"]), [])
        self.assertEqual(len(st.select(chains, "A", "1-3")), 3)
        self.assertEqual([n["kind"] for n in chains.notes["A"]], ["modified"])
        self.assertIn("MSE (selenomethionine) in the file; it is read as MET", chains.notes["A"][0]["text"])

    def test_the_table_of_the_file_is_used_first(self):
        table = ("loop_\n_pdbx_struct_mod_residue.id\n_pdbx_struct_mod_residue.auth_asym_id\n_pdbx_struct_mod_residue.auth_comp_id\n"
                 "_pdbx_struct_mod_residue.auth_seq_id\n_pdbx_struct_mod_residue.parent_comp_id\n_pdbx_struct_mod_residue.details\n1 A ZZZ 2 GLY 'MY ODD GLYCINE'\n#\n")
        chains = self.chain_with("ZZZ", parent_table=table)
        self.assertEqual((chains["A"][1].orig_name, chains["A"][1].name), ("ZZZ", "GLY"))
        self.assertIn("ZZZ (my odd glycine)", chains.notes["A"][0]["text"])

    def test_a_residue_that_is_not_a_known_amino_acid_is_left_out_and_the_chain_is_cut(self):
        chains = self.chain_with("ZZZ")
        self.assertEqual([r.label for r in chains["A"]], ["1", "3"])
        self.assertEqual([n["kind"] for n in chains.notes["A"]], ["left_out"])
        self.assertEqual([(x[0], x[1]) for x in st.breaks(st.select(chains, "A", "1-3"))], [("1", "3")])

    def test_a_standard_residue_without_ca_is_left_out(self):
        chains = self.chain_with("SER", skip=("CA",))
        self.assertEqual([r.label for r in chains["A"]], ["1", "3"])
        self.assertIn("no N, CA or C atom", chains.notes["A"][0]["text"])

    def test_the_o_atom_is_placed_from_the_other_backbone_atoms(self):
        import math
        whole = st.read_structure(cif_text(residue_rows("ALA", "A", 1, 0.0, seq=1) + residue_rows("ALA", "A", 2, 3.8, seq=2) + residue_rows("ALA", "A", 3, 7.6, seq=3)))
        true_o = whole["A"][0].atoms["O"][:3]
        chains = st.read_structure(cif_text(residue_rows("ALA", "A", 1, 0.0, seq=1, skip=("O",)) + residue_rows("ALA", "A", 2, 3.8, seq=2) + residue_rows("ALA", "A", 3, 7.6, seq=3)))
        self.assertTrue(chains["A"][0].o_placed)
        self.assertEqual([n["kind"] for n in chains.notes["A"]], ["o_placed"])
        self.assertLess(math.dist(chains["A"][0].atoms["O"][:3], true_o), 1.0)    # the toy geometry is not a real peptide plane; real files: median 0.04 A (4BHU)
        self.assertAlmostEqual(math.dist(chains["A"][0].atoms["O"][:3], chains["A"][0].atoms["C"][:3]), 1.231, places=2)

    def test_the_o_atom_of_a_chain_end_is_taken_from_oxt(self):
        rows = residue_rows("ALA", "A", 1, 0.0, seq=1) + residue_rows("ALA", "A", 2, 3.8, seq=2, skip=("O",), extra=(("OXT", 2.4, -1.0, 0.0, "O"),))
        chains = st.read_structure(cif_text(rows))
        self.assertEqual(chains["A"][1].atoms["O"][:3], chains["A"][1].atoms["OXT"][:3])

    def test_a_nucleotide_chain_is_refused_as_a_target(self):
        rows = [dict(atom=a, comp="DA", chain="D", num=k, xyz=(k * 3.0, i, 0), seq=k) for k in (1, 2) for i, a in enumerate(("P", "C4'"))]
        chains = st.read_structure(cif_text(rows + residue_rows("ALA", "A", 1, 0.0, seq=1)))
        with self.assertRaises(st.StructureError) as cm:
            st.select(chains, "D", "1-2")
        self.assertIn("not amino acids", str(cm.exception))

    def test_the_pdb_to_cif_tool_keeps_a_modified_residue_in_its_chain(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server", "tools"))
        import pdb_to_cif

        def line(rec, k, name, res, num, x):
            return f"{rec:<6}{k:>5} {name:<4} {res:>3} A{num:>4}    {x:>8.3f}{0.0:>8.3f}{0.0:>8.3f}{1.0:>6.2f}{0.0:>6.2f}          {name.strip()[0]:>2}"
        lines = ["MODRES 1ABC MSE A    2  MET  SELENOMETHIONINE"]
        k = 0
        for num, res, rec in ((1, "ALA", "ATOM"), (2, "MSE", "HETATM"), (3, "ALA", "ATOM")):
            for n, x, _, _, _ in residue_atoms(3.8 * (num - 1)):
                k += 1
                lines.append(line(rec, k, n, res, num, x))
        lines.append(line("HETATM", k + 1, "O", "HOH", 301, 5.0))
        chains = st.read_structure(pdb_to_cif.convert("\n".join(lines) + "\n"))
        self.assertEqual([(r.label, r.orig_name, r.name) for r in chains["A"]], [("1", "ALA", "ALA"), ("2", "MSE", "MET"), ("3", "ALA", "ALA")])   # the water is not a residue
        self.assertEqual(st.breaks(chains["A"]), [])

    def test_the_one_row_form_of_a_category_is_read(self):
        rows = st._cif_category("data_x\n_pdbx_struct_mod_residue.id 1\n_pdbx_struct_mod_residue.auth_comp_id MLY\n_pdbx_struct_mod_residue.parent_comp_id LYS\n#\n", "pdbx_struct_mod_residue")
        self.assertEqual(rows, [dict(id="1", auth_comp_id="MLY", parent_comp_id="LYS")])

    def test_the_built_in_table_has_the_common_residues(self):
        for comp, parent in (("MSE", "MET"), ("MLY", "LYS"), ("SEP", "SER"), ("TPO", "THR"), ("PTR", "TYR"), ("CSO", "CYS"), ("HYP", "PRO")):
            self.assertEqual(st.MODIFIED[comp][0], parent)


    def test_not_a_structure(self):
        with self.assertRaises(st.StructureError):
            st.read_structure("hello world\n")


class SelectTests(unittest.TestCase):
    def setUp(self):
        self.chains = st.read_structure(make_cif())

    def test_range_uses_pdb_numbers_with_insertion_codes(self):
        sel = st.select(self.chains, "A", "11-13")
        self.assertEqual([r.label for r in sel], ["11", "12", "12A", "13"])
        self.assertEqual(st.breaks(sel), [])
        self.assertEqual([r.label for r in st.select(self.chains, "A", "12A-13")], ["12A", "13"])   # starts at the insertion-coded residue
        self.assertEqual([r.label for r in st.select(self.chains, "A", "12-12")], ["12"])           # plain 12 is not 12A

    def test_break_is_found_in_the_selection_and_in_the_preview(self):
        sel = st.select(self.chains, "A", "10-20")
        b = st.breaks(sel)
        self.assertEqual([(x[0], x[1]) for x in b], [("13", "20")])
        self.assertGreater(b[0][2], st.BOND_MAX)
        self.assertEqual(st.stretches(sel), ["10-13", "20"])
        self.assertEqual(st.stretches(st.select(self.chains, "A", "11-13")), ["11-13"])
        chain_a = [c for c in st.describe(self.chains) if c["chain"] == "A"][0]
        self.assertEqual([(x["after"], x["a"], x["b"]) for x in chain_a["breaks"]], [(4, "13", "20")])   # after the fifth residue of the chain
        self.assertEqual([c for c in st.describe(self.chains) if c["chain"] == "B"][0]["breaks"], [])

    def test_refusals(self):
        for chain, rng in [("Z", "1-5"), ("A", "1-5"), ("A", "13-11"), ("A", "abc")]:
            with self.assertRaises(st.StructureError, msg=f"{chain} {rng}"):
                st.select(self.chains, chain, rng)


class WriteTests(unittest.TestCase):
    def test_clean_cif_is_numbered_from_one_and_keeps_the_table(self):
        chains = st.read_structure(make_cif())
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
        self.text = make_cif()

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

    def test_a_break_in_the_selection_cuts_it_into_chains_of_the_model(self):
        """A:10-20 has residues missing between 13 and 20 (the file jumps from 13 to 20): the two continuous segments become chains B and C, both in the numbers 1..n."""
        cif, table, yaml, hot, warn, tc = self.prep([("A", "10-20")], [("A", "20", ["CA"]), ("A", "12A", ["CA"])])
        self.assertEqual(tc, [("B", 5), ("C", 1)])                              # residues 10, 11, 12, 12A, 13 | 20
        self.assertIn('contig: "50-120, /0, B1-5, /0, C1-1"', yaml)
        self.assertEqual(hot, [("C", 1, ["CA"]), ("B", 4, ["CA"])])             # 20 is residue 1 of chain C; 12A is residue 4 of chain B
        self.assertIn("sel('C/*/1/[CA]')", yaml)
        self.assertIn("sel('B/*/4/[CA]')", yaml)
        rows = [(r["upload_chain"], r["chain"], r["pdb_number"], r["icode"], r["model_number"], r["segment"]) for r in table]
        self.assertEqual(rows[0], ("A", "B", 10, "", 1, 1))
        self.assertEqual(rows[4], ("A", "B", 13, "", 5, 1))
        self.assertEqual(rows[5], ("A", "C", 20, "", 1, 2))
        self.assertEqual(len(warn), 1)
        self.assertIn("between 13 and 20", warn[0])
        self.assertIn("2 separate chains", warn[0])
        self.assertIn("B = 10-13", warn[0])
        self.assertIn("C = 20", warn[0])
        self.assertEqual(cif.count("_atom_site.label_asym_id"), 1)
        self.assertEqual({line.split()[6] for line in cif.splitlines() if line.startswith("ATOM")}, {"B", "C"})   # label_asym_id column of the clean file

    def test_a_continuous_selection_gives_no_warning_and_one_chain(self):
        *_, warn, tc = self.prep([("A", "10-13")], [])
        self.assertEqual((warn, tc), ([], [("B", 5)]))

    def test_chains_of_the_file_and_their_segments_are_numbered_in_the_order_of_the_selection(self):
        _, table, yaml, _, warn, tc = self.prep([("B", "1-1"), ("A", "10-20")], [])
        self.assertEqual(tc, [("B", 1), ("C", 5), ("D", 1)])                    # chain B of the file, then the two segments of chain A
        self.assertEqual([(r["upload_chain"], r["chain"], r["segment"]) for r in table][:1], [("B", "B", 1)])
        self.assertEqual(sorted({(r["upload_chain"], r["chain"], r["segment"]) for r in table}), [("A", "C", 1), ("A", "D", 2), ("B", "B", 1)])
        self.assertEqual(len(warn), 1)

    def test_a_modified_residue_goes_to_the_model_as_its_standard_residue_and_is_reported(self):
        rows = (residue_rows("ALA", "A", 1, 0.0, seq=1) + residue_rows("MSE", "A", 2, 3.8, group="HETATM", seq=2, extra=(("SE", 0, 3.5, 2, "SE"),))
                + residue_rows("ALA", "A", 3, 7.6, seq=3, skip=("O",)))
        self.text = cif_text(rows)
        cif, table, yaml, hot, warn, tc = self.prep([("A", "1-3")], [("A", "2", ["SD"])])
        self.assertEqual(tc, [("B", 3)])                                      # one chain: the modified residue is not a break
        self.assertEqual([(r["name"], r.get("file_name")) for r in table], [("ALA", None), ("MET", "MSE"), ("ALA", None)])
        self.assertIn("MET", cif)
        self.assertNotIn("MSE", cif)
        self.assertEqual(hot, [("B", 2, ["SD"])])                             # the selenium is the SD of methionine
        self.assertEqual(len(warn), 2)
        self.assertIn("1 modified residue", warn[0]); self.assertIn("2 MSE as MET", warn[0])
        self.assertIn("the O atom is missing in the file for residue 3", warn[1])

    def test_too_many_segments_are_refused_with_the_limit(self):
        import structure as s2
        rows = []
        for k in range(30):   # 30 residues, every neighbour 40 A apart: 30 segments
            rows += residue_rows("ALA", "A", k + 1, 40.0 * k, seq=k + 1)
        self.text = cif_text(rows)
        with self.assertRaises(spec.SpecError) as cm:
            self.prep([("A", "1-30")], [])
        self.assertIn("at most 25", str(cm.exception))


class FullLogTests(unittest.TestCase):
    """full_log.build: one text file with everything of a job folder; no secret, no e-mail address; says what is missing."""

    def make(self, tmp):
        import json, pathlib
        d = pathlib.Path(tmp) / "j1"
        for sub in ("inputs", "logs/seed101", "logs/seed102", "work/seed101/validation/esmfold2", "designs/seed101"):
            (d / sub).mkdir(parents=True)
        job = dict(id="j1", title="T", status="done", created="c", started="s", finished="f", timings=dict(total_s=12.3), user=dict(name="A. User", email="a.user@example.org"),
                   inputs=dict(binder_length_range="50-60", target_chains=[dict(id="B", residues=5)], hotspot_atoms=1, seeds=[101, 102], warnings=[], hotspots_typed=[dict(chain="B", res_id=2, atoms=["CA"])],
                               target_numbering=[dict(chain="B", pdb_number=10, icode="", name="ALA", model_number=1, upload_chain="A")], upload=dict(file="x.cif", stored="inputs/upload.pdb", sha256="ab")),
                   designs=[dict(id="seed101", binder_length=55)], failed_calls=[dict(seed=102, reason="the design model stopped with an error (X)", wall_s=3.0)],
                   recipe=dict(label="r"), settings=dict(batch_size=1), versions=dict(design_model="m"))
        (d / "job.json").write_text(json.dumps(job))
        (d / "request.json").write_text(json.dumps(dict(targets=["A:10-14"], seeds=[101, 102])))
        (d / "spec.yaml").write_text("contig: 50-60, /0, B1-5\n")
        (d / "logs" / "job.log").write_text("[10:00:00] stage: preparing the job\n[10:00:01] $ run_guarded.sh x   (its output: guard_stdout.txt)\n")
        (d / "logs" / "seed101" / "time.log").write_text("model output with the secret super-secret-value-123 inside\n")
        (d / "logs" / "seed102" / "time.log").write_text("Traceback (most recent call last):\nValueError: boom\n")
        (d / "work" / "seed101" / "design_info.json").write_text('{"binder_sequence": "AAAA"}')
        (d / "designs" / "seed101" / "metrics.json").write_text('{"metrics": {"iptm": 0.5}}')
        (d / "designs" / "seed101" / "design.pdb").write_text("ATOM\n")
        return d

    def test_every_section_is_there_with_the_real_content(self):
        import tempfile, full_log
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"SOME_API_KEY": "super-secret-value-123"}):
            text = full_log.build(self.make(tmp))
        for n in range(1, 12):
            self.assertRegex(text, rf"(?m)^{n}\. [A-Z]", f"section {n}")
        for needle in ("BINDER DESIGN APP: FULL LOG", "contig: 50-60, /0, B1-5", "stage: preparing the job", "call seed101", "call seed102", "result: a design was made (binder length 55)",
                       "result: NO DESIGN. After 3.0 s", "ValueError: boom", '"iptm": 0.5', "designs/seed101/design.pdb", "A. User", "A\t10\t\tALA\tB\t1\t",
                       "logs/environment.json: no such file", "END OF THE FULL LOG"):
            self.assertIn(needle, text)
        import hashlib
        self.assertIn(hashlib.sha256(b"ATOM\n").hexdigest(), text)   # the file list carries the SHA-256 of every file

    def test_no_secret_and_no_email_address(self):
        import tempfile, full_log
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"SOME_API_KEY": "super-secret-value-123"}):
            text = full_log.build(self.make(tmp))
        self.assertNotIn("super-secret-value-123", text)
        self.assertIn("[removed]", text)
        self.assertNotIn("a.user@example.org", text)

    def test_a_very_long_log_is_clipped_in_the_middle_and_says_so(self):
        import tempfile, full_log
        with tempfile.TemporaryDirectory() as tmp:
            d = self.make(tmp)
            (d / "logs" / "seed101" / "time.log").write_text("START\n" + "x" * (full_log.MAX_FILE_BYTES * 2) + "\nEND\n")
            text = full_log.build(d)
        self.assertIn("START", text)
        self.assertIn("END\n", text)
        self.assertIn("left out of the middle of this file", text)
        self.assertLess(len(text), full_log.MAX_FILE_BYTES + 100_000)

    def test_a_folder_without_a_record_still_gives_a_log(self):
        import tempfile, pathlib, full_log
        with tempfile.TemporaryDirectory() as tmp:
            text = full_log.build(pathlib.Path(tmp))
        self.assertIn("(no call has started)", text)
        self.assertIn("END OF THE FULL LOG", text)


class EnvironmentTests(unittest.TestCase):
    def test_environment_is_recorded_and_never_holds_the_key(self):
        import json
        from unittest import mock
        with mock.patch.dict(os.environ, {run_job.config.KEY_VAR: "super-secret-value-123"}):
            info = run_job.environment_info()
        text = json.dumps(info)
        self.assertNotIn("super-secret-value-123", text)
        self.assertIs(info["biohub_key_is_set"], True)
        self.assertEqual(info["biohub_key_variable"], run_job.config.KEY_VAR)
        for k in ("written", "python", "platform", "gpu", "design_environment", "validator_environment", "folding_model", "server_sha256sums_sha256"):
            self.assertIn(k, info)
        self.assertIn("interpreter", info["design_environment"])


class AllCallsFailedTests(unittest.TestCase):
    """A job in which no call gave a design is a failed job (4BHU chain C, 2026-12-16, was shown as "done" with 0 designs)."""

    def run_with(self, results):
        import json, pathlib, tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {run_job.config.KEY_VAR: "x"}):
            data = pathlib.Path(tmp)
            job = run_job.create_job(data, "j1", "x.cif", make_cif().encode(), ["A:10-13"], [], "50-60", [101, 102])
            calls = iter(results)
            with mock.patch.object(run_job, "run_one_seed", side_effect=lambda *a, **k: next(calls)):
                status = run_job.execute_job(data, "j1")
            return status, json.loads((data / "jobs" / "j1" / "job.json").read_text())

    def fail(self, seed, reason):
        return None, dict(seed=seed, reason=reason, wall_s=1.0, binder_length="not recorded")

    def test_no_design_at_all_is_a_failed_job_with_the_reason(self):
        status, job = self.run_with([self.fail(101, "the design model stopped with an error (X)"), self.fail(102, "the design model stopped with an error (X)")])
        self.assertEqual(status, "failed")
        self.assertEqual(job["status"], "failed")
        self.assertIn("none of the 2 calls gave one", job["message"])
        self.assertIn("the design model stopped with an error (X)", job["message"])
        self.assertEqual([f["seed"] for f in job["failed_calls"]], [101, 102])   # every call stays listed

    def test_different_reasons_are_pointed_to_the_list_of_calls(self):
        status, job = self.run_with([self.fail(101, "ran out of memory"), self.fail(102, "stopped by the guard")])
        self.assertEqual(status, "failed")
        self.assertIn("listed below", job["message"])

    def test_one_design_is_enough_for_a_finished_job(self):
        design = dict(id="seed102")
        import json, pathlib, tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {run_job.config.KEY_VAR: "x"}):
            data = pathlib.Path(tmp)
            run_job.create_job(data, "j2", "x.cif", make_cif().encode(), ["A:10-13"], [], "50-60", [101, 102])
            (data / "jobs" / "j2" / "work" / "seed102").mkdir(parents=True)
            (data / "jobs" / "j2" / "work" / "seed102" / "design_info.json").write_text(json.dumps(dict(hotspots=[])))
            calls = iter([self.fail(101, "ran out of memory"), (design, None)])
            with mock.patch.object(run_job, "run_one_seed", side_effect=lambda *a, **k: next(calls)), mock.patch.object(run_job, "write_designs_tsv"):
                self.assertEqual(run_job.execute_job(data, "j2"), "done")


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
