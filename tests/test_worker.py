"""Tests of server/service/worker.py: one job at a time in order of creation, a runner that dies, the restart rule, stopping a job with everything it started.
Standard library only; a small stand-in script replaces the real runner, so no GPU and no network are used.   Run:  python3 -I tests/test_worker.py
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server" / "service"))
import worker as wk  # noqa: E402

# The stand-in runner: argv = data dir, job id, mode. "ok" runs 0.4 s and finishes; "crash" exits with code 3 without touching the job file;
# "hang" starts a child process in the same group and then waits for a minute; "stubborn" does the same but ignores SIGTERM (so does its child: ignoring is inherited).
STUB = r'''
import json, os, subprocess, sys, time
from pathlib import Path
data, jid, mode = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
jf = data / "jobs" / jid / "job.json"
def put(**kw):
    j = json.loads(jf.read_text()); j.update(kw); jf.write_text(json.dumps(j))
def event(what):
    with open(data / "events.txt", "a") as fh:
        fh.write(f"{time.time():.3f} {jid} {what}\n")
if mode == "crash":
    sys.exit(3)
put(status="running", runner=dict(pid=os.getpid(), pgid=os.getpgid(0)))
event("start")
if mode in ("hang", "stubborn"):
    if mode == "stubborn":
        import signal
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    child = subprocess.Popen(["sleep", "60"])
    (data / "child.pid").write_text(str(child.pid))
    time.sleep(60)
time.sleep(0.4)
put(status="done", finished="x", designs=[])
event("end")
'''


def write_job(data, jid, created, status="queued", designs=0):
    d = Path(data) / "jobs" / jid
    d.mkdir(parents=True)
    job = dict(id=jid, created=created, status=status, title=jid, target=jid + "_t", variant="recipe", designs=[dict(id=f"seed{k}") for k in range(designs)], failed_calls=[],
               inputs=dict(binder_length_range="50-60", target_chains=[], hotspots=[], hotspot_atoms=0, seeds=[1]), progress=None, message=None)
    (d / "job.json").write_text(json.dumps(job))


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:  # a zombie is dead for our purpose
        return Path(f"/proc/{pid}/stat").read_text().split(")")[-1].split()[0] != "Z"
    except OSError:
        return False


def wait_for(cond, seconds=15.0):
    end = time.time() + seconds
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = Path(self.tmp.name)
        self.modes = {}

    def tearDown(self):
        self.w.shutdown() if hasattr(self, "w") and self.w.thread else None
        self.tmp.cleanup()

    def worker(self, grace=2.0):
        self.w = wk.Worker(self.data, lambda jid: [sys.executable, "-c", STUB, str(self.data), jid, self.modes.get(jid, "ok")], grace_s=grace)
        return self.w

    def status(self, jid):
        return json.loads((self.data / "jobs" / jid / "job.json").read_text())["status"]

    def test_jobs_run_one_at_a_time_in_order_of_creation(self):
        write_job(self.data, "c", "2026-12-10T10:00:03+00:00")
        write_job(self.data, "a", "2026-12-10T10:00:01+00:00")
        write_job(self.data, "b", "2026-12-10T10:00:02+00:00")
        w = self.worker()
        self.assertEqual(w.queued_ids(), ["a", "b", "c"])
        self.assertEqual([w.jobs_ahead(i) for i in "abc"], [0, 1, 2])
        w.start_loop()   # start() would first apply the restart rule, which marks queued jobs interrupted
        self.assertTrue(wait_for(lambda: all(self.status(i) == "done" for i in "abc")))
        ev = [l.split() for l in (self.data / "events.txt").read_text().splitlines()]
        self.assertEqual([(e[1], e[2]) for e in ev], [("a", "start"), ("a", "end"), ("b", "start"), ("b", "end"), ("c", "start"), ("c", "end")])  # never two at once
        self.assertTrue(wait_for(lambda: w.snapshot() == dict(running=None, queued=[])))   # the process of the last job ends a moment after it wrote "done"
        self.assertTrue((self.data / "index.json").exists())  # refreshed after each job

    def test_a_runner_that_dies_leaves_a_failed_job_not_a_stuck_one(self):
        write_job(self.data, "x", "2026-12-10T10:00:01+00:00")
        write_job(self.data, "y", "2026-12-10T10:00:02+00:00")
        self.modes["x"] = "crash"
        w = self.worker()
        w.start_loop()
        self.assertTrue(wait_for(lambda: self.status("y") == "done"))   # the queue went on
        j = json.loads((self.data / "jobs" / "x" / "job.json").read_text())
        self.assertEqual(j["status"], "failed")
        self.assertIn("exit code 3", j["message"])

    def test_a_running_job_is_stopped_on_request_with_everything_it_started_and_keeps_its_designs(self):
        write_job(self.data, "h", "2026-12-10T10:00:01+00:00", designs=0)
        self.modes["h"] = "hang"
        w = self.worker()
        w.start_loop()
        self.assertTrue(wait_for(lambda: (self.data / "child.pid").exists() and self.status("h") == "running"))
        child = int((self.data / "child.pid").read_text())
        jf = self.data / "jobs" / "h" / "job.json"
        j = json.loads(jf.read_text()); j["designs"] = [dict(id="seed1"), dict(id="seed2")]; jf.write_text(json.dumps(j))   # two designs were finished when the stop came
        self.assertEqual(w.stop_job("h"), "stopped_running")
        self.assertEqual(self.status("h"), "stopped")
        j = json.loads(jf.read_text())
        self.assertIn("Stopped on request", j["message"])
        self.assertIn("2 finished designs are kept", j["message"])
        self.assertTrue(j["finished"])
        self.assertEqual(len(j["designs"]), 2)
        self.assertTrue(wait_for(lambda: not alive(child)))     # the child of the runner went with it
        self.assertTrue(wait_for(lambda: w.snapshot()["running"] is None))
        time.sleep(0.5)
        self.assertEqual(self.status("h"), "stopped")           # the worker did not turn it into "failed" afterwards
        self.assertIn("stopped on request", (self.data / "jobs" / "h" / "logs" / "job.log").read_text())
        self.assertEqual(w.stop_job("h"), "not_active")         # a second request finds nothing to stop

    def test_a_queued_job_is_stopped_before_it_starts_and_never_runs(self):
        write_job(self.data, "h", "2026-12-10T10:00:01+00:00")
        write_job(self.data, "q", "2026-12-10T10:00:02+00:00")
        self.modes["h"] = "hang"
        w = self.worker()
        w.start_loop()
        self.assertTrue(wait_for(lambda: self.status("h") == "running"))
        self.assertEqual(w.stop_job("q"), "stopped")
        self.assertEqual(self.status("q"), "stopped")
        self.assertEqual(w.stop_job("h"), "stopped_running")    # the queue goes on without it
        time.sleep(1.0)
        ev = (self.data / "events.txt").read_text()
        self.assertNotIn(" q ", ev)                             # q never started
        write_job(self.data, "z", "2026-12-10T10:00:09+00:00")
        self.assertTrue(wait_for(lambda: self.status("z") == "done"))   # a job added later still runs

    def test_a_finished_job_cannot_be_stopped(self):
        write_job(self.data, "d", "2026-12-10T10:00:03+00:00", "done", designs=2)
        write_job(self.data, "n", "2026-12-10T10:00:04+00:00", "running", designs=1)   # a "running" job that this service did not start is not its to stop
        w = self.worker()
        self.assertEqual(w.stop_job("d"), "not_active")
        self.assertEqual(w.stop_job("n"), "not_active")
        self.assertEqual(w.stop_job("nothing"), "not_active")
        self.assertEqual((self.status("d"), self.status("n")), ("done", "running"))

    def test_restart_marks_unfinished_jobs_interrupted_and_leaves_the_others(self):
        write_job(self.data, "q", "2026-12-10T10:00:01+00:00", "queued")
        write_job(self.data, "r", "2026-12-10T10:00:02+00:00", "running", designs=1)
        write_job(self.data, "d", "2026-12-10T10:00:03+00:00", "done", designs=2)
        write_job(self.data, "f", "2026-12-10T10:00:04+00:00", "failed")
        w = self.worker()
        self.assertEqual(sorted(w.recover()), ["q", "r"])
        self.assertEqual([self.status(i) for i in "qrdf"], ["interrupted", "interrupted", "done", "failed"])
        j = json.loads((self.data / "jobs" / "r" / "job.json").read_text())
        self.assertIn("1 finished design(s) are kept", j["message"])
        self.assertIn("run again", j["message"])
        self.assertTrue(j["finished"])

    def test_restart_stops_a_runner_that_outlived_the_service(self):
        write_job(self.data, "r", "2026-12-10T10:00:02+00:00", "running")
        # looks like the real runner to the check (its command line names run_job.py and the job id) and leads its own group, as the service starts it
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", "run_job.py", "r"], start_new_session=True)
        try:
            jf = self.data / "jobs" / "r" / "job.json"
            j = json.loads(jf.read_text())
            j["runner"] = dict(pid=p.pid, pgid=os.getpgid(p.pid))
            jf.write_text(json.dumps(j))
            self.worker().recover()
            p.wait(timeout=5)   # gone (and reaped here, as init would)
            self.assertIn("still alive and was stopped", json.loads(jf.read_text())["message"])
        finally:
            if p.poll() is None:
                p.kill()

    def test_restart_does_not_touch_a_process_that_only_has_the_same_number(self):
        write_job(self.data, "r", "2026-12-10T10:00:02+00:00", "running")
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)   # not a runner of this job
        try:
            jf = self.data / "jobs" / "r" / "job.json"
            j = json.loads(jf.read_text())
            j["runner"] = dict(pid=other.pid, pgid=os.getpgid(other.pid))
            jf.write_text(json.dumps(j))
            self.worker().recover()
            self.assertIsNone(other.poll())   # still running
            self.assertEqual(self.status("r"), "interrupted")
            self.assertNotIn("still alive", json.loads(jf.read_text())["message"])
        finally:
            other.kill()
            other.wait()

    def test_stopping_the_service_stops_the_job_and_everything_it_started(self):
        w = self.worker()
        w.start()                                      # a clean start: nothing to recover
        write_job(self.data, "h", "2026-12-10T10:00:01+00:00")
        self.modes["h"] = "hang"
        w.notify()
        self.assertTrue(wait_for(lambda: (self.data / "child.pid").exists() and self.status("h") == "running"))
        child = int((self.data / "child.pid").read_text())
        self.assertTrue(alive(child))
        w.shutdown()
        self.assertEqual(self.status("h"), "interrupted")
        self.assertIn("run again", json.loads((self.data / "jobs" / "h" / "job.json").read_text())["message"])
        self.assertTrue(wait_for(lambda: not alive(child), 5), "the child process of the job is still running")

    def test_a_job_that_ignores_the_stop_request_is_killed_after_the_grace_time(self):
        w = self.worker(grace=1.0)
        w.start()
        write_job(self.data, "s", "2026-12-10T10:00:01+00:00")
        self.modes["s"] = "stubborn"
        w.notify()
        self.assertTrue(wait_for(lambda: (self.data / "child.pid").exists() and self.status("s") == "running"))
        child = int((self.data / "child.pid").read_text())
        t0 = time.time()
        w.shutdown()
        self.assertTrue(wait_for(lambda: not alive(child), 5), "the child process of the job is still running")
        self.assertGreaterEqual(time.time() - t0, 1.0)   # it was given the grace time first
        self.assertEqual(self.status("s"), "interrupted")

    def test_a_job_waiting_at_a_clean_start_is_interrupted_not_run(self):
        write_job(self.data, "w", "2026-12-10T10:00:01+00:00")
        w = self.worker()
        w.start()
        time.sleep(1.0)
        self.assertEqual(self.status("w"), "interrupted")
        self.assertFalse((self.data / "events.txt").exists())   # it was never started
        self.assertIn("waiting in the queue", json.loads((self.data / "jobs" / "w" / "job.json").read_text())["message"])


if __name__ == "__main__":
    unittest.main()
