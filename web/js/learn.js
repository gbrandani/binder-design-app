// Learn (how the method works and how the model was trained) and Tutorial (one worked example, step by step): each is ONE page with all its parts
// and a contents list at the side (operator, 2026-12-10 for Learn, 2026-12-11 for the Tutorial). Two separate pages.
// The texts are chapter files built by server/tools/build_pages.py into web/learn/learn.json and web/tutorial/tutorial.json (format: web/learn/README.md).
// A link #/learn/<id> or #/tutorial/<id> opens the page at the element with that id: a chapter or step (its id), a section of it (<id>--<heading>) or, in Learn, a metric (metric-<id> or the bare metric id).
import { h } from "./util.js";
import { renderMarkdown, slug } from "./markdown.js";
import { metricLabel, SOURCE_NAME } from "./common.js";

const refItem = (r) => h("li", {}, r.url ? h("a", { href: r.url, target: "_blank", rel: "noopener" }, `${r.id}: ${r.label}`) : `${r.id}: ${r.label}`);

const DOCS = {
  learn: { title: "Learn", other: "tutorial", otherTitle: "Tutorial", linkLead: "Used in the Tutorial: ", unit: "chapter",
    lead: "How the method works and how the model was trained, in the order in which the ideas build on one another. The list on the left jumps to a chapter or a section; to find a word, use the search of your browser (Ctrl+F), because everything is on this one page. The Tutorial applies the same ideas to one example." },
  tutorial: { title: "Tutorial", other: "learn", otherTitle: "Learn", linkLead: "The model's side of this step, on the Learn page: ", unit: "step",
    lead: "One worked example from the first choice to the last number: a binder designed for PD-L1. Each step says what you do in the app and what to look at. The list on the left jumps to a step or a section; to find a word, use the search of your browser (Ctrl+F). The reasons behind the choices are in the chapters of the Learn page that each step points to." },
};

async function load(app, section) { return (await app.backend.pages(section))[section === "learn" ? "chapters" : "steps"]; }

// the title of a chapter or step named in a [[learn:id]] or [[tutorial:id]] link
const titleLookup = (lists) => (i) => { const m = i.match(/^(learn|tutorial):(.+)$/); return m ? ((lists[m[1]] || []).find((x) => x.id === m[2]) || {}).title : null; };

// The metrics: what the page showed before the chapters existed, unchanged except that the headings are one level lower (chapter "metrics" of Learn).
// Returns the sections (for the contents list) and the elements.
function metricsContent(app) {
  const { dict, index } = app;
  const item = (m) => h("article", { class: "card metric", id: `metric-${m.id}` },
    h("h4", {}, metricLabel(m)),
    h("p", { class: "muted" }, `from ${SOURCE_NAME[m.source]}${m.range ? `; ${m.range[1] == null ? `values from ${m.range[0]}, no upper limit` : `range ${m.range[0]} to ${m.range[1]}`}` : ""}`),
    h("p", {}, h("strong", {}, "Says: "), m.says),
    ...(m.does_not_say ? [h("p", {}, h("strong", {}, "Does not say: "), m.does_not_say)] : []),
    ...(m.limits ? [h("p", {}, h("strong", {}, "Known limits: "), m.limits)] : []));
  const isApp = app.backend.live;
  const sections = [["how-to-read-the-numbers", "How to read the numbers"], [isApp ? "what-this-app-is-and-is-not" : "what-this-demo-is-and-is-not", isApp ? "What this app is, and is not" : "What this demo is, and is not"], ["the-metrics", "The metrics"]];
  const head = (k) => h("h3", { id: `metrics--${sections[k][0]}` }, sections[k][1]);
  const node = h("div", {},
    head(0),
    h("ul", {},
      h("li", {}, "Every value is a measurement or the output of a predictor. The app does not call a design good or bad, does not rank designs and does not remove any."),
      h("li", {}, "No threshold is given. Each metric has ways of misleading, listed below; look at several together."),
      h("li", {}, "Predictions are not experiments. The ESMFold2-Fast numbers were compared with laboratory results for 3,611 mini-binders designed and tested by other groups (386 bound, 3,225 did not). Within an experiment the binders usually have the better median (mean interface PAE: 12 of 13 experiments), but the ranges overlap widely, and these designs came from other design methods, not from RFD4-Proteina. The comparison is not shown on this page yet."),
      h("li", {}, `The validator, ESMFold2-Fast, receives the sequences of the target and of the binder as one complex and predicts its structure and its own error estimates; it is not given the designed structure (no template, no alignments). Details: ${index.validator.name}, model ${index.validator.model}.`)),
    head(1),
    ...(isApp
      ? [h("ul", {},
          h("li", {}, `Real: the designs of the jobs you run come from the design model (RFD4-Proteina) running on ${app.hosted ? "the server of this app" : "this computer"}, and their predictions and numbers from ESMFold2-Fast through the Biohub API. The examples are real outputs of earlier runs on four targets (28 designs).`),
          h("li", {}, "Not real: the target descriptions of the four examples are drafts."),
          h("li", {}, "Not in this app yet: reference values for experimentally tested binders, a second validator (AlphaFold2 is kept as a backup and is not run), the assistant, limits on the size of a job, a button to stop a running job."))]
      : [h("ul", {},
          h("li", {}, "Real: the designs, the predictions and every number come from earlier runs on four targets (28 designs). The page code reads them from files."),
          h("li", {}, "Not real: the New job page does not compute anything; the target descriptions are drafts."),
          h("li", {}, "Not in the demo: uploading your own target, a queue, the assistant, reference values for experimentally tested binders, the second validator (AlphaFold2) kept as a backup."))]),
    head(2),
    h("div", { class: "cards" }, ...dict.list.map(item)));
  return { sections: sections.map(([id, title]) => ({ id: `metrics--${id}`, title })), node };
}

