// The pages that exist only when the page is served by the local service (HttpBackend): the list of all jobs of this computer with their state, and the page of
// a job that is waiting, running, interrupted or failed. A finished job uses the results page (results.js); the same table and plots work for the jobs of this
// computer and for the demo jobs.
import { h } from "./util.js";
import { recipeCard } from "./common.js";

export const WORKING = ["queued", "running"];
const STATUS_TEXT = {
  queued: "waiting in the queue", running: "running", done: "done", failed: "stopped with an error",
  interrupted: "interrupted (the service or the computer was stopped while it ran)",
};

// "2 min 05 s" from a number of seconds
export function duration(s) {
  s = Math.max(0, Math.round(s));
  return s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")} s`;
}
// Seconds between two timestamps of the service (ISO text with the zone), so that the page never compares the service's clock with its own.
const between = (a, b) => (Date.parse(b) - Date.parse(a)) / 1000;

export function statusChip(status) { return h("span", { class: `chip chip-${status}` }, status); }

// Stage line of a working job, for example "the design model is generating the binder, seed 101 (1 of 3), 1 min 12 s in this step".
function stageLine(job, now) {
  const p = job.progress;
  if (job.status === "queued") return job.jobs_ahead ? `${job.jobs_ahead} job${job.jobs_ahead === 1 ? "" : "s"} ahead of this one` : "next in line";
  if (!p) return "starting";
  const where = p.seed != null ? `, seed ${p.seed} (${p.seed_index} of ${p.seeds_total})` : "";
  return `${p.label}${where}; ${duration(between(p.stage_started, now))} in this step`;
}

// ---------------------------------------------------------------- Jobs
export async function liveJobsPage(app) {
  const { backend } = app;
  const [{ jobs, server_time }, index] = await Promise.all([backend.jobs(), backend.index()]);
  const demo = index.jobs.filter((j) => j.source === "demo");
  const targetTitle = (id) => (index.targets.find((t) => t.id === id) || {}).title || id;
  const box = h("div");
  const root = h("div", {},
    h("h1", {}, "Jobs"),
    h("p", { class: "lead" }, `The jobs of ${app.hosted ? "this app" : "this computer"}, newest first, then the pre-computed demo jobs. A job runs when the ones before it are finished; one design at a time.`),
    box,
    h("h2", {}, "Demo jobs"),
    h("p", { class: "muted" }, "Real outputs of earlier runs (a pilot on four targets), kept to show what a result looks like."),
    h("table", { class: "designs" },
      h("thead", {}, h("tr", {}, ...["Job", "Target", "Designs", "Calls without a design"].map((t) => h("th", { scope: "col" }, t)))),
      h("tbody", {}, ...demo.map((j) => h("tr", {}, h("td", {}, h("a", { href: `#/job/${j.id}` }, j.id)), h("td", {}, targetTitle(j.target)), h("td", { class: "num" }, String(j.n_designs)), h("td", { class: "num" }, String(j.n_failed_calls)))))));

  function draw(list, now) {
    box.replaceChildren(list.length
      ? h("table", { class: "designs" },
        h("thead", {}, h("tr", {}, ...["Job", "Title", "State", "Designs", "Calls without a design"].map((t) => h("th", { scope: "col" }, t)))),
        h("tbody", {}, ...list.map((j) => h("tr", { "data-job": j.id },
          h("td", {}, h("a", { href: `#/job/${j.id}` }, j.id)), h("td", {}, j.title),
          h("td", {}, statusChip(j.status), " ", WORKING.includes(j.status) ? h("span", { class: "muted" }, stageLine(j, now)) : ""),
          h("td", { class: "num" }, String(j.n_designs)), h("td", { class: "num" }, String(j.n_failed_calls))))))
      : h("p", {}, `No job has been run on ${app.hosted ? "this app" : "this computer"} yet. `, h("a", { href: "#/new" }, "Start one"), "."));
  }
  draw(jobs, server_time);
  // While a job is waiting or running the list is read again every 4 s, until the page is left. With nothing waiting or running the page does not ask
  // the service again (an open tab would otherwise keep a sleeping hosted Space awake); a new visit or a reload reads the list once more.
  const tick = async () => {
    if (!root.isConnected) return;
    try { const r = await backend.jobs(); draw(r.jobs, r.server_time); if (r.jobs.some((j) => WORKING.includes(j.status))) setTimeout(tick, 4000); } catch (e) { setTimeout(tick, 4000); /* the next try may work; the page keeps what it shows */ }
  };
  if (jobs.some((j) => WORKING.includes(j.status))) setTimeout(tick, 4000);
  return root;
}

