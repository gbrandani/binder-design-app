// Targets, New job and Jobs (Learn and Tutorial are in learn.js). In the demo the New job page only shows the steps and opens a pre-computed job; nothing is computed.
import { h, fmt, parsePdb, residuesOf, caOf } from "./util.js";
import { createViewer } from "./viewer.js";
import { recipeCard, hotspotText, hotspotShort, sequenceStrip } from "./common.js";

const jobIdFor = (index, target, variant) => (index.jobs.find((j) => j.target === target && j.variant === variant) || {}).id;
const VARIANT_NAME = { recipe: "backbone atoms, internal coordinates (the documented default)", absolute: "backbone atoms, absolute coordinates (the input as shipped with the model)" };

// ---------------------------------------------------------------- Targets
export async function targetsPage(app) {
  const index = await app.backend.index();
  const live = !!app.backend.live;
  const targets = index.targets.filter((t) => t.source !== "local"); // a target uploaded for one job belongs to that job, not to this list
  return h("div", {},
    h("h1", {}, "Targets"),
    h("p", { class: "lead" }, live
      ? "A target is the protein you want a binder for. The four below have pre-computed designs (real outputs of earlier runs) to show what a result looks like. To design a binder for your own target, upload its structure on the New job page."
      : "A target is the protein you want a binder for. This demo has four real targets with pre-computed designs. In the full app you can also bring your own target by uploading a structure."),
    h("div", { class: "cards" }, ...targets.map((t) => h("article", { class: "card target" },
      h("h2", {}, t.title),
      h("p", {}, t.text),
      h("p", { class: "muted" }, "Description: " + t.text_status + (t.pdb_ids ? "" : "; structure identifiers and references not yet added") + "."),
      h("dl", {},
        h("dt", {}, "Chains"), h("dd", {}, t.chains.map((c) => `${c.id}: ${c.residues} residues`).join("; ")),
        h("dt", {}, "Hotspot in the pre-computed jobs"), h("dd", {}, `${t.hotspot_atoms} atoms on ${t.hotspots.length} residues (${hotspotShort(t.hotspots)})`),
        h("dt", {}, "Binder length range"), h("dd", {}, `${t.binder_length_range} residues`)),
      h("p", {}, ...(live ? [] : [h("a", { class: "button", href: `#/new?target=${encodeURIComponent(t.id)}` }, "New job with this target"), " "]),
        ...index.jobs.filter((j) => j.target === t.id).flatMap((j) => [h("a", { href: `#/job/${j.id}` }, `Results (${j.variant}, ${j.n_designs} designs)`), " "])))),
      live ? h("article", { class: "card target" }, h("h2", {}, "Bring your own target"), h("p", {}, "Upload a structure file (PDB or mmCIF), choose the chain and the residues, and say where the binder should bind."), h("p", {}, h("a", { class: "button", href: "#/new" }, "New job")))
        : h("article", { class: "card target disabled" }, h("h2", {}, "Bring your own target"), h("p", {}, "Upload a structure file, choose the chain and the hotspot. Not available in the demo."))));
}

// ---------------------------------------------------------------- Jobs
export async function jobsPage(app) {
  const { index } = app;
  return h("div", {},
    h("h1", {}, "Jobs"),
    h("p", { class: "lead" }, "In the full app this page lists your own jobs with their status and place in the queue. In the demo it lists the pre-computed jobs."),
    h("table", { class: "designs" },
      h("thead", {}, h("tr", {}, ...["Job", "Target", "How the target is given", "Designs", "Calls without a design", "Status"].map((t) => h("th", { scope: "col" }, t)))),
      h("tbody", {}, ...index.jobs.map((j) => h("tr", {},
        h("td", {}, h("a", { href: `#/job/${j.id}` }, j.id)), h("td", {}, (index.targets.find((t) => t.id === j.target) || {}).title || j.target),
        h("td", {}, VARIANT_NAME[j.variant] || j.variant), h("td", { class: "num" }, String(j.n_designs)), h("td", { class: "num" }, String(j.n_failed_calls)), h("td", {}, "pre-computed"))))));
}

