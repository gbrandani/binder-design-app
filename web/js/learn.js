// Learn (how the method works and how it was trained) and Tutorial (one worked example, step by step). Two separate pages (operator, 2026-12-10).
// The texts are chapter files built by server/tools/build_pages.py into web/learn/learn.json and web/tutorial/tutorial.json (format: web/learn/README.md).
import { h } from "./util.js";
import { renderMarkdown } from "./markdown.js";
import { metricLabel, SOURCE_NAME } from "./common.js";

const STATUS = { outline: "not written yet", draft: "draft, not yet reviewed", reviewed: "reviewed" };
const refItem = (r) => h("li", {}, r.url ? h("a", { href: r.url, target: "_blank", rel: "noopener" }, `${r.id}: ${r.label}`) : `${r.id}: ${r.label}`);
const badge = (status) => h("span", { class: `badge ${status}` }, STATUS[status]);

const SECTIONS = {
  learn: { title: "Learn", other: "tutorial", otherTitle: "Tutorial", unit: "Chapter", otherUnit: "step",
    lead: "How the method works and how the model was trained. Each chapter explains the model's side of one step of the Tutorial: what the model learned that makes the choice you make in the app possible. The chapters are written one at a time and each is reviewed before it is marked as reviewed." },
  tutorial: { title: "Tutorial", other: "learn", otherTitle: "Learn", unit: "Step", otherUnit: "chapter",
    lead: "One worked example from the first choice to the last number: a binder designed for PD-L1. Each step says what you do in the app and what to look at. The reasons behind the choices are in the Learn chapters that each step points to. The steps are written one at a time and each is reviewed before it is marked as reviewed." },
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
      h("p", { class: "muted" }, badge(c.status), ...(c.links.length ? [` · ${S.other === "learn" ? "explained in" : "explains"} `, ...c.links.flatMap((l, k) => [...(k ? [", "] : []), h("a", { href: `#/${S.other}/${l}` }, otherTitle(l))])] : []))))));
}

function itemPage(section, items, other, id, extra) {
  const S = SECTIONS[section];
  const k = items.findIndex((c) => c.id === id);
  const c = items[k];
  const otherTitle = (x) => (other.find((o) => o.id === x) || {}).title || x;
  const titleOf = (i) => { const m = i.match(/^(learn|tutorial):(.+)$/); const list = m ? (m[1] === section ? items : other) : []; return m ? (list.find((x) => x.id === m[2]) || {}).title : null; };
  const nav = (x, label) => x ? h("a", { class: "button", href: `#/${section}/${x.id}` }, `${label}: ${x.title}`) : null;
  return h("div", { class: "course-item" },
    h("p", {}, h("a", { href: `#/${section}` }, `← ${S.title}`)),
    h("h1", {}, c.title),
    h("p", { class: "muted" }, `${S.unit} ${k + 1} of ${items.length} · `, badge(c.status)),
    ...(c.status === "outline" ? [h("p", { class: "card" }, c.summary, " This ", S.unit.toLowerCase(), " is announced but not written yet.")] : []),
    ...(c.body ? [h("div", { class: "card course-body" }, ...renderMarkdown(c.body, titleOf))] : []),
    ...(extra ? [extra] : []),
    ...(c.links.length ? [h("p", {}, S.other === "learn" ? "The model's side of this step: " : "Used in the Tutorial: ", ...c.links.flatMap((l, i) => [...(i ? [", "] : []), h("a", { href: `#/${S.other}/${l}` }, otherTitle(l))]))] : []),
    ...(c.refs.length ? [h("h2", {}, "Sources"), h("ul", { class: "help-refs" }, ...c.refs.map(refItem))] : []),
    h("p", { class: "course-nav" }, nav(items[k - 1], "Previous"), " ", nav(items[k + 1], "Next")));
}

