"""Tests of the local service (server/service/app.py) through its web interface, with the stand-in runner of test_worker.py (no GPU, no network).
Needs FastAPI, httpx and python-multipart, which esm-env has; elsewhere the tests are skipped.
Run:  /home/brandani/anaconda3/envs/esm-env/bin/python -I tests/test_service.py
Also tests server/start.sh (the start script) by running it with this Python.
"""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "server" / "service"))
try:
    from fastapi.testclient import TestClient
    import app as service
    HAVE = True
except ImportError:
    HAVE = False
from test_jobs import make_cif  # noqa: E402
from test_worker import STUB, wait_for  # noqa: E402

PDB = make_cif().encode()
FORM = dict(target=["A:10-13"], binder_length="50-60", seed=["101"])


@unittest.skipUnless(HAVE, "FastAPI is not installed in this Python")
class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = Path(self.tmp.name)
        self.env = mock.patch.dict(os.environ, {service.config.KEY_VAR: "test-value-not-a-key"})
        self.env.start()
        self.make()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.env.stop()
        self.tmp.cleanup()

    def make(self, **kw):
        app = service.create_app(self.data, command=lambda jid: [sys.executable, "-c", STUB, str(self.data), jid, "ok"], grace_s=2.0, **kw)
        self.client = TestClient(app)
        self.client.__enter__()

    def post_job(self, data=None, file=("5O45_like.cif", PDB), **over):
        form = dict(FORM, **over) if data is None else data
        return self.client.post("/api/jobs", data=form, files={"file": file})

    def job(self, jid):
        return self.client.get(f"/api/jobs/{jid}").json()

    def test_status(self):
        r = self.client.get("/api/status").json()
        self.assertTrue(r["biohub_key_set"])
        self.assertEqual(r["worker"], dict(running=None, queued=[]))
        self.assertNotIn("test-value-not-a-key", json.dumps(r))   # only whether the key is set, never its value

    def test_a_range_with_a_break_is_accepted_and_given_to_the_model_as_separate_chains(self):
        r = self.post_job(target=["A:10-20"], hotspot=["A:11:CA"])   # residues 13 and 20 are not bonded (residues missing from the file)
        self.assertEqual(r.status_code, 201, r.text)
        jid = r.json()["id"]
        j = self.job(jid)
        self.assertEqual([(c["id"], c["residues"]) for c in j["inputs"]["target_chains"]], [("B", 5), ("C", 1)])
        self.assertEqual(len(j["inputs"]["warnings"]), 1)
        self.assertIn("2 separate chains", j["inputs"]["warnings"][0])
        self.assertIn("between 13 and 20", j["inputs"]["warnings"][0])
        self.assertIn('contig: "50-120, /0, B1-5, /0, C1-1"'.replace("50-120", "50-60"), (self.data / "jobs" / jid / "spec.yaml").read_text())
        self.assertEqual({(r["upload_chain"], r["chain"], r["segment"]) for r in j["inputs"]["target_numbering"]}, {("A", "B", 1), ("A", "C", 2)})

    def test_a_job_is_stopped_on_request_and_can_be_run_again(self):
        self.client.__exit__(None, None, None)   # this test needs a runner that does not finish by itself
        app = service.create_app(self.data, command=lambda jid: [sys.executable, "-c", STUB, str(self.data), jid, "hang"], grace_s=2.0)
        self.client = TestClient(app)
        self.client.__enter__()
        jid = self.post_job().json()["id"]
        self.assertTrue(wait_for(lambda: self.job(jid)["status"] == "running"))
        r = self.client.post(f"/api/jobs/{jid}/stop")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["status"], "stopped")
        self.assertIn("Stopped on request", r.json()["message"])
        self.assertNotIn("runner", r.json())                                         # no process numbers in the public record
        self.assertEqual(self.client.post(f"/api/jobs/{jid}/stop").status_code, 409)   # nothing left to stop
        self.assertEqual(self.client.post("/api/jobs/j_nothing/stop").status_code, 404)
        listed = [j for j in self.client.get("/api/jobs").json()["jobs"] if j["id"] == jid][0]
        self.assertEqual(listed["status"], "stopped")
        r = self.client.post(f"/api/jobs/{jid}/rerun")                               # a stopped job can be run again with the same inputs
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(self.client.post(f"/api/jobs/{r.json()['id']}/stop").status_code, 200)   # and stopped again (it was queued or already running)

    def test_the_log_of_one_call_can_be_read_and_the_preview_lists_the_breaks(self):
        r = self.post_job()
        jid = r.json()["id"]
        self.assertTrue(wait_for(lambda: self.job(jid)["status"] == "done"))
        d = self.data / "jobs" / jid / "logs" / "seed101"
        d.mkdir(parents=True, exist_ok=True)
        (d / "time.log").write_text("\n".join(f"line {k}" for k in range(100)))
        r = self.client.get(f"/api/jobs/{jid}/log", params=dict(seed=101, lines=3))
        self.assertEqual(r.text, "line 97\nline 98\nline 99\n")
        self.assertEqual(self.client.get(f"/api/jobs/{jid}/log", params=dict(seed=999)).text, "")   # no such call: nothing, not an error
        self.assertEqual(self.client.get(f"/api/jobs/{jid}/log", params=dict(seed="../x")).status_code, 422)   # only a whole number is accepted
        chains = self.client.post("/api/inspect", files={"file": ("x.cif", PDB)}).json()["chains"]
        self.assertEqual([(b["a"], b["b"]) for b in chains[0]["breaks"]], [("13", "20")])
        self.assertEqual(chains[1]["breaks"], [])

    def test_the_full_log_is_a_download_with_everything_of_the_job(self):
        jid = self.post_job().json()["id"]
        self.assertTrue(wait_for(lambda: self.job(jid)["status"] == "done"))
        r = self.client.get(f"/api/jobs/{jid}/full-log")
        self.assertEqual(r.status_code, 200)
        self.assertIn(f'attachment; filename="{jid}_full_log.txt"', r.headers["content-disposition"])
        self.assertTrue(r.headers["content-type"].startswith("text/plain"))
        self.assertIn("BINDER DESIGN APP: FULL LOG OF ONE JOB", r.text)
        self.assertIn(jid, r.text)
        self.assertIn("A:10-13", r.text)                       # the request as given
        self.assertNotIn("test-value-not-a-key", r.text)        # the key is never in it
        self.assertEqual(self.client.get("/api/jobs/j_nothing/full-log").status_code, 404)
        self.assertEqual(self.client.get("/api/jobs/..%2Fx/full-log").status_code, 404)

    def test_the_whole_job_is_one_zip_with_every_design_and_nothing_secret(self):
        import io
        import zipfile
        jid = self.post_job().json()["id"]
        self.assertTrue(wait_for(lambda: self.job(jid)["status"] == "done"))
        # the stand-in runner makes no design: put two finished designs into the job folder, as the real runner leaves them
        jdir = self.data / "jobs" / jid
        job = json.loads((jdir / "job.json").read_text())
        job["designs"] = [dict(id=f"seed{k}", seed=k, binder_length=60, path=f"jobs/{jid}/designs/seed{k}") for k in (1, 2)]
        (jdir / "job.json").write_text(json.dumps(job))
        for k in (1, 2):
            dd = jdir / "designs" / f"seed{k}"
            dd.mkdir(parents=True)
            (dd / "design.cif").write_text("data_x\n")
            (dd / "design.pdb").write_text("END\n")
            (dd / "esmfold2.cif.gz").write_bytes(b"gz")
            (dd / "metrics.json").write_text(json.dumps(dict(metrics=dict(ipae_mean=3.5 + k, binder_length=60))))
            (dd / "sequence.json").write_text(json.dumps(dict(binder="MKV" * 20, target_chains=dict(A="ACDEFGHIKL"))))
            (dd / "esmfold2.json").write_text(json.dumps(dict(model="m", residues=[], plddt=[], pae=dict(file="esmfold2_pae.u8", shape=[2, 2], dtype="uint8", step_angstrom=0.125, row_major=True))))
            (dd / "esmfold2_pae.u8").write_bytes(bytes([0, 8, 16, 24]))
        r = self.client.get(f"/api/jobs/{jid}/download")
        self.assertEqual(r.status_code, 200)
        self.assertIn(f'attachment; filename="{jid}.zip"', r.headers["content-disposition"])
        self.assertEqual(r.headers["content-type"], "application/zip")
        z = zipfile.ZipFile(io.BytesIO(r.content))
        self.assertIsNone(z.testzip())
        names = set(z.namelist())
        for name in ("README.txt", "designs.csv", "metrics_glossary.csv", "sequences.fasta", "request.json", "full_log.txt",
                     "designs/seed1/design.cif", "designs/seed2/design.pdb", "designs/seed2/esmfold2.cif.gz", "designs/seed1/metrics.json", "designs/seed1/pae.csv"):
            self.assertIn(f"{jid}/{name}", names, name)
        self.assertTrue(any(n.startswith(f"{jid}/input/") for n in names))
        rows = z.read(f"{jid}/designs.csv").decode().splitlines()
        self.assertEqual(rows[0].split(",")[:4], ["number", "design", "seed", "ipae_mean"])
        self.assertEqual([r.split(",")[:3] for r in rows[1:]], [["1", "seed1", "1"], ["2", "seed2", "2"]])   # in the order of making, nothing sorted or dropped
        self.assertEqual(z.read(f"{jid}/designs/seed1/pae.csv").decode(), "0.000,1.000\n2.000,3.000\n")   # byte * 0.125 Å, the numbers of the button on the page
        fasta = z.read(f"{jid}/sequences.fasta").decode()
        self.assertIn(f">{jid}|seed2|target_chain_A|10 residues\nACDEFGHIKL\n", fasta)
        self.assertNotIn("test-value-not-a-key", b"".join(z.read(n) for n in names).decode("latin-1"))   # the key is in no file
        self.assertEqual(self.client.get("/api/jobs/j_nothing/download").status_code, 404)
        self.assertEqual(self.client.get("/api/jobs/..%2Fx/download").status_code, 404)

    def test_inspect_lists_chains_and_refuses_what_is_not_a_structure(self):
        r = self.client.post("/api/inspect", files={"file": ("x.cif", PDB)})
        self.assertEqual(r.status_code, 200)
        j = r.json()
        self.assertEqual([c["chain"] for c in j["chains"]], ["A", "B"])
        self.assertEqual(j["chains"][0]["residues"], 6)
        self.assertEqual(j["size_bytes"], len(PDB))
        pdb_format = b"HEADER    TEST\nATOM      1  N   ALA A  10       0.000   0.000   0.000  1.00  0.00           N\n"
        for body, why in [(b"hello world\n", "mmCIF"), (pdb_format, "PDB-format"), (b"\x00\x01\x02", "text file"), (b"", "empty")]:
            r = self.client.post("/api/inspect", files={"file": ("x", body)})
            self.assertEqual(r.status_code, 422, why)
            self.assertIn(why, r.json()["detail"])

    def test_a_job_is_created_queued_run_and_listed(self):
        r = self.post_job(hotspot=["A:11:CA"])
        self.assertEqual(r.status_code, 201, r.text)
        jid = r.json()["id"]
        self.assertRegex(jid, r"^j\d{8}_\d{6}_\d{3}_[0-9a-f]{4}$")
        self.assertTrue(wait_for(lambda: self.job(jid)["status"] == "done"))
        j = self.job(jid)
        self.assertNotIn("runner", j)
        self.assertEqual(j["inputs"]["upload"]["file"], "5O45_like.cif")
        self.assertEqual(j["inputs"]["upload"]["stored"], "inputs/upload.cif")   # the user's file name is not used as a path
        self.assertEqual(j["inputs"]["seeds"], [101])
        self.assertTrue((self.data / "jobs" / jid / "request.json").exists())
        rows = self.client.get("/api/jobs").json()["jobs"]
        self.assertEqual([x["id"] for x in rows], [jid])
        self.assertEqual(rows[0]["status"], "done")
        # the page reads the data folder as files; the finished job is listed in index.json
        self.assertTrue(wait_for(lambda: [x["id"] for x in self.client.get("/data/index.json").json()["jobs"]] == [jid]))   # refreshed when the runner process has ended
        self.assertEqual(self.client.get(f"/data/jobs/{jid}/job.json").status_code, 200)
        self.assertEqual(self.client.get(f"/api/jobs/{jid}/log").status_code, 200)

    def test_inputs_that_cannot_be_used_are_refused_with_a_plain_message_and_leave_nothing(self):
        cases = [
            (dict(target=["A:10-99"]), "not all in the file"),
            (dict(target=["Z:1-5"]), "chain 'Z' is not in the file"),
            (dict(target=[]), "at least one target"),
            (dict(binder_length=""), "binder length"),
            (dict(binder_length="120-50"), ""),
            (dict(seed=["x"]), "whole numbers"),
            (dict(seed=["5", "5"]), "different"),
            (dict(seed=[]), "at least one seed"),
            (dict(seed=[str(k) for k in range(101, 122)]), "at most 20 designs per job; this request asks for 21"),
            (dict(hotspot=["A:11:ZZ"]), "no atom named ZZ"),
            (dict(hotspot=["A:99:CA"]), "not in the selected"),
        ]
        for over, text in cases:
            r = self.post_job(**over)
            self.assertEqual(r.status_code, 422, (over, r.text))
            self.assertIsInstance(r.json()["detail"], str)
            self.assertIn(text, r.json()["detail"], over)
        r = self.client.post("/api/jobs", data=FORM, files={"file": ("x.cif", b"not a structure\n")})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(list((self.data / "jobs").iterdir()), [])   # nothing left behind by any refused job

    def test_without_the_key_nothing_is_accepted(self):
        with mock.patch.dict(os.environ):
            os.environ.pop(service.config.KEY_VAR)
            r = self.post_job()
        self.assertEqual(r.status_code, 503)
        self.assertIn(service.config.KEY_VAR, r.json()["detail"])
        self.assertEqual(list((self.data / "jobs").iterdir()), [])

    def test_a_file_over_the_limit_is_refused(self):
        self.client.__exit__(None, None, None)
        self.make(max_upload_mb=1)
        big = PDB + b"# " + b"x" * (1024 * 1024) + b"\n"
        for url, form in (("/api/inspect", None), ("/api/jobs", FORM)):
            r = self.client.post(url, data=form, files={"file": ("big.cif", big)})
            self.assertEqual(r.status_code, 413, url)
            self.assertIn("1 MB", r.json()["detail"])

    def test_unknown_or_odd_job_ids_are_not_found(self):
        for jid in ("nothere", "..", "%2e%2e", "a%2fb"):
            self.assertEqual(self.client.get(f"/api/jobs/{jid}").status_code, 404, jid)
            self.assertEqual(self.client.post(f"/api/jobs/{jid}/rerun").status_code, 404, jid)
        self.assertEqual(self.client.get("/data/%2e%2e/%2e%2e/etc/passwd").status_code, 404)

    def test_run_again_makes_a_new_job_with_the_same_inputs(self):
        jid = self.post_job(hotspot=["A:11:CA"], title="my title", rationale="because").json()["id"]
        self.assertTrue(wait_for(lambda: self.job(jid)["status"] == "done"))
        r = self.client.post(f"/api/jobs/{jid}/rerun")
        self.assertEqual(r.status_code, 201, r.text)
        new = r.json()["id"]
        self.assertNotEqual(new, jid)
        a, b = self.job(jid), self.job(new)
        self.assertEqual(b["rerun_of"], jid)
        for k in ("title", "rationale"):
            self.assertEqual(a[k], b[k])
        # the cleaned target file names its data block after the job, so the two files differ in that one word and nothing else (the hashes differ for that reason)
        ca, cb = [(self.data / "jobs" / i / "inputs" / "target_clean.cif").read_text().replace(i, "ID") for i in (jid, new)]
        self.assertEqual(ca, cb)
        self.assertEqual(a["inputs"]["upload"]["sha256"], b["inputs"]["upload"]["sha256"])
        self.assertEqual(a["inputs"]["hotspots_typed"], b["inputs"]["hotspots_typed"])
        self.assertEqual(a["inputs"]["seeds"], b["inputs"]["seeds"])
        self.assertEqual((self.data / "jobs" / jid / "spec.yaml").read_text().replace(jid, "ID"), (self.data / "jobs" / new / "spec.yaml").read_text().replace(new, "ID"))
        self.assertEqual(a["status"], "done")   # the first job was not touched
        self.assertTrue(wait_for(lambda: self.job(new)["status"] == "done"))

    def test_jobs_are_listed_newest_first_and_queued_ones_say_how_many_are_ahead(self):
        ids = [self.post_job(seed=[str(100 + k)]).json()["id"] for k in range(3)]
        rows = self.client.get("/api/jobs").json()["jobs"]
        self.assertEqual([r["id"] for r in rows], ids[::-1])
        ahead = {r["id"]: r["jobs_ahead"] for r in rows}
        self.assertEqual(ahead[ids[2]], max(a for a in ahead.values() if a is not None))   # the newest waits behind the others
        self.assertTrue(wait_for(lambda: all(self.job(i)["status"] == "done" for i in ids)))
        self.assertTrue(all(r["jobs_ahead"] is None for r in self.client.get("/api/jobs").json()["jobs"]))

    # ------------------------------------------------------------------ hotspot atoms and the page
    def atoms(self, **over):
        form = dict(target=["A:10-13"], residue=["A:10"], rule="exposed_top3", seed="1")
        form.update(over)
        return self.client.post("/api/hotspot-atoms", data=form, files={"file": ("x.cif", PDB)})

    def test_hotspot_rules_are_listed_with_a_default(self):
        j = self.client.get("/api/hotspot-rules").json()
        self.assertEqual(j["default"], "exposed_top3")
        self.assertEqual([r["id"] for r in j["rules"]], ["exposed_top3", "exposed_all", "sidechain_top3", "exposed_random3"])
        self.assertEqual((j["threshold"], j["probe"], j["max_per_residue"]), (1.0, 1.4, 3))

    def test_every_atom_is_reported_and_each_rule_flags_what_it_says(self):
        res = {rule: self.atoms(rule=rule).json()["residues"][0] for rule in ("exposed_all", "exposed_top3", "sidechain_top3", "exposed_random3")}
        base = res["exposed_all"]
        self.assertEqual((base["chain"], base["label"], base["name"]), ("A", "10", "ALA"))
        self.assertEqual([a["name"] for a in base["atoms"]], ["N", "CA", "C", "O", "CB"])      # the hydrogen and the second location of CB are not there
        exposed = [a["name"] for a in base["atoms"] if a["exposed"]]
        self.assertTrue(exposed and base["n_exposed"] == len(exposed))
        flagged = lambda r: [a["name"] for a in r["atoms"] if a["flagged"]]
        self.assertEqual(flagged(base), exposed)                                                # all exposed atoms
        top = sorted([a for a in base["atoms"] if a["exposed"]], key=lambda a: -a["sasa"])[:3]
        self.assertEqual(sorted(flagged(res["exposed_top3"])), sorted(a["name"] for a in top))  # the three with the largest exposed surface
        self.assertTrue(set(flagged(res["sidechain_top3"])) <= {"CB"})                          # backbone atoms are never flagged by this rule
        self.assertEqual(len(flagged(res["exposed_random3"])), min(3, len(exposed)))
        self.assertTrue(set(flagged(res["exposed_random3"])) <= set(exposed))

    def test_a_side_chain_that_is_cut_off_in_the_file_is_reported(self):
        r = self.atoms(target=["A:10-13"], residue=["A:12"]).json()["residues"][0]          # the file has only the backbone of this serine
        self.assertEqual((r["name"], r["side_chain_in_file"], r["side_chain_expected"]), ("SER", 0, 2))   # serine has CB and OG
        a10 = self.atoms(residue=["A:10"]).json()["residues"][0]
        self.assertEqual((a10["name"], a10["side_chain_in_file"], a10["side_chain_expected"]), ("ALA", 1, 1))   # alanine: CB is there

    def test_random_rule_is_reproducible_from_the_seed(self):
        pick = lambda seed: [a["name"] for a in self.atoms(rule="exposed_random3", seed=seed).json()["residues"][0]["atoms"] if a["flagged"]]
        self.assertEqual(pick("5"), pick("5"))
        self.assertEqual(self.atoms(rule="exposed_random3", seed="5").json()["seed"], 5)

    def test_hotspot_requests_that_cannot_be_used_say_why(self):
        for over, why in [(dict(residue=["A:20"]), "not in the selected target residues"), (dict(residue=["A:11-30"]), "not all in the file"), (dict(residue=["B:1"]), "not one of the target chains"),
                          (dict(rule="best"), "unknown rule"), (dict(seed="x"), "whole number"), (dict(residue=["56"]), "chain:residues"), (dict(residue=[]), "hotspot residues")]:
            r = self.atoms(**over)
            self.assertEqual(r.status_code, 422, over)
            self.assertIn(why, r.json()["detail"])

    def test_a_residue_outside_the_chosen_target_range_is_refused(self):
        r = self.atoms(target=["A:11-13"], residue=["A:10"])
        self.assertEqual(r.status_code, 422)
        self.assertIn("not in the selected target residues", r.json()["detail"])

    def test_a_design_file_is_read_back_and_a_foreign_file_is_refused(self):
        from test_design_cif import make_job, UPLOAD
        import design_cif
        job = make_job(self.data, user=dict(name="A. User", email="user@example.org"))
        cif = design_cif.write_for_design(job, "seed101").read_bytes()
        r = self.client.post("/api/design-file", files={"file": ("design.cif", cif)})
        self.assertEqual(r.status_code, 200, r.text)
        j = r.json()
        import base64
        self.assertEqual(base64.b64decode(j["upload"]["base64"]), UPLOAD)
        self.assertEqual((j["can_run_again"], j["request"]["targets"], j["user"]["email"], j["info"]["design_id"]), (True, ["A:10-12A"], "user@example.org", "seed101"))
        r = self.client.post("/api/design-file", files={"file": ("x.cif", b"data_x\n_cell.length_a 1\n")})
        self.assertEqual(r.status_code, 422)
        self.assertIn("no record of this app", r.json()["detail"])

    def test_who_made_a_job_and_what_it_was_loaded_from_are_kept(self):
        with mock.patch.dict(os.environ, {}), mock.patch.object(service.config, "LOCAL_USER", dict(name="Prof. X", email="x@example.org")):
            jid = self.post_job(data=dict(FORM, based_on="oldjob/seed101")).json()["id"]
        wait_for(lambda: self.job(jid)["status"] in ("done", "failed", "interrupted"))
        j = json.loads((self.data / "jobs" / jid / "job.json").read_text())
        self.assertEqual(j["user"], dict(name="Prof. X", email="x@example.org"))
        self.assertEqual(json.loads((self.data / "jobs" / jid / "request.json").read_text())["based_on"], "oldjob/seed101")

    def test_inspect_gives_the_residue_numbers_as_in_the_file(self):
        j = self.client.post("/api/inspect", files={"file": ("x.cif", PDB)}).json()
        self.assertEqual(j["chains"][0]["labels"], ["10", "11", "12", "12A", "13", "20"])

    def test_the_page_its_data_and_the_demo_are_served_from_one_address(self):
        web, demo = self.data / "w", self.data / "d"
        web.mkdir(); demo.mkdir()
        (web / "index.html").write_text("<p>page</p>"); (demo / "index.json").write_text("{}")
        (web / "figures").mkdir(); (web / "figures" / "f.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>")
        self.client.__exit__(None, None, None)
        self.make(web_dir=web, demo_dir=demo)
        r = self.client.get("/", follow_redirects=False)
        self.assertEqual((r.status_code, r.headers["location"]), (307, "/web/index.html"))
        self.assertEqual(self.client.get("/web/index.html").text, "<p>page</p>")
        self.assertTrue(self.client.get("/web/figures/f.svg").headers["content-type"].startswith("image/svg+xml"))  # a figure of the Learn page is drawn as an image
        for url in ("/web/index.html", "/web/config.json", "/demo/index.json", "/data/index.json"):                 # an updated page must never be mixed with old files from the browser's cache
            self.assertEqual(self.client.get(url).headers.get("cache-control"), "no-cache", url)
        cfg = self.client.get("/web/config.json").json()                                       # the page is told to use the service, whatever web/config.json says
        self.assertEqual((cfg["backend"], cfg["dataRoot"], cfg["demoRoot"], cfg["apiRoot"]), ("http", "/data", "/demo", "/api"))
        self.assertEqual(self.client.get("/demo/index.json").json(), {})
        self.assertEqual(self.client.get("/data/index.json").json()["jobs"], [])               # written at start, so the page never meets a missing index


