// The small part of Markdown the help notes use: paragraphs, "- " lists, **bold**, `code`, [[note-id]] links, [text](https://...) links.
// Built with text nodes only (see h() in util.js): a note can never inject markup.
import { h } from "./util.js";

const INLINE = /(\*\*[^*]+\*\*|`[^`]+`|\[\[[^\]]+\]\]|\[[^\]]+\]\((?:https?:\/\/|#)[^)\s]*\))/;

export function inline(text, titleOf = () => null) {
  return text.split(INLINE).filter((p) => p !== "").map((p) => {
    if (p.startsWith("**") && p.endsWith("**")) return h("strong", {}, p.slice(2, -2));
    if (p.startsWith("`") && p.endsWith("`")) return h("code", {}, p.slice(1, -1));
    if (p.startsWith("[[")) { const id = p.slice(2, -2); return h("a", { href: `#/help/${encodeURIComponent(id)}` }, titleOf(id) || id); }
    const link = p.match(/^\[([^\]]+)\]\(([^)\s]*)\)$/);
    if (link) return h("a", { href: link[2], ...(link[2].startsWith("http") ? { rel: "noopener noreferrer", target: "_blank" } : {}) }, link[1]);
    return p;
  });
}

export function renderMarkdown(md, titleOf) {
  const out = [];
  for (const block of md.trim().split(/\n{2,}/)) {
    const lines = block.split("\n");
    if (lines.every((l) => l.startsWith("- "))) out.push(h("ul", {}, ...lines.map((l) => h("li", {}, ...inline(l.slice(2), titleOf)))));
    else out.push(h("p", {}, ...inline(lines.join(" "), titleOf)));
  }
  return out;
}
