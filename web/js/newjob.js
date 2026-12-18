// The New job page when the page is served by the local service: upload a structure, choose the target chains and residues, say where the binder should bind,
// choose the binder length and the number of designs, read the recipe and start the job. One page of steps (not a hidden wizard); the recipe on the right is
// always the exact input that will be sent. The page gives facts and never advice: nothing here says whether a choice is a good one.
import { h, fmt } from "./util.js";
import { createPreviewViewer } from "./viewer.js";
import { sequenceStrip } from "./common.js";

// ---------------------------------------------------------------- reading what the user typed (pure functions, also used by tests/newjob_check.mjs)
const RANGE = /^-?\d+[A-Za-z]?(?:\s*-\s*-?\d+[A-Za-z]?)?$/;
export const rangeOk = (t) => RANGE.test(t.trim());

// "A:56, A:115-117 B20" -> [["A", "56"], ["A", "115-117"], ["B", "20"]]; a bare number belongs to the only target chain; throws an Error with a plain message
export function parseResidues(text, chains) {
  const out = [];
  for (const tok of text.split(/[\s,;]+/).filter(Boolean)) {
    let m = tok.match(/^([A-Za-z0-9]):(.+)$/) || tok.match(/^([A-Za-z])(-?\d.*)$/);
    if (!m && /^-?\d/.test(tok) && chains.length === 1) m = [tok, chains[0], tok];
    if (!m || !rangeOk(m[2])) throw new Error(`cannot read "${tok}"; write the chain and the residue number as in your file, for example A:56 or A:56-58`);
    out.push([m[1], m[2].replace(/\s+/g, "")]);
  }
  return out;
}
// "80" -> "80-80"; "50-120" stays; null when it is not a length or a range of lengths
export function lengthRange(text) {
  const m = text.trim().match(/^(\d+)(?:\s*-\s*(\d+))?$/);
  if (!m) return null;
  const lo = +m[1], hi = m[2] == null ? lo : +m[2];
  return lo >= 1 && hi >= lo ? `${lo}-${hi}` : null;
}
const number = (label) => parseInt(label, 10); // "52A" -> 52 (the 3D view selects by number)
// "17-131" -> ["17", "131"]; "56" -> ["56", "56"]; "-5--1" -> ["-5", "-1"]
export function ends(text) {
  const m = text.trim().match(/^(-?\d+[A-Za-z]?)(?:\s*-\s*(-?\d+[A-Za-z]?))?$/);
  return m ? [m[1], m[2] == null ? m[1] : m[2]] : null;
}

// The places where the selected residues of a chain are not continuous (residues missing from the file): the design model refuses such a chain, so the page says so
// before the start. chain: one entry of /api/inspect (labels, breaks); returns {breaks: [{a, b, distance}], stretches: ["43-58", "60-81", ...]} for the range typed.
export function continuity(chain, rangeText) {
  const e = ends(rangeText || ""), labels = chain.labels || [];
  const lo = e ? labels.indexOf(e[0]) : 0, hi = e ? labels.indexOf(e[1]) : labels.length - 1;
  if (lo < 0 || hi < lo) return { breaks: [], stretches: [] };
  const inside = (chain.breaks || []).filter((x) => x.after >= lo && x.after + 1 <= hi);
  const cuts = [...inside.map((x) => x.after + 1), hi + 1], stretches = [];
  let from = lo;
  for (const c of cuts) { stretches.push(c - from > 1 ? `${labels[from]}-${labels[c - 1]}` : labels[from]); from = c; }
  return { breaks: inside, stretches };
}

const rowOf = (k, v) => [h("dt", {}, k), h("dd", {}, v)];

