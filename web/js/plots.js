// Plots drawn as SVG by hand: a scatter plot of two metrics and one row of dots per metric ("strips").
// Every design is one dot. Dots are never coloured by a value: blue = design, orange = the selected design, dark ring = shortlisted.
import { s, h, niceTicks, fmt } from "./util.js";

const INK = "#191919", INK2 = "#666666", GRID = "#e7e7e7", AXIS = "#c2c2c2", DOT = "#257de0", SEL = "#f47230";

// ---- one shared tooltip (text only; shown on hover and on keyboard focus) ----
let tipEl = null;
function tipBox() {
  if (!tipEl) { tipEl = h("div", { class: "tip", role: "tooltip", hidden: true }); document.body.append(tipEl); }
  return tipEl;
}
export function showTip(content, x, y) {
  const t = tipBox();
  t.replaceChildren(...(Array.isArray(content) ? content : [content]));
  t.hidden = false;
  const w = t.offsetWidth, hgt = t.offsetHeight;
  t.style.left = Math.max(4, Math.min(x + 14, window.innerWidth - w - 4)) + "px";
  t.style.top = Math.max(4, Math.min(y + 14, window.innerHeight - hgt - 4)) + "px";
}
export function hideTip() { if (tipEl) tipEl.hidden = true; }
export function attachTip(el, contentFn) {
  const at = (ev) => {
    if (ev.type === "focus" || ev.type === "focusin") { const r = el.getBoundingClientRect(); showTip(contentFn(), r.left + r.width / 2, r.bottom - 10); }
    else showTip(contentFn(), ev.clientX, ev.clientY);
  };
  el.addEventListener("pointermove", at); el.addEventListener("pointerenter", at); el.addEventListener("focus", at);
  el.addEventListener("pointerleave", hideTip); el.addEventListener("blur", hideTip);
}

function domain(values, pad = 0.06) {
  let lo = Math.min(...values), hi = Math.max(...values);
  if (!(hi > lo)) { lo -= 1; hi += 1; }
  const p = (hi - lo) * pad;
  return [lo - p, hi + p];
}
const label = (m) => m.label + (m.unit ? ` (${m.unit})` : "");

function dot(g, d, cx, cy, ctx, tipLines) {
  const active = d.id === ctx.active, short = ctx.shortlist.has(d.id);
  const r = active ? 7 : 5;
  const grp = s("g", { class: "dot" });
  grp.append(s("circle", { cx, cy, r: r + 1, fill: short ? INK : "#fff" })); // the 2 px ring in the surface colour, dark when shortlisted
  grp.append(s("circle", { cx, cy, r: r - 1, fill: active ? SEL : DOT }));
  const hit = s("circle", { cx, cy, r: 14, fill: "transparent", tabindex: 0, role: "button", "aria-label": `${d.id}: ${tipLines.join(", ")}`, class: "hit" });
  hit.addEventListener("click", () => ctx.onSelect(d.id));
  hit.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ctx.onSelect(d.id); } });
  attachTip(hit, () => [h("strong", {}, tipLines[0]), h("br"), ...tipLines.slice(1).flatMap((l, i) => (i ? [h("br"), l] : [l]))]);
  g.append(grp, hit);
}

