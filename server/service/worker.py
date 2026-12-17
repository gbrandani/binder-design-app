"""Queue and worker of the local service: one job at a time, first come first served. Standard library only (testable without the web framework).

Jobs are folders on disk (server/jobs/run_job.py writes them); the queue is nothing more than "the jobs whose job.json says queued, oldest first". Nothing is kept in
memory that cannot be read back from the files, so a restart of the service loses nothing except the run that was in progress.

Each job is run as a separate process (python run_job.py --execute-only) in its own process group. Stopping a job is therefore stopping that group: the runner, the
guard script and the design model go together.

Stopping on request (decided with the operator, 2026-12-16): stop_job() ends a queued job before it starts, or a running job by stopping its process group; the
designs that are finished stay, the call in progress is lost, and the job gets the status "stopped".

Restart rule (decided with the operator, 2026-12-10): when the service starts, every job that is still "running" or "queued" is stopped (a runner process that
outlived the service is killed) and marked "interrupted", with a message saying it can be run again (run_job.rerun_job). The same happens to the running job when the
service is stopped. Nothing is started again by itself, so no GPU time or Biohub call is spent on something nobody asked for after a restart.
"""
import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "jobs"))
import local_index  # noqa: E402
from run_job import jdump, now  # noqa: E402

INTERRUPTED = ("This job did not finish because the service (or the machine) was stopped while it was {where}. {kept}"
               "Nothing is started again by itself. The same inputs can be run again as a new job.")


def kill_group(pgid, proc=None, grace_s=10.0):
    """SIGTERM to a whole process group, SIGKILL after grace_s to whatever is left. proc: the Popen of the group leader if we started it (it is then reaped)."""
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        return
    end = time.time() + grace_s
    while time.time() < end:
        if proc is not None:
            if proc.poll() is not None:
                break
        else:
            try:
                os.killpg(pgid, 0)
            except ProcessLookupError:
                return
        time.sleep(0.1)
    try:
        os.killpg(pgid, signal.SIGKILL)   # the leader may be gone while a child (for example a data-loader worker) is not
    except ProcessLookupError:
        pass
    if proc is not None:
        proc.wait()