// ---------------------------------------------------------------- one job that is not (yet) finished
// Used for a job that is waiting or running, and for a job that stopped before it had any design. (A stopped job with designs opens the results page with this
// page's message on top: see stoppedNotice.)
export function stoppedNotice(app, job) {
  const rerun = h("button", { type: "button", onclick: async (e) => {
    e.target.disabled = true;
    try { const r = await app.backend.rerun(job.id); location.hash = `#/job/${r.id}`; } catch (err) { e.target.disabled = false; box.append(h("p", { class: "error", role: "alert" }, err.message)); }
  } }, "Run again with the same inputs");
  const box = h("div", { class: "card notice-card", role: "status" },
    h("p", {}, statusChip(job.status), " ", STATUS_TEXT[job.status] || job.status),
    ...(job.message ? [h("p", {}, job.message)] : []),
    h("p", {}, rerun, " ", h("span", { class: "muted" }, "makes a new job with the same file, residues, hotspot, length and seeds; this job stays as it is.")));
  return box;
}

export async function liveJobPage(app, job0) {
  const { backend } = app;
  let job = job0, now = job0.server_time;
  const head = h("div"), logBox = h("pre", { class: "log", "aria-label": "log of the job" }), card = h("div");
  const logDetails = h("details", { class: "card" }, h("summary", {}, "Log of the job (the last lines)"), logBox);
  const root = h("div", { class: "job-page" },
    h("p", { class: "crumbs" }, h("a", { href: "#/jobs" }, "Jobs"), " › ", job.id),
    h("h1", {}, job.title),
    head, card, logDetails);
  let received = performance.now(); // the time in a stage is the service's own difference of two timestamps, plus the seconds since the page last heard from it

  function draw() {
    const secondsSince = (performance.now() - received) / 1000;
    const shownNow = new Date(Date.parse(now) + secondsSince * 1000).toISOString();
    if (WORKING.includes(job.status)) {
      head.replaceChildren(h("div", { class: "card", role: "status" },
        h("p", {}, statusChip(job.status), " ", h("strong", {}, STATUS_TEXT[job.status])),
        h("p", {}, stageLine(job, shownNow)),
        h("p", { class: "muted" }, `Designs finished so far: ${job.designs.length}${job.failed_calls.length ? `, calls without a design: ${job.failed_calls.length}` : ""} (of ${job.inputs.seeds.length} calls). `
          + "They appear on this page when the whole job is done."),
        h("p", { class: "muted" }, "You can leave this page; the job goes on. This page checks again every few seconds.")));
    } else {
      head.replaceChildren(stoppedNotice(app, job));
    }
    card.replaceChildren(recipeCard(job, { open: true }));
  }
  draw();

  async function refresh() {
    try {
      const j = await backend.job(job.id);
      job = j; now = j.server_time; received = performance.now();
      if (!WORKING.includes(job.status)) { stop(); window.dispatchEvent(new Event("hashchange")); return; } // show the job as it is now: the results page, or the message of a stopped job
      draw();
      if (logDetails.open) logBox.textContent = await backend.jobLog(job.id, 60);
    } catch (e) { /* keep the last state; the next try may work */ }
  }
  let timer = null, tick = null;
  const stop = () => { clearInterval(timer); clearInterval(tick); };
  if (WORKING.includes(job.status)) { // a stopped job does not change, so nothing is polled for it
    timer = setInterval(() => { if (!root.isConnected) stop(); else refresh(); }, 3000);
    tick = setInterval(() => { if (root.isConnected && WORKING.includes(job.status)) draw(); }, 1000);
  }
  logDetails.addEventListener("toggle", async () => { if (logDetails.open) { try { logBox.textContent = await backend.jobLog(job.id, 60); } catch (e) { logBox.textContent = e.message; } } });
  return root;
}
