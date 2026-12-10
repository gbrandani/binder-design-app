"""Tests of the local service (server/service/app.py) through its web interface, with the stand-in runner of test_worker.py (no GPU, no network).
Needs FastAPI, httpx and python-multipart, which esm-env has; elsewhere the tests are skipped.
Run:  /home/brandani/anaconda3/envs/esm-env/bin/python -I tests/test_service.py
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
from test_jobs import make_pdb  # noqa: E402
from test_worker import STUB, wait_for  # noqa: E402

PDB = make_pdb().encode()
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

    def post_job(self, data=None, file=("5O45_like.pdb", PDB), **over):
        form = dict(FORM, **over) if data is None else data
        return self.client.post("/api/jobs", data=form, files={"file": file})

    def job(self, jid):
        return self.client.get(f"/api/jobs/{jid}").json()

    def test_status(self):
        r = self.client.get("/api/status").json()
        self.assertTrue(r["biohub_key_set"])
        self.assertEqual(r["worker"], dict(running=None, queued=[]))
        self.assertNotIn("test-value-not-a-key", json.dumps(r))   # only whether the key is set, never its value

    def test_inspect_lists_chains_and_refuses_what_is_not_a_structure(self):
        r = self.client.post("/api/inspect", files={"file": ("x.pdb", PDB)})
        self.assertEqual(r.status_code, 200)
        j = r.json()
        self.assertEqual([c["chain"] for c in j["chains"]], ["A", "B"])
        self.assertEqual(j["chains"][0]["residues"], 6)
        self.assertEqual(j["size_bytes"], len(PDB))
        for body, why in [(b"hello world\n", "no ATOM"), (b"\x00\x01\x02", "text file"), (b"", "empty")]:
            r = self.client.post("/api/inspect", files={"file": ("x", body)})
            self.assertEqual(r.status_code, 422, why)
            self.assertIn(why, r.json()["detail"])

    def test_a_job_is_created_queued_run_and_listed(self):
        r = self.post_job(hotspot=["A:11:CA"])
        self.assertEqual(r.status_code, 201, r.text)
        jid = r.json()["id"]
        self.assertRegex(jid, r"^j\d{8}_\d{6}_[0-9a-f]{4}$")
        self.assertTrue(wait_for(lambda: self.job(jid)["status"] == "done"))
        j = self.job(jid)
        self.assertNotIn("runner", j)
        self.assertEqual(j["inputs"]["upload"]["file"], "5O45_like.pdb")
        self.assertEqual(j["inputs"]["upload"]["stored"], "inputs/upload.pdb")   # the user's file name is not used as a path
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
            (dict(hotspot=["A:11:ZZ"]), "no atom named ZZ"),
            (dict(hotspot=["A:99:CA"]), "not in the selected"),
        ]
        for over, text in cases:
            r = self.post_job(**over)
            self.assertEqual(r.status_code, 422, (over, r.text))
            self.assertIsInstance(r.json()["detail"], str)
            self.assertIn(text, r.json()["detail"], over)
        r = self.client.post("/api/jobs", data=FORM, files={"file": ("x.pdb", b"not a structure\n")})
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
        big = PDB + b"REMARK " + b"x" * (1024 * 1024) + b"\n"
        for url, form in (("/api/inspect", None), ("/api/jobs", FORM)):
            r = self.client.post(url, data=form, files={"file": ("big.pdb", big)})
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


if __name__ == "__main__":
    unittest.main()
