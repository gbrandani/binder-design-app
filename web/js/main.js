// Router and start-up. Routes (hash): #/new (the first page), #/jobs, #/job/<id>, #/job/<id>/<design>, #/learn[/<chapter, section or metric>], #/tutorial[/<step, section>], #/examples, #/help[/<note>][?q=<question>]. The old #/targets is the Examples page.
import { h } from "./util.js";
import { makeBackend } from "./backend.js";
import { hideTip } from "./plots.js";
import { examplesPage, jobsPage, newJobPage } from "./pages.js";
import { liveJobsPage } from "./live.js";
import { liveNewJobPage } from "./newjob.js";
import { learnPage, tutorialPage, scrollDoc } from "./learn.js";
import { jobPage, designPage } from "./results.js";
import { helpPage } from "./help.js";
import { releaseDetachedViewers } from "./viewer.js";
import { renderAccount, signInCard } from "./account.js";

const NAV = [["new", "New job"], ["jobs", "Jobs"], ["learn", "Learn"], ["tutorial", "Tutorial"], ["examples", "Examples"], ["help", "Help"]];
let shown = ""; // the first part of the address of the page on the screen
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
  const top = parts[0] === "targets" ? "examples" : parts[0] || "new";
  // inside the Learn page or the Tutorial page a link only moves to another place on the same page
  if ((top === "learn" || top === "tutorial") && shown === top && main.querySelector(`.doc-page[data-section="${top}"]`)) { scrollDoc(parts[1]); return; }
  for (const a of document.querySelectorAll("nav a")) {
    const on = a.dataset.route === (top === "job" ? "jobs" : top);
    a.classList.toggle("on", on);
    if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
  main.replaceChildren(h("p", { class: "muted", role: "status" }, "Loading…"));
  try {
    let page;
    const closed = app.me.sign_in_required && !app.me.signed_in; // the sign-in is on and nobody is signed in: the pages that need the service say so
    if (top === "examples") page = await examplesPage(app);
    else if (top === "new" && closed) page = h("div", {}, h("h1", {}, "New job"), signInCard(app, "Starting a job needs a sign-in."));
    else if (top === "jobs" && closed) page = h("div", {}, h("h1", {}, "Jobs"), signInCard(app, "The jobs of this app are shown to people who are signed in."), await jobsPage(app));
    else if (top === "new") page = await (app.backend.live ? liveNewJobPage(app, query) : newJobPage(app, query));
    else if (top === "jobs") page = await (app.backend.live ? liveJobsPage(app) : jobsPage(app));
    else if (top === "job" && parts[1] && parts[2]) page = await designPage(app, parts[1], parts[2]);
    else if (top === "job" && parts[1]) page = await jobPage(app, parts[1]);
    else if (top === "tutorial") page = await tutorialPage(app);
    else if (top === "learn") page = await learnPage(app);
    else if (top === "help") page = await helpPage(app, parts[1], query);
    else page = h("div", {}, h("h1", {}, "Page not found"), h("p", {}, h("a", { href: "#/new" }, "Go to New job")));
    if (my !== token) return;
    main.replaceChildren(page);
    releaseDetachedViewers(); // the viewer of the page that was just replaced
    document.title = (page.querySelector("h1") ? page.querySelector("h1").textContent + " · " : "") + (app.backend.live ? "Binder design" : "Binder design (demo)");
    page.dispatchEvent(new Event("mounted"));
    shown = top;
    if (top === "learn" || top === "tutorial") scrollDoc(parts[1]); else window.scrollTo(0, 0);
  } catch (e) {
    if (my !== token) return;
    console.error(e);
    main.replaceChildren(h("div", { class: "card error", role: "alert" }, h("h1", {}, "Something went wrong"), h("p", {}, e.message), h("p", {}, h("a", { href: "#/new" }, "Back to New job"))));
  }
}

async function start() {
  try {
    const { backend } = await makeBackend("config.json");
    const me = await backend.me();
    backend.localData = !me.sign_in_required || me.signed_in; // the jobs of this app are read only by a person who may
    const [index, dictionary, reference] = await Promise.all([backend.index(), backend.dictionary(), backend.reference()]);
    app = { backend, index, reference, me, hosted: !!backend.hosted, dict: { list: dictionary.metrics, byId: new Map(dictionary.metrics.map((m) => [m.id, m])) } };
    document.getElementById("banner").textContent = index.banner;
    if (backend.live) {
      document.title = "Binder design";
      document.getElementById("foot").replaceChildren(app.hosted
        ? "This page talks to the server of this app, a Hugging Face Space. A structure file you upload is sent to that server and kept on its disk until the Space restarts; the sequences of the target and of each binder are sent to the Biohub API for the check ("
        : "This page talks to the service on this computer. A structure file you upload stays on this computer; the sequences of the target and of each binder are sent to the Biohub API for the check (",
        h("a", { href: "#/help/data-sent" }, "what is sent"), "). 3D view: 3Dmol.js (BSD-3-Clause).");
    }
    document.getElementById("nav").replaceChildren(...NAV.map(([r, t]) => h("a", { href: `#/${r}`, "data-route": r }, t)));
    renderAccount(app, document.getElementById("account"));
    window.addEventListener("hashchange", route);
    await route();
  } catch (e) {
    console.error(e);
    document.getElementById("app").replaceChildren(h("div", { class: "card error", role: "alert" }, h("h1", {}, "The page could not start"), h("p", {}, e.message),
      // an error of the kind "x is not a function" right after an update usually means that the browser still holds an older copy of one of the page files
      h("p", {}, e instanceof TypeError ? h("strong", {}, "Most likely your browser still holds an older copy of a page file. ") : "If the app was just updated, your browser may still hold an older copy of a page file. ",
        "Press ", h("kbd", {}, "Ctrl+Shift+R"), " (", h("kbd", {}, "Cmd+Shift+R"), " on a Mac) once to load all files again."),
      h("p", {}, "Otherwise the page may not be served from the repository folder. Stop the web server, start it again in the folder that contains ", h("code", {}, "web/"), " and ", h("code", {}, "data/"), " (", h("code", {}, "python3 -m http.server 8000"), "), and open ", h("code", {}, "http://localhost:8000/web/index.html"), ".")));
  }
}
start();
