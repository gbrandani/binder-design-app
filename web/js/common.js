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
      ...row("Hotspot", i.hotspot_atoms ? `${i.hotspot_atoms} atoms: ` + (i.hotspots.length ? hotspotText(i.hotspots, job) : hotspotTyped(i.hotspots_typed || [], job)) : "none given (the model is not told where the binder should bind)"),
      ...row("Binder length", `${i.binder_length_range} residues (one value drawn at random for each design; the model is not told the range)`),
      ...row("How the target is given", job.recipe.label + ". " + job.recipe.atoms_given + "; " + job.recipe.coordinates),
      ...row("Designs", `${job.designs.length} design${job.designs.length === 1 ? "" : "s"} from ${i.seeds.length} call${i.seeds.length === 1 ? "" : "s"} (seeds ${i.seeds.join(", ")}), one design per call`),
      ...row("Design model", job.versions.design_model + "; checkpoint " + job.versions.checkpoint_revision.slice(0, 12)),
      ...row("Settings", `${job.settings.sampling_steps} sampling steps, ${job.settings.precision}, ${job.settings.recycling}, batch size ${job.settings.batch_size}`),
      ...row("Validator", job.versions.validator),
      ...row("Input file checksum", h("code", {}, i.input_file_sha256.slice(0, 16) + "…"))),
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