// ---------------------------------------------------------------- Learn and Tutorial: every part on one page, the contents at the side
function sectionsOf(body, chapterId) {
  const out = [];
  const seen = new Set();
  for (const block of body.trim().split(/\n{2,}/)) {
    const m = block.split("\n").length === 1 && block.match(/^## (.+)$/);
    if (!m) continue;
    let id = `${chapterId}--${slug(m[1])}`, k = 2;
    while (seen.has(id)) id = `${chapterId}--${slug(m[1])}-${k++}`;
    seen.add(id);
    out.push({ id, title: m[1].replace(/[*`]/g, "") });
  }
  return out;
}

// Move the page to the element a link points to (a chapter or step, a section, a metric); with nothing named, to the top.
export function scrollDoc(id) {
  const el = id ? document.getElementById(id) || document.getElementById(`metric-${id}`) : null;
  if (el) el.scrollIntoView(); else window.scrollTo(0, 0);
}

async function documentPage(app, section) {
  const D = DOCS[section];
  const [chapters, steps] = await Promise.all([load(app, "learn"), load(app, "tutorial")]);
  const items = section === "learn" ? chapters : steps;
  const others = section === "learn" ? steps : chapters;
  const title = titleLookup({ learn: chapters, tutorial: steps });
  const otherTitle = (x) => (others.find((o) => o.id === x) || {}).title || x;
  const entries = items.map((c) => {
    if (c.builtin === "metrics") { const m = metricsContent(app); return { c, sections: m.sections, node: m.node }; }
    return { c, sections: c.body ? sectionsOf(c.body, c.id) : [], node: c.body ? h("div", {}, ...renderMarkdown(c.body, title, { shift: 1, idPrefix: `${c.id}--` })) : null };
  });
  const toc = h("nav", { class: "doc-toc", "aria-label": `Contents of the ${D.title} page` },
    h("p", { class: "doc-toc-title" }, "Contents"),
    h("ol", {}, ...entries.map(({ c, sections }) => h("li", {},
      h("a", { href: `#/${section}/${c.id}`, "data-target": c.id }, c.title),
      ...(sections.length ? [h("ol", {}, ...sections.map((x) => h("li", {}, h("a", { href: `#/${section}/${x.id}`, "data-target": x.id }, x.title))))] : [])))));
  const body = entries.map(({ c, node }, k) => h("article", { class: "doc-chapter", id: c.id },
    h("h2", {}, `${k + 1}. ${c.title}`),
    ...(c.status === "outline" ? [h("p", { class: "card" }, c.summary, ` This ${D.unit} is announced but not written yet.`)] : []),
    ...(node ? [h("div", { class: "course-body" }, node)] : []),
    ...(c.links.length ? [h("p", { class: "muted" }, D.linkLead, ...c.links.flatMap((l, i) => [...(i ? [", "] : []), h("a", { href: `#/${D.other}/${l}` }, otherTitle(l))]))] : []),
    ...(c.refs.length ? [h("h3", { id: `${c.id}--sources` }, "Sources"), h("ul", { class: "help-refs" }, ...c.refs.map(refItem))] : [])));
  const page = h("div", { class: "doc-page", "data-section": section },
    toc,
    h("div", { class: "doc-main" },
      h("h1", {}, D.title),
      h("p", { class: "lead" }, D.lead),
      h("p", {}, h("a", { href: `#/${D.other}` }, `Go to the ${D.otherTitle} page`)),
      ...body));
  // the entry of the contents list that matches what is on the screen
  page.addEventListener("mounted", () => {
    const links = new Map([...toc.querySelectorAll("a")].map((a) => [a.dataset.target, a]));
    const marks = [...page.querySelectorAll(".doc-chapter, .doc-chapter h3[id]")].filter((e) => links.has(e.id));
    const current = () => {
      if (!page.isConnected) { window.removeEventListener("scroll", current); return; } // the page was replaced by another one
      let on = null;
      for (const e of marks) if (e.getBoundingClientRect().top <= 90) on = e.id;
      for (const [k, a] of links) { a.classList.toggle("on", k === on); if (k === on) a.setAttribute("aria-current", "location"); else a.removeAttribute("aria-current"); }
    };
    window.addEventListener("scroll", current, { passive: true });
    current();
  });
  return page;
}

export const learnPage = (app) => documentPage(app, "learn");
export const tutorialPage = (app) => documentPage(app, "tutorial");
