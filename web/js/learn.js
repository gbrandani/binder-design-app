// Learn (how the method works and how the model was trained): ONE page with all chapters and a contents list at the side (operator, 2026-12-10).
// Tutorial (one worked example, step by step): one page per step. Two separate pages (operator, 2026-12-10).
// The texts are chapter files built by server/tools/build_pages.py into web/learn/learn.json and web/tutorial/tutorial.json (format: web/learn/README.md).
// A link #/learn/<id> opens the Learn page at the element with that id: a chapter (its id), a section of a chapter (<chapter>--<heading>) or a metric (metric-<id> or the bare metric id).
import { h } from "./util.js";
import { renderMarkdown, slug } from "./markdown.js";
import { metricLabel, SOURCE_NAME } from "./common.js";

const refItem = (r) => h("li", {}, r.url ? h("a", { href: r.url, target: "_blank", rel: "noopener" }, `${r.id}: ${r.label}`) : `${r.id}: ${r.label}`);

const SECTIONS = {
  tutorial: { title: "Tutorial", other: "learn", otherTitle: "Learn", unit: "Step", otherUnit: "chapter",
    lead: "One worked example from the first choice to the last number: a binder designed for PD-L1. Each step says what you do in the app and what to look at. The reasons behind the choices are in the chapters of the Learn page that each step points to." },
};

async function load(app, section) { return (await app.backend.pages(section))[section === "learn" ? "chapters" : "steps"]; }

function listPage(section, items, other) {
  const S = SECTIONS[section];
  const otherTitle = (id) => (other.find((x) => x.id === id) || {}).title || id;
  return h("div", { class: "course" },
    h("h1", {}, S.title),
    h("p", { class: "lead" }, S.lead),
    h("p", {}, h("a", { href: `#/${S.other}` }, `Go to the ${S.otherTitle} page`)),
    h("ol", { class: "course-list" }, ...items.map((c) => h("li", { class: "card" },
      h("h2", {}, c.status === "outline" ? c.title : h("a", { href: `#/${section}/${c.id}` }, c.title)),
      h("p", {}, c.summary),
      ...(c.links.length ? [h("p", { class: "muted" }, "Explained in ", ...c.links.flatMap((l, k) => [...(k ? [", "] : []), h("a", { href: `#/${S.other}/${l}` }, otherTitle(l))]))] : [])))));
}

// the title of a chapter or step named in a [[learn:id]] or [[tutorial:id]] link
const titleLookup = (lists) => (i) => { const m = i.match(/^(learn|tutorial):(.+)$/); return m ? ((lists[m[1]] || []).find((x) => x.id === m[2]) || {}).title : null; };

function tutorialStepPage(items, learn, id) {
  const S = SECTIONS.tutorial;
  const k = items.findIndex((c) => c.id === id);
  const c = items[k];
  const otherTitle = (x) => (learn.find((o) => o.id === x) || {}).title || x;
  const nav = (x, label) => x ? h("a", { class: "button", href: `#/tutorial/${x.id}` }, `${label}: ${x.title}`) : null;
  return h("div", { class: "course-item" },
    h("p", {}, h("a", { href: "#/tutorial" }, `← ${S.title}`)),
    h("h1", {}, c.title),
    h("p", { class: "muted" }, `${S.unit} ${k + 1} of ${items.length}`),
    ...(c.status === "outline" ? [h("p", { class: "card" }, c.summary, " This step is announced but not written yet.")] : []),
    ...(c.body ? [h("div", { class: "card course-body" }, ...renderMarkdown(c.body, titleLookup({ learn, tutorial: items })))] : []),
    ...(c.links.length ? [h("p", {}, "The model's side of this step, on the Learn page: ", ...c.links.flatMap((l, i) => [...(i ? [", "] : []), h("a", { href: `#/learn/${l}` }, otherTitle(l))]))] : []),
    ...(c.refs.length ? [h("h2", {}, "Sources"), h("ul", { class: "help-refs" }, ...c.refs.map(refItem))] : []),
    h("p", { class: "course-nav" }, nav(items[k - 1], "Previous"), " ", nav(items[k + 1], "Next")));
}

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
          h("li", {}, "Real: the designs of the jobs you run come from the design model (RFD4-Proteina) running on this computer, and their predictions and numbers from ESMFold2-Fast through the Biohub API. The examples are real outputs of earlier runs on four targets (28 designs)."),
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

