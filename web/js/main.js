// Router and start-up. Routes (hash): #/targets, #/new, #/jobs, #/job/<id>, #/job/<id>/<design>, #/tutorial[/<step>], #/learn[/<chapter or metric>], #/help[/<note>][?q=<question>]
import { h } from "./util.js";
import { makeBackend } from "./backend.js";
import { hideTip } from "./plots.js";
import { targetsPage, jobsPage, newJobPage } from "./pages.js";
import { liveJobsPage } from "./live.js";
import { liveNewJobPage } from "./newjob.js";
import { learnPage, tutorialPage } from "./learn.js";
import { jobPage, designPage } from "./results.js";
import { helpPage } from "./help.js";
import { releaseDetachedViewers } from "./viewer.js";

const NAV = [["targets", "Targets"], ["new", "New job"], ["jobs", "Jobs"], ["tutorial", "Tutorial"], ["learn", "Learn"], ["help", "Help"]];
let app = null, token = 0;

function parseHash() {
  const raw = location.hash.replace(/^#\/?/, "");
  const [path, qs] = raw.split("?");
  const parts = path.split("/").filter(Boolean).map(decodeURIComponent);
  return { parts, query: new URLSearchParams(qs || "") };
}

async function route() {
  const my = ++token;
  const { parts, query } = parseHash();
  const main = document.getElementById("app");
  hideTip();
  const top = parts[0] || "targets";
  for (const a of document.querySelectorAll("nav a")) {
    const on = a.dataset.route === (top === "job" ? "jobs" : top);
    a.classList.toggle("on", on);
    if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
  main.replaceChildren(h("p", { class: "muted", role: "status" }, "Loading…"));
  try {
    let page;
    if (top === "targets") page = await targetsPage(app);
    else if (top === "new") page = await (app.backend.live ? liveNewJobPage(app, query) : newJobPage(app, query));
    else if (top === "jobs") page = await (app.backend.live ? liveJobsPage(app) : jobsPage(app));
    else if (top === "job" && parts[1] && parts[2]) page = await designPage(app, parts[1], parts[2]);
    else if (top === "job" && parts[1]) page = await jobPage(app, parts[1]);
    else if (top === "tutorial") page = await tutorialPage(app, parts[1]);
    else if (top === "learn") page = await learnPage(app, parts[1]);
    else if (top === "help") page = await helpPage(app, parts[1], query);
    else page = h("div", {}, h("h1", {}, "Page not found"), h("p", {}, h("a", { href: "#/targets" }, "Go to the targets")));
    if (my !== token) return;
    main.replaceChildren(page);
    releaseDetachedViewers(); // the viewer of the page that was just replaced
    document.title = (page.querySelector("h1") ? page.querySelector("h1").textContent + " · " : "") + (app.backend.live ? "Binder design" : "Binder design (demo)");
    page.dispatchEvent(new Event("mounted"));
    const metricEl = top === "learn" && parts[1] ? document.getElementById("metric-" + parts[1]) : null;
    if (metricEl) metricEl.scrollIntoView(); else window.scrollTo(0, 0);
  } catch (e) {
    if (my !== token) return;
    console.error(e);
    main.replaceChildren(h("div", { class: "card error", role: "alert" }, h("h1", {}, "Something went wrong"), h("p", {}, e.message), h("p", {}, h("a", { href: "#/targets" }, "Back to the targets"))));
  }
}

async function start() {
  try {
    const { backend } = await makeBackend("config.json");
    const [index, dictionary] = await Promise.all([backend.index(), backend.dictionary()]);
    app = { backend, index, dict: { list: dictionary.metrics, byId: new Map(dictionary.metrics.map((m) => [m.id, m])) } };
    document.getElementById("banner").textContent = index.banner;
    if (backend.live) {
      document.title = "Binder design";
      document.getElementById("foot").replaceChildren("This page talks to the service on this computer. A structure file you upload stays on this computer; the sequences of the target and of each binder are sent to the Biohub API for the check (", h("a", { href: "#/help/data-sent" }, "what is sent"), "). 3D view: 3Dmol.js (BSD-3-Clause).");
    }
    document.getElementById("nav").replaceChildren(...NAV.map(([r, t]) => h("a", { href: `#/${r}`, "data-route": r }, t)));
    window.addEventListener("hashchange", route);
    await route();
  } catch (e) {
    console.error(e);
    document.getElementById("app").replaceChildren(h("div", { class: "card error", role: "alert" }, h("h1", {}, "The page could not start"), h("p", {}, e.message),
      h("p", {}, "Most likely the page is not served from the repository folder. Stop the web server, start it again in the folder that contains ", h("code", {}, "web/"), " and ", h("code", {}, "data/"), " (", h("code", {}, "python3 -m http.server 8000"), "), and open ", h("code", {}, "http://localhost:8000/web/index.html"), ".")));
  }
}
start();
