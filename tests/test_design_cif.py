#!/usr/bin/env python3
"""The design file (mmCIF with the record of the job): what is written is what is read back, and the numbers of the user's file are on the target.

Run:  python3 -I tests/test_design_cif.py     (python of the service: numpy and biotite; no network, no GPU)
"""
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server" / "jobs"))
try:
    import design_cif as dc
    HAVE = True
except ImportError:
    HAVE = False

UPLOAD = b"HEADER  a made-up upload\nATOM      1  CA  ALA A  10       0.000   0.000   0.000  1.00  0.00           C\nEND\n"


def pdb_line(i, name, res, chain, num, x):
    return f"ATOM  {i:5d}  {name:<3s} {res:>3s} {chain}{num:4d}    {x:8.3f}{0.0:8.3f}{0.0:8.3f}  1.00  0.00           C"


def make_job(root, user=None, with_request=True, upload=UPLOAD, request=None):
    job = Path(root) / "job1"
    (job / "designs" / "seed101").mkdir(parents=True)
    (job / "inputs").mkdir()
    lines = [pdb_line(1, "CA", "GLY", "A", 1, 0), pdb_line(2, "CA", "SER", "A", 2, 3.8), pdb_line(3, "CA", "ALA", "B", 1, 20), pdb_line(4, "CA", "LYS", "B", 2, 23.8), "END"]
    (job / "designs" / "seed101" / "design.pdb").write_text("\n".join(lines) + "\n")
    (job / "designs" / "seed101" / "sequence.json").write_text(json.dumps(dict(binder="GS", target_chains=dict(B="AK"))))
    (job / "designs" / "seed101" / "metrics.json").write_text(json.dumps(dict(job="job1", design="seed101", seed=101, metrics=dict(iptm=0.5, ipae_mean=12.25, epitope_recovery=None),
                                                                            generation=dict(wall_s=70, gpu_peak_MiB=3600))))
    numbering = [dict(chain="B", pdb_number=10, icode="", name="ALA", model_number=1, upload_chain="A"), dict(chain="B", pdb_number=12, icode="A", name="LYS", model_number=2, upload_chain="A")]
    j = dict(format_version=1, id="job1", created="2026-12-11T10:00:00+09:00", title="it's a \"title\"; with # signs", rationale="line one\nline two", rerun_of=None, user=user,
             recipe=dict(label="Target given as backbone", atoms_given="N, CA, C, O", coordinates="internal"), versions=dict(design_model="RFD4-Proteina", validator="ESMFold2-Fast"),
             settings=dict(preset="quickstart", precision="fp32", sampling_steps=60), inputs=dict(target_numbering=numbering))
    (job / "job.json").write_text(json.dumps(j))
    if with_request:
        (job / "request.json").write_text(json.dumps(request or dict(display_name="my target.pdb", stored="upload.pdb", targets=["A:10-12A"], hotspots=["A:10:CA"], binder_length="2-2", seeds=[101],
                                                                     title=None, rationale="line one\nline two")))
        (job / "inputs" / "upload.pdb").write_bytes(upload)
    return job


@unittest.skipUnless(HAVE, "biotite is not installed in this Python")
class DesignFile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_what_is_written_is_what_is_read(self):
        job = make_job(self.tmp.name, user=dict(name="A. User", email="user@example.org"))
        out = dc.write_for_design(job, "seed101")
        r = dc.read_text(out.read_text())
        self.assertEqual((r["info"]["job_id"], r["info"]["design_id"], r["info"]["seed"], r["info"]["binder_sequence"]), ("job1", "seed101", "101", "GS"))
        self.assertEqual(r["info"]["title"], "it's a \"title\"; with # signs")
        self.assertEqual(r["info"]["rationale"], "line one\nline two")
        self.assertEqual(r["user"], dict(name="A. User", email="user@example.org"))
        self.assertEqual(r["request"], json.loads((job / "request.json").read_text()))
        self.assertEqual(r["upload"]["bytes"], UPLOAD)
        self.assertEqual(r["upload"]["name"], "my target.pdb")
        self.assertEqual(r["metrics"], dict(iptm=0.5, ipae_mean=12.25, epitope_recovery=None))
        self.assertEqual(r["numbering"][1], dict(model_chain="B", model_number="2", file_chain="A", file_number="12", file_insertion_code="A", residue_name="LYS"))
        self.assertEqual(r["versions"]["design_model"], "RFD4-Proteina")
        self.assertEqual(r["settings"]["sampling_steps"], "60")

    def test_the_target_carries_the_numbers_of_the_users_file_and_the_chains_stay_the_models(self):
        import biotite.structure.io.pdbx as pdbx, io
        job = make_job(self.tmp.name)
        b = pdbx.CIFFile.read(io.StringIO(dc.write_for_design(job, "seed101").read_text())).block["atom_site"]
        rows = list(zip(b["label_asym_id"].as_array(str), b["label_seq_id"].as_array(int), b["auth_asym_id"].as_array(str), b["auth_seq_id"].as_array(int), b["pdbx_PDB_ins_code"].as_array(str)))
        self.assertEqual(rows, [("A", 1, "A", 1, "?"), ("A", 2, "A", 2, "?"), ("B", 1, "B", 10, "?"), ("B", 2, "B", 12, "A")])

    def test_a_job_without_request_and_upload_is_a_file_that_cannot_be_run_again(self):
        r = dc.read_text(dc.write_for_design(make_job(self.tmp.name, with_request=False), "seed101").read_text())
        self.assertIsNone(r["request"])
        self.assertIsNone(r["upload"])
        self.assertEqual(r["user"], dict(name=None, email=None))   # nobody signed in: the fields are empty

    def test_files_that_are_not_ours_or_were_changed_are_refused_with_a_sentence(self):
        text = dc.write_for_design(make_job(self.tmp.name), "seed101").read_text()
        with self.assertRaisesRegex(dc.DesignFileError, "no record of this app"):
            dc.read_text("\n".join(ln for ln in text.splitlines() if not ln.startswith("_bdapp_file")))
        with self.assertRaisesRegex(dc.DesignFileError, "not a readable mmCIF"):
            dc.read_text("this is not a cif file at all \x00")
        with self.assertRaisesRegex(dc.DesignFileError, "format version 99"):
            dc.read_text(text.replace("_bdapp_file.format_version   1", "_bdapp_file.format_version   99"))
        bad = text.replace(dc.hashlib.sha256(UPLOAD).hexdigest(), "0" * 64)                       # the stored checksum no longer matches the stored file
        with self.assertRaisesRegex(dc.DesignFileError, "does not match its checksum"):
            dc.read_text(bad)

    def test_the_file_is_plain_mmcif_that_other_programs_can_read(self):
        import biotite.structure.io.pdbx as pdbx, io
        text = dc.write_for_design(make_job(self.tmp.name), "seed101").read_text()
        self.assertTrue(text.startswith("data_job1__seed101"))
        s = pdbx.get_structure(pdbx.CIFFile.read(io.StringIO(text)), model=1)
        self.assertEqual((s.array_length(), sorted(set(s.chain_id))), (4, ["A", "B"]))
        self.assertTrue(all(len(ln) <= 2048 for ln in text.splitlines()), "no line longer than the 2048 characters of the mmCIF specification")


if __name__ == "__main__":
    unittest.main(verbosity=1)
