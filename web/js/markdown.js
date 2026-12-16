// The small part of Markdown the help notes and the Learn and Tutorial chapters use: paragraphs, "## " and "### " headings, "- " lists, "1. " numbered lists,
// "> " call-out boxes (a first word in bold, "Principle", "For your target" or "Try it", gives the box its kind), "| a | b |" tables (second line "| --- | --- |"), **bold**, `code`, [[note-id]] links to help notes, [[learn:id]] and [[tutorial:id]] links to chapters and steps,
// [[ref:3]] and [[ref:3,5]] citations (the numbers of the reference list of the Learn page, written by build_pages.py; shown as [3] and [3, 5], each number a link), [text](https://...) and [text](#/page) links, and figures on a line of their own: ![alt text](learn/figures/name.svg "caption"). Built with text nodes only (see h() in util.js): a text can never inject markup.
import { h } from "./util.js";

const INLINE = /(\*\*[^*]+\*\*|`[^`]+`|\[\[[^\]]+\]\]|\[[^\]]+\]\((?:https?:\/\/|#)[^)\s]*\))/;

export function inline(text, titleOf = () => null) {
  return text.split(INLINE).filter((p) => p !== "").map((p) => {
    if (p.startsWith("**") && p.endsWith("**")) return h("strong", {}, p.slice(2, -2));
    if (p.startsWith("`") && p.endsWith("`")) return h("code", {}, p.slice(1, -1));
    if (p.startsWith("[[")) {
      const id = p.slice(2, -2), cite = id.match(/^ref:(\d+(?:,\d+)*)$/);
      if (cite) {   // a citation: every number links to its entry in the list of references
        const nums = cite[1].split(",");
        return h("span", { class: "cite" }, "[", ...nums.flatMap((n, i) => [...(i ? [", "] : []), h("a", { href: `#/learn/references--ref-${n}`, title: `Reference ${n}` }, n)]), "]");
      }
      const m = id.match(/^(learn|tutorial):(.+)$/);
      return h("a", { href: m ? `#/${m[1]}/${encodeURIComponent(m[2])}` : `#/help/${encodeURIComponent(id)}` }, titleOf(id) || id);
    }
    const link = p.match(/^\[([^\]]+)\]\(([^)\s]*)\)$/);
    if (link) return h("a", { href: link[2], ...(link[2].startsWith("http") ? { rel: "noopener noreferrer", target: "_blank" } : {}) }, link[1]);
    return p;
  });
}

// The text of a heading as a short identifier ("What the model was given" -> "what-the-model-was-given").
export const slug = (text) => text.replace(/[*`]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

// options: shift (0 or more) lowers the heading levels, so a chapter inside a longer page keeps its own title as the top level;
// idPrefix gives every heading an identifier (idPrefix + slug of its text) that a link can point to.
export function renderMarkdown(md, titleOf, { shift = 0, idPrefix = null } = {}) {
  const out = [];
  const used = new Set();
  for (const block of md.trim().split(/\n{2,}/)) {
    const lines = block.split("\n");
    const head = lines.length === 1 && lines[0].match(/^(#{2,3}) (.+)$/);
    if (head) {
      const attrs = {};
      if (idPrefix !== null) { let id = idPrefix + slug(head[2]), k = 2; while (used.has(id)) id = `${idPrefix}${slug(head[2])}-${k++}`; used.add(id); attrs.id = id; }
      out.push(h(`h${head[1].length + shift}`, attrs, ...inline(head[2], titleOf)));
    }
    else if (lines.length === 1 && /^!\[[^\]]+\]\((?:learn|tutorial)\/figures\/[a-z0-9_-]+\.(?:svg|png)\s+"[^"]+"\)$/.test(lines[0])) {
      // a figure: ![alt text](learn/figures/name.svg "caption"); only files of the figures folders of the page are allowed
      const f = lines[0].match(/^!\[([^\]]+)\]\(([^\s]+)\s+"([^"]+)"\)$/);
      out.push(h("figure", { class: "figure" }, h("img", { src: f[2], alt: f[1] }), h("figcaption", {}, ...inline(f[3], titleOf))));
    }
    else if (lines.every((l) => l.startsWith("- "))) out.push(h("ul", {}, ...lines.map((l) => h("li", {}, ...inline(l.slice(2), titleOf)))));
    else if (lines.every((l) => /^\d+\. /.test(l))) out.push(h("ol", {}, ...lines.map((l) => h("li", {}, ...inline(l.replace(/^\d+\. /, ""), titleOf)))));
    else if (lines.every((l) => l.startsWith("> "))) {
      const text = lines.map((l) => l.slice(2)).join(" ");
      const kind = text.match(/^\*\*(Principle|For your target|Try it)[.:]?\*\*/);
      const cls = kind ? { "Principle": "callout", "Try it": "callout", "For your target": "callout callout-target" }[kind[1]] : "callout";
      out.push(h("aside", { class: cls }, h("p", {}, ...inline(text, titleOf))));
    }
    else if (lines.length >= 3 && lines.every((l) => l.startsWith("|") && l.endsWith("|")) && /^\|(\s*:?-{3,}:?\s*\|)+$/.test(lines[1])) {
      const cells = (l) => l.slice(1, -1).split("|").map((c) => c.trim());
      out.push(h("table", { class: "course-table" },
        h("thead", {}, h("tr", {}, ...cells(lines[0]).map((c) => h("th", { scope: "col" }, ...inline(c, titleOf))))),
        h("tbody", {}, ...lines.slice(2).map((l) => h("tr", {}, ...cells(l).map((c) => h("td", {}, ...inline(c, titleOf))))))));
    }
    else out.push(h("p", {}, ...inline(lines.join(" "), titleOf)));
  }
  return out;
}