class Worker:
    def __init__(self, data_dir, command, grace_s=10.0):
        """command(job_id) -> argument list that runs that job (and updates its job.json)."""
        self.data_dir = Path(data_dir)
        self.jobs_dir = self.data_dir / "jobs"
        self.command, self.grace_s = command, grace_s
        self.lock = threading.Lock()
        self.wake = threading.Event()
        self.stopping = threading.Event()
        self.current = None      # (job id, Popen) while a runner process exists
        self.stop_asked = set()  # ids of the jobs that stop_job() is stopping: _run() must not mark them failed
        self.thread = None

    # ---- the job files
    def read(self, job_id):
        try:
            return json.loads((self.jobs_dir / job_id / "job.json").read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            return None

    def all_jobs(self):
        out = []
        for jf in self.jobs_dir.glob("*/job.json"):
            j = self.read(jf.parent.name)
            if j:
                out.append(j)
        return sorted(out, key=lambda j: (j["created"], j["id"]))

    def queued_ids(self):
        return [j["id"] for j in self.all_jobs() if j["status"] == "queued"]

    def jobs_ahead(self, job_id):
        """How many jobs will start or finish before this queued job starts: the one running (if any) and the queued ones created earlier. None if it is not queued."""
        ids = self.queued_ids()
        if job_id not in ids:
            return None
        with self.lock:
            running = 1 if self.current and self.current[0] != job_id else 0
        return running + ids.index(job_id)

    def snapshot(self):
        with self.lock:
            running = self.current[0] if self.current else None
        return dict(running=running, queued=[i for i in self.queued_ids() if i != running])

    def _mark(self, job_id, status, message):
        j = self.read(job_id)
        if j is None:
            return
        j.update(status=status, finished=now(), message=message)
        jdump(self.jobs_dir / job_id / "job.json", j)

    # ---- stop on request
    def stop_job(self, job_id):
        """Stop a queued or running job on request. Returns "stopped" (it was queued: it never started), "stopped_running" (the runner and everything it started were stopped; the
        finished designs are kept) or "not_active" (the job is not queued or running any more). The status becomes "stopped"."""
        with self.lock:
            cur = self.current
            running_here = cur is not None and cur[0] == job_id
            if running_here:
                self.stop_asked.add(job_id)   # before the kill, so that _run() sees it when the runner ends
                proc = cur[1]
        j = self.read(job_id)
        if j is None or j["status"] not in ("queued", "running"):
            with self.lock:
                self.stop_asked.discard(job_id)
            return "not_active"
        if not running_here:
            if j["status"] == "running":   # a runner that this service did not start: not ours to stop
                return "not_active"
            self._mark(job_id, "stopped", "Stopped on request before it started.")
            self._log(job_id, "stopped on request before it started")
            self._refresh_index()
            return "stopped"
        stage = (j.get("progress") or {}).get("label")
        kill_group(proc.pid, proc, self.grace_s)
        j = self.read(job_id) or j
        n = len(j.get("designs", []))
        kept = (f"{n} finished design{'s' if n != 1 else ''} {'are' if n != 1 else 'is'} kept." if n else "No design was finished.")
        self._mark(job_id, "stopped", f"Stopped on request while it was running ({stage}). {kept} The call in progress is lost." if stage else f"Stopped on request while it was running. {kept}")
        self._log(job_id, f"stopped on request ({stage or 'running'}); {kept}")
        self._refresh_index()
        return "stopped_running"

    def _log(self, job_id, text):
        try:
            with open(self.jobs_dir / job_id / "logs" / "job.log", "a", encoding="utf-8") as fh:
                fh.write(f"[{time.strftime('%H:%M:%S')}] {text}\n")
        except OSError:
            pass

    def _refresh_index(self):
        try:
            local_index.write_index(self.data_dir)
        except Exception as e:  # the listing is a convenience
            print(f"could not refresh index.json: {e}", file=sys.stderr, flush=True)

    # ---- start, stop
    def start(self):
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self.recover()
        local_index.write_index(self.data_dir)
        self.start_loop()

    def start_loop(self):
        """Start taking jobs from the queue (start() does this after the restart rule has been applied)."""
        self.thread = threading.Thread(target=self._loop, name="job-worker", daemon=True)
        self.thread.start()

    def shutdown(self):
        self.stopping.set()
        self.wake.set()
        if self.thread:
            self.thread.join(timeout=self.grace_s + 10)

    def notify(self):
        self.wake.set()

    def recover(self):
        """The restart rule (module docstring). Returns the ids of the jobs marked interrupted."""
        hit = []
        for j in self.all_jobs():
            if j["status"] not in ("queued", "running"):
                continue
            killed = self._kill_orphan(j) if j["status"] == "running" else False
            stage = (j.get("progress") or {}).get("label")
            where = ("waiting in the queue" if j["status"] == "queued" else f"running ({stage})" if stage else "running")
            kept = f"{len(j.get('designs', []))} finished design(s) are kept. " if j.get("designs") else ""
            self._mark(j["id"], "interrupted", INTERRUPTED.format(where=where, kept=kept) + (" A runner process from before was still alive and was stopped." if killed else ""))
            hit.append(j["id"])
        return hit

    def _kill_orphan(self, job):
        """A runner that outlived the service: stop it if the process with that number is really this job's runner (the number may belong to something else after a reboot)."""
        r = job.get("runner") or {}
        pid, pgid = r.get("pid"), r.get("pgid")
        if not pid:
            return False
        try:
            args = Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="replace").split("\0")
        except OSError:
            return False
        if not (any(a.endswith("run_job.py") for a in args) and job["id"] in args):
            return False
        if pgid == pid:   # started by the service: it leads its own group, which holds the guard script and the model
            kill_group(pgid, None, self.grace_s)
        else:             # started by hand from a shell: the group is the shell's, do not touch it
            os.kill(pid, signal.SIGTERM)
        return True

    # ---- the worker thread
    def _loop(self):
        while not self.stopping.is_set():
            ids = self.queued_ids()
            if not ids:
                self.wake.wait(2.0)
                self.wake.clear()
                continue
            self._run(ids[0])

    def _run(self, job_id):
        j0 = self.read(job_id)
        if not j0 or j0["status"] != "queued":   # stopped on request between the choice of this job and now
            return
        jd = self.jobs_dir / job_id
        (jd / "logs").mkdir(exist_ok=True)
        try:
            with open(jd / "logs" / "job.log", "ab") as log:
                proc = subprocess.Popen([str(c) for c in self.command(job_id)], stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        except OSError as e:
            self._mark(job_id, "failed", f"the job process could not be started ({e})")
            return
        with self.lock:
            self.current = (job_id, proc)
        try:
            while proc.poll() is None and not self.stopping.is_set():
                try:
                    proc.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    pass
            if proc.poll() is None:   # the service is being stopped
                kill_group(proc.pid, proc, self.grace_s)
                j = self.read(job_id) or {}
                stage = (j.get("progress") or {}).get("label")
                kept = f"{len(j.get('designs', []))} finished design(s) are kept. " if j.get("designs") else ""
                self._mark(job_id, "interrupted", INTERRUPTED.format(where=f"running ({stage})" if stage else "running", kept=kept))
            else:
                j = self.read(job_id)
                with self.lock:
                    asked = job_id in self.stop_asked
                if asked:
                    pass   # stop_job() ended it and records the end
                elif j and j["status"] in ("queued", "running"):   # the process ended without recording an end: a crash or a kill from outside
                    self._mark(job_id, "failed", f"the job process ended without finishing (exit code {proc.returncode}); see the log of the job")
        finally:
            with self.lock:
                self.current = None
                self.stop_asked.discard(job_id)
            try:
                local_index.write_index(self.data_dir)
            except Exception as e:  # the listing is a convenience; never let it stop the queue
                print(f"could not refresh index.json: {e}", file=sys.stderr, flush=True)
