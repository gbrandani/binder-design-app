// Pieces shared by several pages: metric formatting and explanations, the recipe card, the sequence strip.
import { h, fmt } from "./util.js";
import { attachTip } from "./plots.js";

export const DEFAULT_COLUMNS = ["binder_length", "plddt_binder", "binder_fold_rmsd", "binder_placement_rmsd", "ipae_mean", "ipae_min_pair", "ipsae_d0res", "iptm", "epitope_recovery", "hotspot_atoms_within_4p5_designed"];

export const SOURCE_NAME = { esmfold2: "ESMFold2-Fast prediction", design: "the design itself (no prediction)" };

export function fmtMetric(m, v) {
  if (v == null) return "n/a";
  if (Number.isInteger(v)) return String(v);
  return fmt(v, m.range && m.range[1] === 1 ? 3 : 2);
}
export function metricLabel(m) { return m.label + (m.unit ? ` (${m.unit})` : ""); }

// the explanation shown on hover or focus and on the Learn page
export function metricExplanation(m) {
  return [
    h("strong", {}, metricLabel(m)), h("br"),
    h("span", { class: "muted" }, "from " + SOURCE_NAME[m.source]), h("br"),
    h("span", {}, "Says: " + m.says), ...(m.does_not_say ? [h("br"), h("span", {}, "Does not say: " + m.does_not_say)] : []),
    ...(m.limits ? [h("br"), h("span", {}, "Limits: " + m.limits)] : []),
  ];
}
export function withMetricTip(el, m) { el.setAttribute("tabindex", el.getAttribute("tabindex") || "0"); attachTip(el, () => metricExplanation(m)); return el; }

// A job made from an uploaded file: the design model numbers each target chain 1..n, and the job keeps the table (model number -> chain and number in the file).
// The structure view, the tables and the sequence strips use the model's numbers; these helpers say what they are in the user's file. Demo jobs have no table (null).
export function fileLabel(job, chain, resi) {
  const row = (job.inputs.target_numbering || []).find((r) => r.chain === chain && r.model_number === resi);
  return row ? `${row.upload_chain}${row.pdb_number}${row.icode}` : null;
}
export function fileRange(job, chain) {
  const rows = (job.inputs.target_numbering || []).filter((r) => r.chain === chain);
  if (!rows.length) return null;
  const a = rows[0], b = rows[rows.length - 1];
  return `chain ${a.upload_chain} of your file, residues ${a.pdb_number}${a.icode} to ${b.pdb_number}${b.icode}`;
}

// "chain B: Tyr40 (A56 in your file), Met99 (A115 in your file)" from the hotspots of a job; "none given" when there are none
export function hotspotText(hotspots, job = null) {
  if (!hotspots.length) return "none given";
  const by = new Map();
  for (const x of hotspots) by.set(x.chain, [...(by.get(x.chain) || []), x]);
  return [...by].map(([c, xs]) => `chain ${c}: ` + xs.map((x) => {
    const f = job && fileLabel(job, x.chain, x.res_id);
    return `${x.res_name.charAt(0)}${x.res_name.slice(1).toLowerCase()}${x.res_id}${f ? ` (${f} in your file)` : ""}`;
  }).join(", ")).join("; ");
}
export function hotspotShort(hotspots) {
  const by = new Map();
  for (const x of hotspots) by.set(x.chain, [...(by.get(x.chain) || []), x.res_id]);
  return [...by].map(([c, ids]) => ids.map((i) => `${c}${i}`).join(", ")).join(", ");
}

// the hotspot as typed, before any design exists to report it: "B40 CG,OH; B99 CG,SD" with the number in the file
function hotspotTyped(typed, job) {
  return typed.map((x) => `${x.chain}${x.res_id} ${x.atoms.join(",")}${fileLabel(job, x.chain, x.res_id) ? ` (${fileLabel(job, x.chain, x.res_id)} in your file)` : ""}`).join("; ");
}

const row = (k, v) => [h("dt", {}, k), h("dd", {}, v)];

// The recipe card: everything that defines how the designs were made, in plain words.
export function recipeCard(job, { open = true } = {}) {
  const i = job.inputs;
  return h("details", { class: "card recipe", ...(open ? { open: true } : {}) },
    h("summary", {}, "Recipe card: how these designs were made"),
    h("dl", {},
      ...row("Target", i.target_chains.map((c) => `chain ${c.id}, ${c.residues} residues`).join("; ")),
      ...(job.inputs.target_numbering ? row("Numbering", h("span", {}, "The design model numbers each target chain from 1, so the structure view, the tables and the sequence strips use these numbers. In your file: ",
        i.target_chains.map((c) => `chain ${c.id} = ${fileRange(job, c.id)}`).join("; "), ".")) : []),
      ...(i.warnings && i.warnings.length ? row("Notes on the input", h("span", {}, i.warnings.join(" "))) : []),
      ...row("Hotspot", i.hotspot_atoms ? `${i.hotspot_atoms} atoms: ` + (i.hotspots.length ? hotspotText(i.hotspots, job) : hotspotTyped(i.hotspots_typed || [], job)) : "none given (the model is not told where the binder should bind)"),
      ...row("Binder length", `${i.binder_length_range} residues (one value drawn at random for each design; the model is not told the range)`),
      ...row("How the target is given", job.recipe.label + ". " + job.recipe.atoms_given + "; " + job.recipe.coordinates),
      ...row("Designs", `${job.designs.length} design${job.designs.length === 1 ? "" : "s"} from ${i.seeds.length} call${i.seeds.length === 1 ? "" : "s"} (seeds ${i.seeds.join(", ")}), one design per call`),
      ...row("Design model", job.versions.design_model + "; checkpoint " + job.versions.checkpoint_revision.slice(0, 12)),
      ...row("Settings", `${job.settings.sampling_steps} sampling steps, ${job.settings.precision}, ${job.settings.recycling}, batch size ${job.settings.batch_size}`),
      ...row("Validator", job.versions.validator),
      ...row("Input file checksum", h("code", {}, i.input_file_sha256.slice(0, 16) + "…")),
      ...(job.rationale ? row("Rationale", job.rationale) : [])),
    h("p", { class: "muted" }, job.demo_note));
}