// ctx: {designs: [{id, metrics}], dict: Map(id -> metric), active, shortlist: Set, onSelect(id)}
export function scatter(ctx, xId, yId) {
  const W = 520, H = 340, L = 58, R = 14, T = 12, B = 46;
  const xm = ctx.dict.get(xId), ym = ctx.dict.get(yId);
  const pts = ctx.designs.filter((d) => d.metrics[xId] != null && d.metrics[yId] != null);
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, class: "plot", role: "group", "aria-label": `${label(ym)} against ${label(xm)}, one dot per design` });
  if (!pts.length) return svg;
  const [x0, x1] = domain(pts.map((d) => d.metrics[xId])), [y0, y1] = domain(pts.map((d) => d.metrics[yId]));
  const X = (v) => L + ((v - x0) / (x1 - x0)) * (W - L - R), Y = (v) => H - B - ((v - y0) / (y1 - y0)) * (H - T - B);
  for (const t of niceTicks(y0, y1, 5)) {
    svg.append(s("line", { x1: L, x2: W - R, y1: Y(t), y2: Y(t), stroke: GRID, "stroke-width": 1 }), s("text", { x: L - 8, y: Y(t) + 4, "text-anchor": "end", fill: INK2, "font-size": 11 }, fmt(t, 2)));
  }
  for (const t of niceTicks(x0, x1, 6)) svg.append(s("text", { x: X(t), y: H - B + 16, "text-anchor": "middle", fill: INK2, "font-size": 11 }, fmt(t, 2)));
  svg.append(s("line", { x1: L, x2: W - R, y1: H - B, y2: H - B, stroke: AXIS }), s("line", { x1: L, x2: L, y1: T, y2: H - B, stroke: AXIS }));
  svg.append(s("text", { x: (L + W - R) / 2, y: H - 8, "text-anchor": "middle", fill: INK2, "font-size": 12 }, label(xm)));
  svg.append(s("text", { transform: `translate(14 ${(T + H - B) / 2}) rotate(-90)`, "text-anchor": "middle", fill: INK2, "font-size": 12 }, label(ym)));
  const g = s("g");
  svg.append(g);
  // the selected design is drawn last so that it is never hidden behind another dot
  for (const d of [...pts].sort((a, b) => (a.id === ctx.active) - (b.id === ctx.active))) {
    dot(g, d, X(d.metrics[xId]), Y(d.metrics[yId]), ctx, [d.id, `${xm.label}: ${fmt(d.metrics[xId])} ${xm.unit}`, `${ym.label}: ${fmt(d.metrics[yId])} ${ym.unit}`]);
  }
  return svg;
}

// One row per metric; the dots of a row share a horizontal axis. Vertical offsets only separate dots, they carry no value.
export function strips(ctx, metricIds) {
  const W = 520, L = 170, R = 16, ROW = 46;
  const svg = s("svg", { viewBox: `0 0 ${W} ${metricIds.length * ROW + 6}`, class: "plot strips", role: "group", "aria-label": "Every metric: one row per metric, one dot per design" });
  for (const [k, id] of metricIds.entries()) {
    const m = ctx.dict.get(id), y = k * ROW + 20;
    const ds = ctx.designs.filter((d) => d.metrics[id] != null);
    svg.append(s("text", { x: L - 10, y: y + 4, "text-anchor": "end", fill: INK, "font-size": 12 }, label(m)));
    if (!ds.length) { svg.append(s("text", { x: L, y: y + 4, fill: INK2, "font-size": 11 }, "no values")); continue; }
    const [a, b] = domain(ds.map((d) => d.metrics[id]), 0.04);
    const X = (v) => L + ((v - a) / (b - a)) * (W - L - R);
    svg.append(s("line", { x1: L, x2: W - R, y1: y, y2: y, stroke: AXIS }));
    for (const t of niceTicks(a, b, 4)) svg.append(s("line", { x1: X(t), x2: X(t), y1: y - 3, y2: y + 3, stroke: AXIS }), s("text", { x: X(t), y: y + 19, "text-anchor": "middle", fill: INK2, "font-size": 10 }, fmt(t, 2)));
    const g = s("g");
    svg.append(g);
    for (const d of [...ds].sort((p, q) => (p.id === ctx.active) - (q.id === ctx.active))) {
      const i = ctx.designs.indexOf(d);
      dot(g, d, X(d.metrics[id]), y - 8 + ((i * 7) % 5) * 4, ctx, [d.id, `${m.label}: ${fmt(d.metrics[id])} ${m.unit}`]);
    }
  }
  return svg;
}