export async function liveNewJobPage(app) {
  const { backend } = app;
  const [status, rules] = await Promise.all([backend.status(), backend.hotspotRules()]);
  const st = {
    file: null, text: "", format: "pdb", info: null, use: {}, range: {},
    hotText: "", rule: rules.default, seed: "1", atoms: null, atomsError: "", manual: new Map(),
    length: "50-120", n: "8", firstSeed: "1", title: "", rationale: "", basedOn: "",
  };
  const fieldInputs = {};
  const viewer = createPreviewViewer({ height: 320 });
  const fileMsg = h("div", { role: "status" }), chainsBox = h("div"), stripsBox = h("div"), hotspotOut = h("div"), summary = h("div"), submitBox = h("div");
  const root = h("div", { class: "new-job" });

  // ------------------------------------------------ what the current choices mean
  const chainsUsed = () => (st.info ? st.info.chains.filter((c) => st.use[c.chain]) : []);
  const targets = () => chainsUsed().map((c) => `${c.chain}:${st.range[c.chain].trim()}`);
  const targetProblems = () => {
    const bad = chainsUsed().filter((c) => !rangeOk(st.range[c.chain] || ""));
    return bad.map((c) => `chain ${c.chain}: the residue range "${st.range[c.chain]}" cannot be read; write it like ${c.first}-${c.last}`);
  };
  const breakText = (breaks) => breaks.slice(0, 6).map((x) => `${x.a} and ${x.b}`).join(", ") + (breaks.length > 6 ? `, and ${breaks.length - 6} more` : "");
  const maxN = status.max_designs || 20;   // the service refuses more; the number is checked before any list of seeds is built
  const seeds = () => {
    const n = +st.n, first = +st.firstSeed;
    return Number.isInteger(n) && n >= 1 && n <= maxN && Number.isInteger(first) ? Array.from({ length: n }, (_, k) => first + k) : null;
  };
  const hotspotArgs = () => (st.atoms ? st.atoms.residues : []).map((r) => ({ r, atoms: ticked(r) })).filter((x) => x.atoms.length)
    .map((x) => `${x.r.chain}:${x.r.label}:${x.atoms.join(",")}`);
  const ticked = (r) => (st.manual.get(`${r.chain}:${r.label}`) ? [...st.manual.get(`${r.chain}:${r.label}`)] : r.atoms.filter((a) => a.flagged).map((a) => a.name));
  const problems = () => {
    const p = [];
    if (!st.info) p.push("choose a structure file (step 1)");
    else if (!chainsUsed().length) p.push("tick at least one chain of your file as the target (step 1)");
    p.push(...targetProblems());
    if (st.hotText.trim() && !st.atoms) p.push(st.atomsError ? "the hotspot residues cannot be used yet (step 2)" : "the hotspot atoms are not ready yet (step 2)");
    if (!lengthRange(st.length)) p.push("the binder length must be a number or a range such as 50-120 (step 3)");
    if (!seeds()) p.push(`the number of designs must be a whole number from 1 to ${maxN} and the first seed a whole number (step 3)`);
    if (!status.biohub_key_set) p.push("the service does not have the Biohub key, so it would refuse the job; set it and start the service again");
    return p;
  };

  // ------------------------------------------------ step 1: the file
  const fileInput = h("input", { type: "file", id: "upload", accept: ".cif,.mmcif", "aria-describedby": "upload-note" });
  fileInput.addEventListener("change", () => { if (fileInput.files[0]) { st.basedOn = ""; loadMsg.replaceChildren(); useFile(fileInput.files[0]); } });
  async function useFile(f) {
    fileMsg.replaceChildren(h("p", { class: "muted" }, "Reading the file…"));
    try {
      const [text, info] = await Promise.all([f.text(), backend.inspect(f)]);
      Object.assign(st, { file: f, text, info, format: "cif", use: {}, range: {}, atoms: null, atomsError: "", manual: new Map() });
      viewer.reset();
      const notes = [...info.chains.flatMap((c) => (c.notes || []).map((n) => `chain ${c.chain}: ${n.text}`)), ...(info.dropped_chains || []).map((d) => d.text)];
      fileMsg.replaceChildren(h("p", {}, `${info.file}: ${info.chains.length} chain${info.chains.length === 1 ? "" : "s"}, ${info.size_bytes} bytes (first model only; water, ligands and ions are ignored).`),
        ...(notes.length ? [h("details", { class: "file-notes" }, h("summary", {}, `Notes on how the file was read (${notes.length})`),
          h("p", { class: "muted" }, "The design model uses only the backbone atoms and the sequence of the target, so a modified residue is read as the standard residue it comes from and a missing O atom is placed. A residue that cannot be used is left out like a residue that is missing from the file."),
          h("ul", {}, ...notes.map((n) => h("li", {}, n))))] : []));
    } catch (e) {
      Object.assign(st, { file: null, text: "", info: null, atoms: null });
      fileMsg.replaceChildren(h("p", { class: "error", role: "alert" }, e.message));
    }
    renderChains(); refreshAll();
  }

  // ------------------------------------------------ start from a design file of this app (the record inside it holds the request and the target file)
  const loadMsg = h("div", { role: "status" });
  const designInput = h("input", { type: "file", id: "design-file", accept: ".cif,.mmcif,.txt", "aria-describedby": "design-file-note" });
  designInput.addEventListener("change", async () => {
    const f = designInput.files[0];
    if (!f) return;
    loadMsg.replaceChildren(h("p", { class: "muted" }, "Reading the record in the file…"));
    try {
      const r = await backend.designFile(f);
      const info = r.info, who = [r.user.name, r.user.email].filter(Boolean).join(", ");
      const rows = [["Made by", who || "not given"], ["Job and design", `${info.job_id}, ${info.design_id} (seed ${info.seed})`], ["Job created", info.created || "not recorded"],
        ["Design model", (r.versions || {}).design_model || "not recorded"], ["Validator", (r.versions || {}).validator || "not recorded"]];
      const rec = h("dl", { class: "record" }, ...rows.flatMap(([k, v]) => rowOf(k, v)));
      if (!r.can_run_again) {
        loadMsg.replaceChildren(h("p", {}, "The record of this file was read. It does not hold the request and the target file (for example a pre-computed demo design), so it cannot fill this form."), rec);
        return;
      }
      const bytes = Uint8Array.from(atob(r.upload.base64), (c) => c.charCodeAt(0));
      await useFile(new File([bytes], r.upload.name, { type: "text/plain" }));
      const rq = r.request;
      st.use = {}; st.range = {}; st.manual = new Map(); st.atoms = null;
      for (const t of rq.targets) { const i = t.indexOf(":"); st.use[t.slice(0, i)] = true; st.range[t.slice(0, i)] = t.slice(i + 1); }
      const hot = rq.hotspots.map((x) => x.split(":"));
      st.hotText = [...new Set(hot.map(([c, l]) => `${c}:${l}`))].join(", ");
      for (const [c, l, atoms] of hot) st.manual.set(`${c}:${l}`, new Set(atoms.split(",")));
      Object.assign(st, { length: rq.binder_length, title: rq.title || "", rationale: rq.rationale || "", basedOn: `${info.job_id}/${info.design_id}` });
      const sd = rq.seeds, consecutive = sd.every((s, k) => s === sd[0] + k);
      const tooMany = sd.length > maxN;
      st.n = String(Math.min(sd.length, maxN)); st.firstSeed = String(sd[0]);
      hotInput.value = st.hotText; titleInput.value = st.title; rationale.value = st.rationale;
      for (const k of ["length", "n", "firstSeed"]) fieldInputs[k].value = st[k];
      renderChains(); refreshAll();
      const v = r.versions || {}, now = status.versions;
      const differs = ["design_model", "checkpoint_revision"].filter((k) => v[k] && v[k] !== now[k]);
      loadMsg.replaceChildren(h("p", {}, "Loaded: the target file, the chains and residues, the hotspot atoms, the length range, the seeds and the rationale of this file are filled in below. Change what you like and start the job as usual. ",
        "Started unchanged, the job repeats the design, because the same inputs and the same seed give the same design on the same installation."), rec,
        ...(tooMany ? [h("p", { class: "notice" }, `The file has ${sd.length} designs; one job may ask for at most ${maxN}, so ${maxN} are set.`)] : []),
        ...(consecutive ? [] : [h("p", { class: "notice" }, `The seeds of the file (${sd.join(", ")}) are not consecutive; the form can only give consecutive seeds, so ${st.n} designs from seed ${st.firstSeed} are set.`)]),
        ...(differs.length ? [h("p", { class: "notice" }, `This installation uses another ${differs.map((k) => k === "design_model" ? "design model version" : "checkpoint").join(" and ")} than the one that made the design (file: ${differs.map((k) => v[k]).join("; ")}; here: ${differs.map((k) => now[k]).join("; ")}), so the new designs can differ.`)] : []));
    } catch (e) {
      loadMsg.replaceChildren(h("p", { class: "error", role: "alert" }, e.message));
    }
  });

  function renderChains() {
    if (!st.info) { chainsBox.replaceChildren(); return; }
    chainsBox.replaceChildren(
      h("p", {}, "Tick the chain or chains of your file that are the target. The residue range uses the numbers in your file; you may give a part of a chain."),
      h("table", { class: "designs small" },
        h("thead", {}, h("tr", {}, ...["Target", "Chain", "Residues in the file", "From – to in the file", "Residues to give the model"].map((t) => h("th", { scope: "col" }, t)))),
        h("tbody", {}, ...st.info.chains.map((c) => {
          const cb = h("input", { type: "checkbox", "aria-label": `use chain ${c.chain} as target`, ...(st.use[c.chain] ? { checked: true } : {}) });
          const rng = h("input", { type: "text", size: 12, value: st.range[c.chain] || `${c.first}-${c.last}`, "aria-label": `residue range of chain ${c.chain}`, ...(st.use[c.chain] ? {} : { disabled: true }) });
          cb.addEventListener("change", () => { st.use[c.chain] = cb.checked; st.range[c.chain] = st.range[c.chain] || `${c.first}-${c.last}`; rng.disabled = !cb.checked; st.atoms = null; refreshAll(); });
          rng.addEventListener("input", () => { st.range[c.chain] = rng.value; st.atoms = null; refreshAll(); });
          return h("tr", {}, h("td", {}, cb), h("td", {}, c.chain),
            h("td", { class: "num" }, (c.standard_residues === c.residues ? String(c.residues) : `${c.residues} (${c.standard_residues} standard amino acids)`)
              + (c.breaks && c.breaks.length ? `; ${c.breaks.length} break${c.breaks.length === 1 ? "" : "s"} (residues missing from the file)` : "")), h("td", {}, `${c.first} – ${c.last}`), h("td", {}, rng));
        }))));
  }

  function renderStrips() {
    stripsBox.replaceChildren();
    if (!st.info) return;
    const hot = new Set((st.atoms ? st.atoms.residues : []).map((r) => `${r.chain}:${r.label}`));
    for (const c of chainsUsed()) {
      const bad = !rangeOk(st.range[c.chain] || "");
      const [from, to] = (!bad && ends(st.range[c.chain])) || [c.first, c.last];
      const i = c.labels.indexOf(from), j = c.labels.indexOf(to);
      const lo = i >= 0 && j >= i ? i : 0, hi = i >= 0 && j >= i ? j : c.labels.length - 1;
      const rows = c.labels.slice(lo, hi + 1).map((l, k) => [c.chain, l, c.sequence[lo + k]]);
      const { breaks, stretches } = bad ? { breaks: [], stretches: [] } : continuity(c, st.range[c.chain]);
      if (breaks.length) {
        // residues that are missing from the file: the design model refuses a chain with an impossible bond, so each continuous segment is given to it as a chain of its own
        const only = (s) => { st.range[c.chain] = s.includes("-") ? s : `${s}-${s}`; st.atoms = null; renderChains(); refreshAll(); };
        stripsBox.append(h("div", { class: "callout segments-note", role: "note" },
          h("p", {}, `Chain ${c.chain} has ${breaks.length} break${breaks.length === 1 ? "" : "s"} in the residues you chose: residues are missing from the file between ${breakText(breaks)} (the C atom of one residue is more than 2 Å from the N atom of the next one; a peptide bond is 1.3 Å). `
            + `The ${stretches.length} continuous segments are given to the design model as separate chains, kept in the arrangement they have in your file: ${stretches.join(", ")}.`),
          h("p", {}, "To use only one segment, press its button or type its range above: ", ...stretches.flatMap((s) => [h("button", { type: "button", class: "small", onclick: () => only(s) }, `only ${s}`), " "]))));
      }
      stripsBox.append(sequenceStrip(c.chain, rows, { mark: (resi) => (hot.has(`${c.chain}:${resi}`) ? "hot" : ""), title: (r) => [h("strong", {}, `${r[0]}${r[1]} ${r[2]}`), ...(hot.has(`${r[0]}:${r[1]}`) ? [h("br"), "hotspot residue"] : [])] }));
    }
    if (chainsUsed().length) stripsBox.prepend(h("p", { class: "muted" }, "The residues you give the model, one line per chain, in groups of ten with the number of the first residue of each group (numbers as in your file). Hotspot residues are underlined and blue."));
  }

  function renderViewer() {
    if (!st.info) return;
    const target = chainsUsed().filter((c) => ends(st.range[c.chain] || "")).map((c) => {
      const [a, b] = ends(st.range[c.chain]);
      return { chain: c.chain, from: number(a), to: number(b) };
    });
    const hotspots = (st.atoms ? st.atoms.residues : []).map((r) => ({ chain: r.chain, resi: number(r.label) }));
    viewer.show(st.text, st.format, { target, hotspots });
  }

  // ------------------------------------------------ step 2: the hotspot
  const hotInput = h("textarea", { rows: 2, id: "hotspot-residues", placeholder: "for example 76, 77, 79 or A:56, B:20 (leave empty to give no hotspot)", "aria-label": "hotspot residues" });
  hotInput.addEventListener("input", () => { st.hotText = hotInput.value; st.atoms = null; st.manual = new Map(); scheduleAtoms(); renderSummary(); });
  const ruleSel = h("select", { id: "hotspot-rule", "aria-label": "rule that chooses the hotspot atoms" },
    ...rules.rules.map((r) => h("option", { value: r.id, ...(r.id === st.rule ? { selected: true } : {}) }, r.label)));
  const seedInput = h("input", { type: "text", size: 6, value: st.seed, "aria-label": "seed of the random rule" });
  const seedLabel = h("label", { hidden: true }, " seed: ", seedInput);
  ruleSel.addEventListener("change", () => { st.rule = ruleSel.value; st.manual = new Map(); seedLabel.hidden = st.rule !== "exposed_random3"; ruleText.textContent = rules.rules.find((r) => r.id === st.rule).text; scheduleAtoms(); });
  seedInput.addEventListener("input", () => { st.seed = seedInput.value; st.manual = new Map(); scheduleAtoms(); });
  const ruleText = h("p", { class: "muted" }, rules.rules.find((r) => r.id === st.rule).text);

  let timer = null, askToken = 0;
  function scheduleAtoms() {
    clearTimeout(timer);
    timer = setTimeout(askAtoms, 400);
  }
  async function askAtoms() {
    const my = ++askToken;
    st.atomsError = "";
    if (!st.info || !chainsUsed().length || targetProblems().length || !st.hotText.trim()) { st.atoms = null; renderHotspot(); refreshAll(true); return; }
    try {
      const residues = parseResidues(st.hotText, chainsUsed().map((c) => c.chain)).map(([c, r]) => `${c}:${r}`);
      const a = await backend.hotspotAtoms(st.file, { targets: targets(), residues, rule: st.rule, seed: st.seed });
      if (my !== askToken) return;
      st.atoms = a;
    } catch (e) {
      if (my !== askToken) return;
      st.atoms = null; st.atomsError = e.message;
    }
    renderHotspot(); refreshAll(true);
  }

  function renderHotspot() {
    if (st.atomsError) { hotspotOut.replaceChildren(h("p", { class: "error", role: "alert" }, st.atomsError)); return; }
    if (!st.atoms) {
      hotspotOut.replaceChildren(h("p", { class: "muted" }, !st.hotText.trim() ? "No hotspot: the model is not told where the binder should bind, and it chooses the site itself."
        : "Choose a structure and target residues first (step 1); the atoms appear here."));
      return;
    }
    const cas = st.atoms.residues.map((r) => r.ca);
    let spread = 0;
    for (const p of cas) for (const q of cas) spread = Math.max(spread, Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]));
    const nAtoms = hotspotArgs().reduce((a, s) => a + s.split(":")[2].split(",").length, 0);
    hotspotOut.replaceChildren(
      h("p", {}, `The solvent-accessible surface area (SASA), measured in Å², is shown next to the atom names for each hotspot residue (probe ${st.atoms.probe} Å, calculated on your target residues alone, chain by chain). Atoms with a SASA of at least ${st.atoms.threshold} Å² are shown in bold: the rule picks among those. `
        + "Tick or untick any atom: what is ticked is exactly what the model is told."),
      ...st.atoms.residues.map((r) => {
        const key = `${r.chain}:${r.label}`;
        const set = new Set(ticked(r));
        return h("fieldset", { class: "atoms" }, h("legend", {}, `${r.name.charAt(0)}${r.name.slice(1).toLowerCase()} ${r.label}, chain ${r.chain}: ${r.n_exposed} of ${r.atoms.length} atoms exposed${st.manual.has(key) ? " (edited by hand)" : ""}`),
          ...(r.side_chain_in_file < r.side_chain_expected ? [h("p", { class: "muted", role: "note" }, `The side chain is incomplete in the file (${r.side_chain_in_file} of ${r.side_chain_expected} atoms): only the atoms that are in the file are listed, and the surface area is computed from them.`)] : []),
          ...r.atoms.map((a) => {
            const cb = h("input", { type: "checkbox", ...(set.has(a.name) ? { checked: true } : {}) });
            cb.addEventListener("change", () => {
              const now = new Set(ticked(r));
              cb.checked ? now.add(a.name) : now.delete(a.name);
              st.manual.set(key, now);
              renderHotspot(); refreshAll(true);
            });
            return h("label", { class: "check atom" + (a.exposed ? " exposed" : "") }, cb, " ", h("span", { class: a.exposed ? "strong" : "muted" }, a.name), " ", h("span", { class: "muted", title: "solvent-accessible surface area (SASA) of this atom, in square ångström (Å²)" }, fmt(a.sasa, 1)));
          }));
      }),
      h("ul", {}, h("li", {}, `${st.atoms.residues.length} residue${st.atoms.residues.length === 1 ? "" : "s"}, ${nAtoms} atoms flagged`),
        ...(st.atoms.residues.length > 1 ? [h("li", {}, `largest distance between the C-alpha atoms of the hotspot residues: ${fmt(spread, 1)} Å`)] : []),
        ...(st.atoms.residues.some((r) => !ticked(r).length) ? [h("li", {}, "a residue with no atom ticked is left out of the hotspot")] : [])),
      h("p", { class: "muted" }, "These are facts about your choice, not advice: nothing here says whether the hotspot is a good one."));
  }

  // ------------------------------------------------ steps 3 to 5
  const field = (key, props = {}) => {
    const inp = h("input", { type: "text", value: st[key], ...props });
    inp.addEventListener("input", () => { st[key] = inp.value; renderSummary(); });
    if (props.type === "number") inp.addEventListener("change", () => {   // typed or stepped: kept inside the limits
      const v = Math.round(+inp.value);
      inp.value = st[key] = String(Number.isFinite(v) ? Math.min(+props.max, Math.max(+props.min, v)) : props.min);
      renderSummary();
    });
    fieldInputs[key] = inp;
    return inp;
  };
  const rationale = h("textarea", { rows: 3, placeholder: "Why this target, this hotspot, these settings? (optional; stored with the job)" });
  rationale.addEventListener("input", () => { st.rationale = rationale.value; });
  const measured = h("div");
  const measuredDetails = h("details", { class: "card" }, h("summary", {}, "Measured times and memory of the pre-computed demo jobs"), measured);
  let measuredLoaded = false;
  measuredDetails.addEventListener("toggle", async () => {
    if (!measuredDetails.open || measuredLoaded) return;
    measuredLoaded = true;
    measured.replaceChildren(h("p", { class: "muted" }, "Reading the demo jobs…"));
    try {
      const idx = await backend.index();
      const rows = [];
      for (const ref of idx.jobs.filter((j) => j.source === "demo" && j.variant === "recipe")) {
        const job = await backend.job(ref.id), ds = await backend.designs(job);
        const range = (f) => { const v = ds.map(f); return `${fmt(Math.min(...v), 0)}–${fmt(Math.max(...v), 0)}`; };
        rows.push(h("tr", {}, h("td", {}, (idx.targets.find((t) => t.id === ref.target) || {}).title || ref.target), h("td", { class: "num" }, String(job.inputs.target_chains.reduce((a, c) => a + c.residues, 0))),
          h("td", { class: "num" }, String(ds.length)), h("td", { class: "num" }, range((d) => d.generation.total_tokens)), h("td", { class: "num" }, range((d) => d.generation.wall_s)), h("td", { class: "num" }, range((d) => d.generation.gpu_peak_MiB))));
      }
      measured.replaceChildren(h("p", {}, "Measured on the 8 GB GPU of the computer used for the pilot (one design at a time, 32-bit precision). Each row is one target; the ranges are over its designs. The time of the check by the Biohub service comes on top."),
        h("table", { class: "designs small" }, h("thead", {}, h("tr", {}, ...["Target", "Target residues", "Designs", "Tokens (target + binder)", "Generation time (s)", "Peak GPU memory (MiB)"].map((t) => h("th", { scope: "col" }, t)))), h("tbody", {}, ...rows)),
        h("p", { class: "muted" }, "Limits of the computer (largest target, longest binder) are not enforced by this page yet; a job that does not fit stops with an error that is shown on its page."));
    } catch (e) { measured.replaceChildren(h("p", { class: "error", role: "alert" }, e.message)); }
  });

  // ------------------------------------------------ the recipe (right) and the review (step 6)
  function renderSummary() {
    const L = lengthRange(st.length), S = seeds(), hs = hotspotArgs();
    const ahead = (status.worker.running ? 1 : 0) + status.worker.queued.length;
    summary.replaceChildren(h("details", { class: "card recipe", open: true }, h("summary", {}, "Recipe card: what will be done"),
      h("dl", {},
        ...(st.basedOn ? rowOf("Started from", `the design file of ${st.basedOn}`) : []),
        ...rowOf("Structure file", st.info ? `${st.info.file} (sha256 ${st.info.sha256.slice(0, 12)}…)` : "not chosen yet"),
        ...rowOf("Target", chainsUsed().length ? chainsUsed().map((c) => {
          const base = `chain ${c.chain}, residues ${st.range[c.chain].trim()}`, st2 = rangeOk(st.range[c.chain] || "") ? continuity(c, st.range[c.chain]).stretches : [];
          return st2.length > 1 ? `${base}, given to the model as ${st2.length} separate chains (${st2.join(", ")}) because residues are missing between them` : base;
        }).join("; ") : "not chosen yet"),
        ...rowOf("Hotspot", hs.length ? hs.map((x) => x.replace(/^(.+?):(.+?):/, "$1 $2: ")).join("; ") : "none given (the model is not told where the binder should bind)"),
        ...rowOf("Binder length", L ? `${L} residues (one value drawn at random for each design; the model is not told the range)` : "not valid yet"),
        ...rowOf("Designs", S ? `${S.length} (seeds ${S.length > 6 ? `${S[0]} to ${S[S.length - 1]}` : S.join(", ")}), one design per seed` : "not valid yet"),
        ...rowOf("How the target is given", `${status.recipe.label}. ${status.recipe.atoms_given}; ${status.recipe.coordinates}`),
        ...rowOf("Settings", `${status.settings.sampling_steps} sampling steps, ${status.settings.precision}, ${status.settings.recycling}, batch size ${status.settings.batch_size}`),
        ...rowOf("Design model", status.versions.design_model),
        ...rowOf("Validator", `ESMFold2-Fast (${status.fold_model}) through the Biohub API`),
        ...(app.hosted
          ? rowOf("Where the data go", "The structure file you give and the designed structures are kept on the server of this app (a Hugging Face Space), on a disk that Hugging Face erases when the Space goes to sleep, restarts or is rebuilt. Download a finished job as a zip file to keep it. The sequences of the target and of each designed binder go to the Biohub API for the check.")
          : rowOf("What leaves this computer", "The sequences of the target and of each designed binder, to the Biohub API for the check. The structure file and the designed structures stay here.")),
        ...rowOf("Waiting time", ahead ? `${ahead} job${ahead === 1 ? " is" : "s are"} running or waiting; this job starts after them (one design at a time).` : "Nothing is running or waiting; the job starts at once."))));
    renderSubmit();
  }

  let submitting = false;
  function renderSubmit() {
    const p = problems();
    const go = h("button", { type: "button", class: "button primary", id: "start-job", ...(p.length || submitting ? { disabled: true } : {}) }, submitting ? "Starting…" : "Start the job");
    const err = h("div");
    go.addEventListener("click", async () => {
      submitting = true; renderSubmit();
      try {
        const r = await backend.createJob(st.file, { targets: targets(), binderLength: lengthRange(st.length), seeds: seeds(), hotspots: hotspotArgs(), title: st.title.trim(), rationale: st.rationale.trim(), basedOn: st.basedOn });
        location.hash = `#/job/${r.id}`;
      } catch (e) {
        submitting = false; renderSubmit();
        submitBox.append(h("p", { class: "error", role: "alert" }, e.message));
      }
    });
    submitBox.replaceChildren(
      ...(p.length ? [h("p", { class: "notice" }, "Before the job can start: " + p.join("; ") + ".")] : []),
      h("p", {}, go, " ", h("span", { class: "muted" }, "The job is put in the queue; its page shows the state and the designs as soon as they are checked.")), err);
  }

  function refreshAll(skipChains) {
    renderStrips(); renderViewer(); renderSummary();
    if (!skipChains) scheduleAtoms();
  }

  const titleInput = h("input", { type: "text", size: 40, placeholder: "optional name for the job" });
  titleInput.addEventListener("input", () => { st.title = titleInput.value; });

  const steps = h("div", { class: "steps" },
    h("section", { class: "step" }, h("h2", {}, "Start from a design file (optional)"),
      h("p", {}, "A design file downloaded from this app (mmCIF) holds the whole request and the target file that were used. Load one to fill all the steps below with it, then change what you want, or leave it as it is to repeat the design."),
      h("p", { id: "design-file-note", class: "muted" }, `Only the record inside the file is read, by ${app.hosted ? "the server of this app" : "the service on this computer"}. To use a structure file of your own instead, skip this and go to step 1.`),
      h("p", {}, h("label", { for: "design-file" }, "Design file: "), designInput), loadMsg),
    h("section", { class: "step" }, h("h2", {}, "1. Target"),
      h("p", {}, "The target is the protein you want a binder for. Give its structure as an mmCIF file (.cif), for example the mmCIF file of an entry of the Protein Data Bank or of a model of the AlphaFold Database."),
      h("p", { id: "upload-note", class: "muted" }, (app.hosted ? "The file is sent to the server of this app and kept on its disk. " : "The file is sent to the service on this computer only. ") + "It must be an mmCIF file (.cif); a PDB-format file is not read. Only the first model is used."),
      h("p", {}, h("label", { for: "upload" }, "Structure file: "), fileInput), fileMsg, chainsBox, viewer.el, stripsBox),
    h("section", { class: "step" }, h("h2", {}, "2. Hotspot"),
      h("p", {}, "The hotspot tells the model which target atoms the binder should touch. You give residues; a rule chooses which atoms of each residue are flagged, and you can change every atom."),
      h("p", {}, h("label", { for: "hotspot-residues" }, "Hotspot residues, numbers as in your file, for example 76, 77, 79 (add the chain, for example A:56, B:20, when more than one chain is the target): "), hotInput),
      h("p", {}, h("label", { for: "hotspot-rule" }, "Rule for the atoms: "), ruleSel, seedLabel), ruleText, hotspotOut),
    h("section", { class: "step" }, h("h2", {}, "3. Binder length and number of designs"),
      h("p", {}, h("label", {}, "Binder length (a range such as 50-120, or one value such as 80): ", field("length", { size: 10 })), " ", h("label", {}, `Number of designs (1 to ${maxN}): `, field("n", { type: "number", min: 1, max: maxN, step: 1, size: 4 }))),
      h("p", {}, "How the length is used: for each design one whole number is drawn at random from the range before the model runs. The model is never told the range; it receives that many empty positions and fills them. The same seed gives the same length for the same range."),
      measuredDetails),
    h("details", { class: "step" }, h("summary", {}, h("strong", {}, "4. Advanced")),
      h("p", {}, h("label", {}, "First seed: ", field("firstSeed", { size: 8 })), " The designs use consecutive seeds starting here; the same seed with the same inputs gives the same design."),
      h("p", { class: "muted" }, "The service runs one tested configuration (listed in the recipe card); the target is always given as backbone atoms in internal coordinates, with its full sequence and the hotspot atoms."),
      h("p", {}, h("label", {}, "Name of the job: "), titleInput)),
    h("section", { class: "step" }, h("h2", {}, "5. Rationale"), rationale),
    h("section", { class: "step" }, h("h2", {}, "6. Review and start"),
      h("p", {}, `The recipe card shows exactly what will be done and ${app.hosted ? "where the data go" : "what leaves this computer"}.`), submitBox));

  root.replaceChildren(
    h("h1", {}, "New job"),
    h("p", { class: "lead" }, `A job is one target, an optional hotspot, a binder length range and a number of designs. All steps are on this page; the recipe card on the right shows what will be done. The job runs on ${app.hosted ? "the server of this app" : "this computer"}.`),
    ...(status.gpu_visible === false ? [h("p", { class: "notice", role: "alert" }, "This server has no GPU at the moment, so it cannot design binders; the page can be looked at, and a job would be refused. If you run this app, switch the Space to a GPU machine.")] : []),
    ...(!status.biohub_key_set ? [h("p", { class: "notice", role: "alert" }, app.hosted ? "The server does not have the Biohub key, so it would refuse a job (the designs could not be checked). The key has to be added as a secret of the Space, and the Space restarted."
      : "The service does not have the Biohub key, so it would refuse a job (the designs could not be checked). Set the key in the environment and start the service again.")] : []),
    h("div", { class: "new-grid" }, steps, h("aside", { class: "job-side" }, summary)));
  renderSummary();
  renderHotspot();
  root.addEventListener("mounted", () => viewer.mounted());
  return root;
}