// The metrics: what the page showed before the chapters existed, unchanged (chapter "metrics" of Learn).
function metricsContent(app) {
  const { dict, index } = app;
  const item = (m) => h("article", { class: "card metric", id: `metric-${m.id}` },
    h("h3", {}, metricLabel(m)),
    h("p", { class: "muted" }, `from ${SOURCE_NAME[m.source]}${m.range ? `; ${m.range[1] == null ? `values from ${m.range[0]}, no upper limit` : `range ${m.range[0]} to ${m.range[1]}`}` : ""}`),
    h("p", {}, h("strong", {}, "Says: "), m.says),
    ...(m.does_not_say ? [h("p", {}, h("strong", {}, "Does not say: "), m.does_not_say)] : []),
    ...(m.limits ? [h("p", {}, h("strong", {}, "Known limits: "), m.limits)] : []));
  return h("div", {},
    h("h2", {}, "How to read the numbers"),
    h("ul", {},
      h("li", {}, "Every value is a measurement or the output of a predictor. The app does not call a design good or bad, does not rank designs and does not remove any."),
      h("li", {}, "No threshold is given. Each metric has ways of misleading, listed below; look at several together."),
      h("li", {}, "Predictions are not experiments. None of the metrics shown here has been checked against laboratory results by the people who built this page."),
      h("li", {}, `The validator, ESMFold2-Fast, receives the sequences of the target and of the binder as one complex and predicts its structure and its own error estimates; it is not given the designed structure (no template, no alignments). Details: ${index.validator.name}, model ${index.validator.model}.`)),
    ...(app.backend.live
      ? [h("h2", {}, "What this app is, and is not"),
        h("ul", {},
          h("li", {}, "Real: the designs of the jobs you run come from the design model (RFD4-Proteina) running on this computer, and their predictions and numbers from ESMFold2-Fast through the Biohub API. The demo jobs are real outputs of earlier runs on four targets (28 designs)."),
          h("li", {}, "Not real: the target descriptions of the four demo targets are drafts."),
          h("li", {}, "Not in this app yet: reference values for experimentally tested binders, a second validator (AlphaFold2 is kept as a backup and is not run), the assistant, limits on the size of a job, a button to stop a running job."))]
      : [h("h2", {}, "What this demo is, and is not"),
        h("ul", {},
          h("li", {}, "Real: the designs, the predictions and every number come from earlier runs on four targets (28 designs). The page code reads them from files."),
          h("li", {}, "Not real: the New job page does not compute anything; the target descriptions are drafts."),
          h("li", {}, "Not in the demo: uploading your own target, a queue, the assistant, reference values for experimentally tested binders, the second validator (AlphaFold2) kept as a backup."))]),
    h("h2", {}, "The metrics"),
    h("div", { class: "cards" }, ...dict.list.map(item)));
}

export async function learnPage(app, id) {
  const [chapters, steps] = await Promise.all([load(app, "learn"), load(app, "tutorial")]);
  if (!id) return listPage("learn", chapters, steps);
  // an old link #/learn/<metric id> (from the help notes) opens the metrics chapter at that metric
  const chapterId = chapters.some((c) => c.id === id) ? id : app.dict.byId.has(id) ? "metrics" : null;
  if (!chapterId) return h("div", {}, h("h1", {}, "Chapter not found"), h("p", {}, "There is no chapter ", h("code", {}, id), ". ", h("a", { href: "#/learn" }, "Back to Learn")));
  const c = chapters.find((x) => x.id === chapterId);
  return itemPage("learn", chapters, steps, chapterId, c.builtin === "metrics" ? metricsContent(app) : null);
}

export async function tutorialPage(app, id) {
  const [chapters, steps] = await Promise.all([load(app, "learn"), load(app, "tutorial")]);
  if (!id) return listPage("tutorial", steps, chapters);
  if (!steps.some((s) => s.id === id)) return h("div", {}, h("h1", {}, "Step not found"), h("p", {}, "There is no step ", h("code", {}, id), ". ", h("a", { href: "#/tutorial" }, "Back to the Tutorial")));
  return itemPage("tutorial", steps, chapters, id, null);
}