// ---------------------------------------------------------------- New job
export async function newJobPage(app, query) {
  const { backend, index } = app;
  const st = { target: index.targets.some((t) => t.id === query.get("target")) ? query.get("target") : index.targets[0].id, variant: "recipe", typed: null };
  const root = h("div", { class: "new-job" });
  let token = 0;

  async function render() {
    const my = ++token;
    const t = index.targets.find((x) => x.id === st.target);
    const job = await backend.job(jobIdFor(index, st.target, st.variant));
    const designs = await backend.designs(job);
    const d0 = designs[0];
    const atoms = parsePdb(await backend.designPdb(d0));
    if (my !== token) return;
    if (!st.typed || st.typed.target !== st.target) st.typed = { target: st.target, hotspot: hotspotShort(job.inputs.hotspots), length: job.inputs.binder_length_range, n: String(job.inputs.seeds.length), rationale: (st.typed || {}).rationale || "" };

    // hotspot facts computed here from the design file (the target is identical in every design of a job)
    const tres = residuesOf(atoms.filter((a) => a.chain !== "A"));
    const hres = job.inputs.hotspots.map((x) => tres.find((r) => r.chain === x.chain && r.resi === x.res_id));
    const cas = hres.map(caOf);
    let spread = 0;
    for (const p of cas) for (const q of cas) spread = Math.max(spread, Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]));
    const byChain = new Map();
    for (const x of job.inputs.hotspots) byChain.set(x.chain, [...(byChain.get(x.chain) || []), x.res_id].sort((a, b) => a - b));
    const contiguous = [...byChain.values()].map((ids) => ids.length === 1 ? "a single residue" : ids[ids.length - 1] - ids[0] + 1 === ids.length ? "consecutive residues" : "not consecutive").join("; ");

    const viewer = createViewer(backend, { height: 300, targetOnly: true });
    const tChains = [...new Set(d0.esm.residues.filter((r) => r[0] !== "A").map((r) => r[0]))];
    const hot = new Set(job.inputs.hotspots.map((x) => `${x.chain}:${x.res_id}`));
    const strips = tChains.map((c) => sequenceStrip(c, d0.esm.residues.filter((r) => r[0] === c), { mark: (resi) => (hot.has(`${c}:${resi}`) ? "hot" : ""), title: (r) => [h("strong", {}, `${r[0]}${r[1]} ${r[2]}`), ...(hot.has(`${r[0]}:${r[1]}`) ? [h("br"), "hotspot residue"] : [])] }));

    const field = (key, props = {}) => {
      const inp = h("input", { type: "text", value: st.typed[key], ...props });
      inp.addEventListener("input", () => { st.typed[key] = inp.value; reviewBox.replaceChildren(...review()); });
      return inp;
    };
    const targetSel = h("select", { "aria-label": "target", onchange: (e) => { st.target = e.target.value; st.typed = null; render(); } }, ...index.targets.map((x) => h("option", { value: x.id, ...(x.id === st.target ? { selected: true } : {}) }, x.title)));
    const variantRadios = ["recipe", "absolute"].map((v) => {
      const r = h("input", { type: "radio", name: "variant", value: v, ...(st.variant === v ? { checked: true } : {}) });
      r.addEventListener("change", () => { st.variant = v; render(); });
      return h("label", { class: "check" }, r, " ", VARIANT_NAME[v]);
    });
    const rationale = h("textarea", { rows: 3, placeholder: "Why this target, this hotspot, these settings? (optional here; stored with the job and exported with the results)" }, st.typed.rationale);
    rationale.addEventListener("input", () => { st.typed.rationale = rationale.value; });

    const reviewBox = h("div");
    const review = () => {
      const used = { hotspot: hotspotShort(job.inputs.hotspots), length: job.inputs.binder_length_range, n: String(job.inputs.seeds.length) };
      const same = (a, b) => a.replace(/\s+/g, "") === b.replace(/\s+/g, "");
      const diffs = [["hotspot", "Hotspot"], ["length", "Binder length"], ["n", "Number of designs"]].filter(([k]) => !same(st.typed[k], used[k]));
      return [
        h("dl", { class: "card" },
          h("dt", {}, "Target"), h("dd", {}, t.title), h("dt", {}, "Hotspot"), h("dd", {}, hotspotText(job.inputs.hotspots)),
          h("dt", {}, "Binder length"), h("dd", {}, `${job.inputs.binder_length_range} residues`), h("dt", {}, "Designs"), h("dd", {}, `${job.designs.length} (from ${job.inputs.seeds.length} calls)`),
          h("dt", {}, "Target given as"), h("dd", {}, VARIANT_NAME[st.variant]), h("dt", {}, "Validator"), h("dd", {}, job.versions.validator),
          h("dt", {}, "What leaves your computer"), h("dd", {}, "Demo: nothing. In the full app: the sequences of the target and the binder go to the validation service (the Biohub API); if you switch on the assistant, the text you type goes to its provider."),
          h("dt", {}, "Waiting time"), h("dd", {}, "Demo: none, the results already exist. In the full app: the position in the queue and an estimate from measured times.")),
        ...(diffs.length ? [h("p", { class: "notice" }, "In the demo the fields are not used to compute anything. The pre-computed job differs from what you typed: " + diffs.map(([k, l]) => `${l}: you typed "${st.typed[k]}", the job used "${used[k]}"`).join("; ") + ".")] : []),
        h("p", {}, h("a", { class: "button primary", href: `#/job/${job.id}` }, "Open the pre-computed result")),
      ];
    };
    reviewBox.replaceChildren(...review());

    const timing = h("table", { class: "designs small" },
      h("thead", {}, h("tr", {}, ...["Design", "Binder length", "Tokens (target + binder)", "Time (s)", "Peak GPU memory (MiB)"].map((x) => h("th", { scope: "col" }, x)))),
      h("tbody", {}, ...designs.map((d) => h("tr", {}, h("td", {}, d.id), h("td", { class: "num" }, String(d.metrics.binder_length)), h("td", { class: "num" }, String(d.generation.total_tokens)), h("td", { class: "num" }, String(d.generation.wall_s)), h("td", { class: "num" }, String(d.generation.gpu_peak_MiB))))));

    const steps = h("div", { class: "steps" },
      h("section", { class: "step" }, h("h2", {}, "1. Target"), h("p", {}, h("label", {}, "Target: ", targetSel)), h("p", {}, t.text), h("p", { class: "muted" }, "Description: " + t.text_status + "."), viewer.el,
        h("p", { class: "muted" }, "Below: the sequence of each chain in groups of ten, with the first residue number of each group; hotspot residues are underlined and blue."), ...strips),
      h("section", { class: "step" }, h("h2", {}, "2. Hotspot"),
        h("p", {}, "The hotspot tells the model which target atoms the binder should touch. Type residues as chain and number (demo: not used)."),
        h("p", {}, h("label", {}, "Hotspot residues: ", field("hotspot"))),
        h("ul", {}, h("li", {}, `${hres.length} residues, ${job.inputs.hotspot_atoms} atoms given (in the pre-computed jobs, hotspots are specific atoms of these residues)`), h("li", {}, `${contiguous}`),
          h("li", {}, `largest distance between hotspot residues (C-alpha atoms): ${fmt(spread, 1)} Å`),
          h("li", { class: "muted" }, "Not yet computed here: burial of the residues, distance to the chain ends.")),
        h("p", { class: "muted" }, "These are facts about your choice, not advice: nothing here says whether the hotspot is a good one.")),
      h("section", { class: "step" }, h("h2", {}, "3. Binder length and number of designs"),
        h("p", {}, h("label", {}, "Binder length (a range such as 50-120, or one value as 80-80): ", field("length")), " ", h("label", {}, "Number of designs: ", field("n", { size: 3 }))),
        h("p", {}, "How the length is used: for each design one whole number is drawn at random from the range before the model runs. The model is never told the range; it receives that many empty positions and fills them. The same seed gives the same length for the same range."),
        h("p", {}, `Measured in the pilot on one 8 GB GPU for this target (${t.chains.reduce((a, c) => a + c.residues, 0)} target residues):`), timing,
        ...(job.failed_calls.length ? [h("p", {}, `${job.failed_calls.length} of ${job.inputs.seeds.length} calls ran out of GPU memory and gave no design (seeds ${job.failed_calls.map((f) => f.seed).join(", ")}).`)] : [])),
      h("details", { class: "step" }, h("summary", {}, h("strong", {}, "4. Advanced")),
        h("p", {}, "How the target is given to the model:"), ...variantRadios,
        h("p", { class: "muted" }, "Only options that were tested are offered. The two options use the same target atoms; they differ in whether the target stays in the frame of the input file."),
        h("dl", { class: "card" }, ...Object.entries({ "Sampling steps": job.settings.sampling_steps, Precision: job.settings.precision, "Recycling": job.settings.recycling, "Batch size": job.settings.batch_size, Preset: job.settings.preset }).flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, String(v))]))),
      h("section", { class: "step" }, h("h2", {}, "5. Rationale"), rationale),
      h("section", { class: "step" }, h("h2", {}, "6. Review"), reviewBox));

    root.replaceChildren(
      h("h1", {}, "New job"),
      h("p", { class: "lead" }, "A job is one target, one hotspot, a binder length range and a number of designs. All steps are on this page; the recipe card on the right shows what will be done. In this demo nothing is computed: the button at the end opens a pre-computed job."),
      h("div", { class: "new-grid" }, steps, h("aside", { class: "job-side" }, recipeCard(job))));
    viewer.show(job, d0).catch((e) => root.append(h("p", { class: "error", role: "alert" }, e.message)));
  }
  root.addEventListener("mounted", render);
  return root;
}