@unittest.skipUnless(HAVE, "FastAPI is not installed in this Python")
class StartScriptTests(unittest.TestCase):
    """server/start.sh: it says what it found, refuses a busy port, and starts the service (stopped with Ctrl-C, i.e. SIGINT)."""

    SCRIPT = str(HERE.parent / "server" / "start.sh")

    def run_script(self, port, env_extra=None, drop_key=True, extra=()):
        import subprocess
        env = dict(os.environ, APP_SERVICE_PYTHON=sys.executable, **(env_extra or {}))
        if drop_key:
            env.pop(service.config.KEY_VAR, None)
        return subprocess.Popen(["bash", self.SCRIPT, "--port", str(port), "--data-dir", self.tmp.name, *extra], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def setUp(self):
        import socket
        self.tmp = tempfile.TemporaryDirectory()
        with socket.socket() as sk:
            sk.bind(("127.0.0.1", 0))
            self.port = sk.getsockname()[1]
        self.procs = []

    def tearDown(self):
        import signal
        for p in self.procs:
            if p.poll() is None:
                p.send_signal(signal.SIGINT)
                try:
                    p.wait(10)
                except Exception:
                    p.kill()
            if p.stdout:
                p.stdout.close()
        self.tmp.cleanup()

    def start(self, **kw):
        import urllib.request
        p = self.run_script(self.port, **kw)
        self.procs.append(p)
        for _ in range(60):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/status", timeout=1) as r:
                    return p, json.load(r)
            except Exception:
                if p.poll() is not None:
                    break
                time.sleep(0.5)
        self.fail("the service did not start: " + (p.stdout.read() if p.poll() is not None else "still waiting"))

    def stop(self, p):
        import signal
        p.send_signal(signal.SIGINT)
        out = p.communicate(timeout=15)[0]
        return out

    def test_without_key_warns_and_still_serves_the_page(self):
        p, status = self.start()
        self.assertFalse(status["biohub_key_set"])
        import urllib.request
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/web/index.html", timeout=3) as r:
            self.assertEqual(r.status, 200)
        out = self.stop(p)
        self.assertIn("WARNING: the environment variable " + service.config.KEY_VAR + " is not set", out)
        self.assertIn(f"http://127.0.0.1:{self.port}/", out)
        self.assertEqual(p.returncode, 0)

    def test_with_key_says_found_and_never_prints_the_value(self):
        secret = "not-a-real-key-0123456789"
        p, status = self.start(env_extra={service.config.KEY_VAR: secret}, drop_key=False)
        self.assertTrue(status["biohub_key_set"])
        out = self.stop(p)
        self.assertIn("Biohub key: found in the environment variable " + service.config.KEY_VAR, out)
        self.assertNotIn(secret, out)

    def test_busy_port_is_refused_with_a_message(self):
        p, _ = self.start()
        second = self.run_script(self.port)
        self.procs.append(second)
        out = second.communicate(timeout=20)[0]
        self.assertEqual(second.returncode, 1)
        self.assertIn(f"Port {self.port} is already in use", out)

    def test_bad_port_and_missing_python(self):
        import subprocess
        r = subprocess.run(["bash", self.SCRIPT, "--port", "abc"], capture_output=True, text=True, timeout=20)
        self.assertEqual(r.returncode, 2)
        self.assertIn("must be a number", r.stderr)
        r = subprocess.run(["bash", self.SCRIPT], capture_output=True, text=True, timeout=20, env=dict(os.environ, APP_SERVICE_PYTHON="/nonexistent/python"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("Cannot find the Python of the service", r.stderr)



@unittest.skipUnless(HAVE, "FastAPI is not installed in this Python")
class ReplayTests(unittest.TestCase):
    """tests/api_flow.py --self-test: the calls of the page replayed over HTTP against the real service (stand-in runner), in a separate process."""

    def test_replay_of_the_page_calls_passes(self):
        import subprocess
        r = subprocess.run([sys.executable, str(HERE / "api_flow.py"), "--self-test"], capture_output=True, text=True, timeout=300, env=dict(os.environ, APP_SERVICE_PYTHON=sys.executable))
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-2000:])
        self.assertIn(" 0 failed", r.stdout)
        self.assertGreaterEqual(r.stdout.count("\nok "), 30)


if __name__ == "__main__":
    unittest.main()
