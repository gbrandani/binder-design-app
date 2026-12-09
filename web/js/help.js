// Help: question-sized notes and a search box that finds them by the words of a question (see search.js for how).
import { h } from "./util.js";
import { buildIndex, search, WEIGHTS } from "./search.js";
import { renderMarkdown, inline } from "./markdown.js";

const TOPIC_ORDER = ["Designing with RFD4-Proteina", "Checking designs", "Reading the numbers", "This page"];
const SHOWN = 5;
const PLACE_NAME = { question: "its question", also: "other ways of asking", keywords: "its keywords", short: "its short answer", body: "its text" };

let cache = null; // { help, index, byId }
async function load(app) {
  if (!cache) {
    const help = await app.backend.help();
    cache = { help, index: buildIndex(help.notes), byId: new Map(help.notes.map((n) => [n.id, n])) };
  }
  return cache;
}

const statusLine = (n) => n.status === "draft" ? "Draft: not yet reviewed." : "Reviewed.";

// A source is an entry of docs/references.md (R1, R2 ...); it is shown as a link to the paper or the documentation.
const refItem = (r) => h("li", {}, r.url ? h("a", { href: r.url, target: "_blank", rel: "noopener" }, `${r.id}: ${r.label}`) : `${r.id}: ${r.label}`);

export async function helpPage(app, id, query) {
  const { help, index, byId } = await load(app);
  if (id) return notePage(byId, id);

  const results = h("div", { "aria-live": "polite", class: "help-results" });
  const input = h("input", { type: "search", id: "help-q", class: "help-q", autocomplete: "off", placeholder: "for example: how long will the binder be?" });
  const run = () => {
    const q = input.value.trim();
    if (!q) { results.replaceChildren(); return; }
    const { results: found, unknown } = search(index, q);
    results.replaceChildren(
      ...(found.length
        ? [h("p", { class: "muted" }, found.length > SHOWN ? `The ${SHOWN} notes with the most points are shown; ${found.length - SHOWN} more contain some of your words (all notes are listed below).` : `${found.length} note${found.length === 1 ? " contains" : "s contain"} words of your question.`),
          h("ol", { class: "help-list" }, ...found.slice(0, SHOWN).map((r) => {
            const n = byId.get(r.id);
            return h("li", { class: "card" },
              h("h3", {}, h("a", { href: `#/help/${encodeURIComponent(n.id)}` }, n.question)),
              h("p", {}, ...inline(n.short)),
              h("p", { class: "muted" }, `Words found: ${r.found.join(", ")}.`));
          }))]
        : [h("p", {}, "No note contains any word of your question. The full list of notes is below.")]),
      ...(unknown.length ? [h("p", { class: "muted" }, `Words of your question that no note contains: ${unknown.join(", ")}. A note is found only through words it contains.`)] : []));
  };
  input.addEventListener("input", run);
  const form = h("form", { class: "help-form", role: "search", onsubmit: (e) => { e.preventDefault(); run(); } },
    h("label", { for: "help-q" }, "Your question"), input, h("button", { type: "submit" }, "Find notes"));
  if (query && query.get("q")) { input.value = query.get("q"); run(); }

  const topics = [...new Set(help.notes.map((n) => n.topic))].sort((a, b) => (TOPIC_ORDER.indexOf(a) + 1 || 99) - (TOPIC_ORDER.indexOf(b) + 1 || 99) || (a < b ? -1 : 1));
  const drafts = help.notes.filter((n) => n.status === "draft").length;
  return h("div", {},
    h("h1", {}, "Help"),
    h("p", { class: "lead" }, "Write your question in your own words. The page lists the notes that contain the words you used. It does not understand the question and it does not write an answer: every answer is a note written beforehand."),
    form, results,
    h("details", { class: "card" },
      h("summary", {}, "How the search works, and what it cannot do"),
      h("ol", {},
        h("li", {}, "Your question and every note are cut into words. Small filler words (the, is, how ...) are dropped, and endings are cut off, so that \"designs\", \"designed\" and \"designing\" all count as \"design\"."),
        h("li", {}, `A note has five places where a word can be found, worth points: ${Object.entries(WEIGHTS).map(([p, w]) => `${PLACE_NAME[p]} (${w})`).join(", ")}.`),
        h("li", {}, "A word of your question earns the points of each place where the note has it, multiplied by how rare the word is among the notes (a word found in almost every note earns little)."),
        h("li", {}, "Notes are listed by points. Next to each note you see the words that were found.")),
      h("p", {}, h("strong", {}, "It cannot: "), "find a note through a word the note does not contain (\"big\" will not find a note that says \"size\" unless the note lists both), notice a spelling mistake, take word order or meaning into account, or tell you that no note answers your question: with common words it always offers something, so read the found words."),
      h("p", {}, "Nothing you type leaves your browser.")),
    h("h2", {}, "All questions"),
    h("p", { class: "muted" }, `${help.notes.length} notes; ${drafts} of them are drafts (not yet reviewed).`),
    ...topics.flatMap((t) => [h("h3", {}, t), h("ul", { class: "help-all" }, ...help.notes.filter((n) => n.topic === t).map((n) => h("li", {}, h("a", { href: `#/help/${encodeURIComponent(n.id)}` }, n.question))))]));
}

function notePage(byId, id) {
  const n = byId.get(id);
  if (!n) return h("div", {}, h("h1", {}, "Note not found"), h("p", {}, "There is no note ", h("code", {}, id), ". ", h("a", { href: "#/help" }, "Back to the help")));
  const titleOf = (i) => (byId.get(i) || {}).question;
  const related = n.see.filter((i) => byId.has(i));
  return h("div", { class: "help-note" },
    h("p", {}, h("a", { href: "#/help" }, "← Help")),
    h("h1", {}, n.question),
    h("p", { class: "muted" }, `${n.topic} · ${statusLine(n)}`),
    h("div", { class: "card" }, ...renderMarkdown(n.body, titleOf)),
    ...(n.refs.length ? [h("h2", {}, "Sources"), h("ul", { class: "help-refs" }, ...n.refs.map(refItem))] : []),
    ...(n.learn ? [h("p", {}, "This metric is also listed with all others on the ", h("a", { href: `#/learn/${n.learn}` }, "Learn page"), ".")] : []),
    ...(related.length ? [h("h2", {}, "Related questions"), h("ul", {}, ...related.map((i) => h("li", {}, h("a", { href: `#/help/${encodeURIComponent(i)}` }, byId.get(i).question))))] : []));
}