// Sequence of one chain as groups of ten residues. rows: [[chain, resi, aa]] of that chain; mark(resi) -> class name or "".
export function sequenceStrip(chainId, rows, { mark = () => "", title = () => "", shade = null } = {}) {
  const groups = [];
  for (let k = 0; k < rows.length; k += 10) {
    const part = rows.slice(k, k + 10);
    groups.push(h("span", { class: "seq-group" },
      h("span", { class: "seq-num" }, String(part[0][1])),
      h("span", { class: "seq-res" }, ...part.map((r, j) => {
        const sh = shade ? shade(k + j) : null;
        const e = h("span", { class: "aa " + mark(r[1]), ...(sh ? { style: `background:${sh.bg};color:${sh.fg}` } : {}), tabindex: -1 }, r[2]);
        attachTip(e, () => title(r, k + j));
        return e;
      }))));
  }
  return h("div", { class: "seq" }, h("div", { class: "seq-chain" }, `Chain ${chainId} (${rows.length} residues)`), h("div", { class: "seq-body" }, ...groups));
}

// ---------------------------------------------------------------- reference values (data/demo/reference.json, made by server/tools/make_reference_data.py)
// The same metrics for designs that other groups made and tested in the laboratory. Context, not a limit: no threshold, colour or verdict comes from it.
const refTriple = (m, x) => `${fmtMetric(m, x.median)} (${fmtMetric(m, x.p10)} to ${fmtMetric(m, x.p90)})`;
const LEARN_REF = "#/learn/reference-data";

// the section of the job page: a table of every metric that has reference values
export function referenceSection(app) {
  const ref = app.reference;
  if (!ref) return null;
  const P = ref.populations, A = P.all_eligible_weighted, N = P.not_preselected;
  const metrics = app.dict.list.filter((m) => ref.metrics[m.id]);
  const head = ["Metric", `Binders, ${A.experiments} experiments`, `Non-binders, ${A.experiments} experiments`, `Binders, ${N.experiments} experiments not pre-selected`, `Non-binders, ${N.experiments} experiments not pre-selected`, "Same kind of design, binder sequence shuffled"];
  const cell = (m, group, pop) => h("td", { class: "num" }, refTriple(m, pop ? ref.metrics[m.id][group][pop] : ref.metrics[m.id][group]));
  return h("details", { class: "card reference", open: true },
    h("summary", {}, h("strong", {}, "Reference: the same numbers for designs that other groups tested in the laboratory")),
    h("p", {}, `ESMFold2-Fast was run on designs made and tested by other groups: ${A.binders + A.non_binders} designs in the ${A.experiments} experiments below, of which ${A.binders} bound their target in the experiment and ${A.non_binders} did not. The table gives, for each metric, the median and, in brackets, the 10th and 90th percentile: the middle 80 % of the group lies between them. Every experiment counts once in each group, because the experiments differ in size and in how many binders they had.`),
    h("div", { class: "table-scroll" }, h("table", { class: "metrics" },
      h("thead", {}, h("tr", {}, ...head.map((t) => h("th", { scope: "col" }, t)))),
      h("tbody", {}, ...metrics.map((m) => h("tr", {}, h("th", { scope: "row" }, metricLabel(m)), cell(m, "binders", "all_eligible_weighted"), cell(m, "non_binders", "all_eligible_weighted"),
        cell(m, "binders", "not_preselected"), cell(m, "non_binders", "not_preselected"), cell(m, "shuffled", null)))))),
    h("p", { class: "muted" }, `The ranges of binders and non-binders overlap widely, and these designs were made with other methods than RFD4-Proteina, so this is context for reading a number and not a limit. The two populations differ because ${A.experiments - N.experiments} of the ${A.experiments} experiments look pre-selected with AlphaFold2 (their non-binders had already been through an AlphaFold2 check). The shuffled sequences show what the numbers look like when the sequence carries no information. `,
      h("a", { href: LEARN_REF }, "How this reference set was made and what it can and cannot say (Learn)"), "."));
}

// the cell of the table of one design: medians only (the ranges are in the title of the cell and in the table of the job page)
export function referenceCell(app, m) {
  const ref = app.reference;
  const r = ref && ref.metrics[m.id];
  if (!r) return h("td", { class: "muted" }, "none");
  const A = ref.populations.all_eligible_weighted, N = ref.populations.not_preselected;
  const med = (x) => fmtMetric(m, x.median);
  return h("td", { class: "ref", title: `Binders ${refTriple(m, r.binders.all_eligible_weighted)}; non-binders ${refTriple(m, r.non_binders.all_eligible_weighted)} (${A.experiments} experiments). Binders ${refTriple(m, r.binders.not_preselected)}; non-binders ${refTriple(m, r.non_binders.not_preselected)} (${N.experiments} experiments not pre-selected). Shuffled ${refTriple(m, r.shuffled)}.` },
    h("span", {}, `${A.experiments} experiments: binders ${med(r.binders.all_eligible_weighted)}, non-binders ${med(r.non_binders.all_eligible_weighted)}`), h("br"),
    h("span", {}, `${N.experiments} not pre-selected: binders ${med(r.binders.not_preselected)}, non-binders ${med(r.non_binders.not_preselected)}`), h("br"),
    h("span", {}, `shuffled sequence: ${med(r.shuffled)}`));
}
