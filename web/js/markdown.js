// The small part of Markdown the help notes and the Learn and Tutorial chapters use: paragraphs, "## " and "### " headings, "- " lists, "1. " numbered lists,
// "> " call-out boxes (used for "Try it"), **bold**, `code`, [[note-id]] links to help notes, [[learn:id]] and [[tutorial:id]] links to chapters and steps,
// [text](https://...) and [text](#/page) links. Built with text nodes only (see h() in util.js): a text can never inject markup.
import { h } from "./util.js";

const INLINE = /(\*\*[^*]+\*\*|`[^`]+`|\[\[[^\]]+\]\]|\[[^\]]+\]\((?:https?:\/\/|#)[^)\s]*\))/;

export function inline(text, titleOf = () => null) {
  return text.split(INLINE).filter((p) => p !== "").map((p) => {
    if (p.startsWith("**") && p.endsWith("**")) return h("strong", {}, p.slice(2, -2));
    if (p.startsWith("`") && p.endsWith("`")) return h("code", {}, p.slice(1, -1));
    if (p.startsWith("[[")) {
      const id = p.slice(2, -2), m = id.match(/^(learn|tutorial):(.+)$/);
      return h("a", { href: m ? `#/${m[1]}/${encodeURIComponent(m[2])}` : `#/help/${encodeURIComponent(id)}` }, titleOf(id) || id);
    }
    const link = p.match(/^\[([^\]]+)\]\(([^)\s]*)\)$/);
    if (link) return h("a", { href: link[2], ...(link[2].startsWith("http") ? { rel: "noopener noreferrer", target: "_blank" } : {}) }, link[1]);
    return p;
  });
}

export function renderMarkdown(md, titleOf) {
  const out = [];
  for (const block of md.trim().split(/\n{2,}/)) {
    const lines = block.split("\n");
    const head = lines.length === 1 && lines[0].match(/^(#{2,3}) (.+)$/);
    if (head) out.push(h(head[1].length === 2 ? "h2" : "h3", {}, ...inline(head[2], titleOf)));
    else if (lines.every((l) => l.startsWith("- "))) out.push(h("ul", {}, ...lines.map((l) => h("li", {}, ...inline(l.slice(2), titleOf)))));
    else if (lines.every((l) => /^\d+\. /.test(l))) out.push(h("ol", {}, ...lines.map((l) => h("li", {}, ...inline(l.replace(/^\d+\. /, ""), titleOf)))));
    else if (lines.every((l) => l.startsWith("> "))) out.push(h("aside", { class: "callout" }, h("p", {}, ...inline(lines.map((l) => l.slice(2)).join(" "), titleOf))));
    else out.push(h("p", {}, ...inline(lines.join(" "), titleOf)));
  }
  return out;
}