// ---------------------------------------------------------------- the Learn page: every chapter on one page, the contents at the side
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

// Move the page to the element a link points to (a chapter, a section, a metric); with nothing named, to the top.
export function scrollLearn(id) {
  const el = id ? document.getElementById(id) || document.getElementById(`metric-${id}`) : null;
  if (el) el.scrollIntoView(); else window.scrollTo(0, 0);
}

export async function learnPage(app, id) {
  const [chapters, steps] = await Promise.all([load(app, "learn"), load(app, "tutorial")]);
  const title = titleLookup({ learn: chapters, tutorial: steps });
  const stepTitle = (x) => (steps.find((o) => o.id === x) || {}).title || x;
  const entries = chapters.map((c) => {
    if (c.builtin === "metrics") { const m = metricsContent(app); return { c, sections: m.sections, node: m.node }; }
    return { c, sections: c.body ? sectionsOf(c.body, c.id) : [], node: c.body ? h("div", {}, ...renderMarkdown(c.body, title, { shift: 1, idPrefix: `${c.id}--` })) : null };
  });
  const toc = h("nav", { class: "learn-toc", "aria-label": "Contents of the Learn page" },
    h("p", { class: "learn-toc-title" }, "Contents"),
    h("ol", {}, ...entries.map(({ c, sections }) => h("li", {},
      h("a", { href: `#/learn/${c.id}`, "data-target": c.id }, c.title),
      ...(sections.length ? [h("ol", {}, ...sections.map((x) => h("li", {}, h("a", { href: `#/learn/${x.id}`, "data-target": x.id }, x.title))))] : [])))));
  const body = entries.map(({ c, node }, k) => h("article", { class: "learn-chapter", id: c.id },
    h("h2", {}, `${k + 1}. ${c.title}`),
    ...(c.status === "outline" ? [h("p", { class: "card" }, c.summary, " This chapter is announced but not written yet.")] : []),
    ...(node ? [h("div", { class: "course-body" }, node)] : []),
    ...(c.links.length ? [h("p", { class: "muted" }, "Used in the Tutorial: ", ...c.links.flatMap((l, i) => [...(i ? [", "] : []), h("a", { href: `#/tutorial/${l}` }, stepTitle(l))]))] : []),
    ...(c.refs.length ? [h("h3", { id: `${c.id}--sources` }, "Sources"), h("ul", { class: "help-refs" }, ...c.refs.map(refItem))] : [])));
  const page = h("div", { class: "learn-page" },
    toc,
    h("div", { class: "learn-main" },
      h("h1", {}, "Learn"),
      h("p", { class: "lead" }, "How the method works and how the model was trained, in the order in which the ideas build on one another. The list on the left jumps to a chapter or a section; to find a word, use the search of your browser (Ctrl+F), because everything is on this one page. The Tutorial applies the same ideas to one example."),
      h("p", {}, h("a", { href: "#/tutorial" }, "Go to the Tutorial")),
      ...body));
  // the entry of the contents list that matches what is on the screen
  page.addEventListener("mounted", () => {
    const links = new Map([...toc.querySelectorAll("a")].map((a) => [a.dataset.target, a]));
    const marks = [...page.querySelectorAll(".learn-chapter, .learn-chapter h3[id]")].filter((e) => links.has(e.id));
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

export async function tutorialPage(app, id) {
  const [chapters, steps] = await Promise.all([load(app, "learn"), load(app, "tutorial")]);
  if (!id) return listPage("tutorial", steps, chapters);
  if (!steps.some((s) => s.id === id)) return h("div", {}, h("h1", {}, "Step not found"), h("p", {}, "There is no step ", h("code", {}, id), ". ", h("a", { href: "#/tutorial" }, "Back to the Tutorial")));
  return tutorialStepPage(steps, chapters, id);
}
