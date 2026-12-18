// The Results screen of one job (table, plots, 3D viewer, shortlist) and the page of one design.
// Nothing here ranks, scores or labels a design: values are shown with their explanations, in the order of the job file unless the reader sorts.
import { h, fmt, rampHex, RAMP } from "./util.js";
import { scatter, strips, showTip, hideTip } from "./plots.js";
import { createViewer } from "./viewer.js";
import { liveJobPage, stoppedNotice, failedCallsBlock, jobDownloads, runCard, WORKING } from "./live.js";
import { DEFAULT_COLUMNS, SOURCE_NAME, fmtMetric, metricLabel, withMetricTip, recipeCard, sequenceStrip, hotspotText, fileLabel, fileRange, referenceSection, referenceCell } from "./common.js";

const storeKey = (jobId) => `binder-design-demo:shortlist:${jobId}`;
function loadShortlist(jobId) {
  try { return new Map(Object.entries(JSON.parse(localStorage.getItem(storeKey(jobId)) || "{}"))); } catch { return new Map(); }
}
function saveShortlist(jobId, map) { localStorage.setItem(storeKey(jobId), JSON.stringify(Object.fromEntries(map))); }

function download(name, text) {
  const a = h("a", { href: URL.createObjectURL(new Blob([text], { type: "text/plain" })), download: name });
  document.body.append(a); a.click(); a.remove();
}
const fasta = (job, d) =>
  `>${job.id}|${d.id}|binder|${d.sequence.binder.length} residues\n${d.sequence.binder}\n` +
  Object.entries(d.sequence.target_chains).map(([c, q]) => `>${job.id}|${d.id}|target_chain_${c}|${q.length} residues\n${q}\n`).join("");

// ---------------------------------------------------------------- job page
export async function jobPage(app, jobId) {
  const { backend, dict } = app;
  let job = await backend.job(jobId);
  // A job of this computer that has no design yet (waiting, running its first call, or stopped before it had one) has its own page (live.js). As soon as there is a design
  // the results page is used, also while the job is running: it takes the designs that are finished later (see "live" below). A job that stopped with designs shows them below its message.
  const local = job.kind === "local";
  if (local && !job.designs.length) return liveJobPage(app, job);
  const designs = await backend.designs(job);
  const byId = new Map(designs.map((d) => [d.id, d]));
  const short = loadShortlist(jobId);
  // The order of the table is the order in which the designs were made (number 1 to n, as they arrive). The app does not rank: any other order is the reader's own choice (a click on a metric).
  const st = { active: designs.length ? designs[0].id : null, sort: { key: "order", dir: 1 }, cols: [...DEFAULT_COLUMNS], x: "binder_length", y: "ipae_mean" };
  const order = (d) => designs.indexOf(d) + 1;
  const viewer = createViewer(backend);
  const tableBox = h("div", { class: "table-wrap" }), plotBox = h("div"), shortBox = h("div"), infoBox = h("div", { class: "card" });
  const plotCtx = () => ({ designs, dict: dict.byId, active: st.active, shortlist: new Set(short.keys()), onSelect: select });

  function select(id) {
    st.active = id;
    renderTable(); renderPlots(); renderInfo();
    viewer.show(job, byId.get(id)).catch(showError);
  }
  function showError(e) { infoBox.append(h("p", { class: "error", role: "alert" }, "Could not show this design: " + e.message)); }

  function renderTable() {
    const val = (d, k) => (k === "order" ? order(d) : k === "design" ? d.seed : d.metrics[k]);
    const rows = [...designs].sort((a, b) => {
      const x = val(a, st.sort.key), y = val(b, st.sort.key);
      return x == null ? 1 : y == null ? -1 : (x - y) * st.sort.dir;
    });
    const sortBtn = (key, text, m) => {
      const on = st.sort.key === key;
      const b = h("button", { type: "button", class: "th-btn", onclick: () => { st.sort = { key, dir: on ? -st.sort.dir : 1 }; renderTable(); } }, text, h("span", { class: "arrow", "aria-hidden": "true" }, on ? (st.sort.dir > 0 ? " ▲" : " ▼") : ""));
      if (m) withMetricTip(b, m);
      return h("th", { scope: "col", "aria-sort": on ? (st.sort.dir > 0 ? "ascending" : "descending") : "none" }, b);
    };
    const table = h("table", { class: "designs" },
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Shortlist"), sortBtn("order", "No."), sortBtn("design", "Design"), ...st.cols.map((c) => sortBtn(c, metricLabel(dict.byId.get(c)), dict.byId.get(c))))),
      h("tbody", {}, ...rows.map((d) => {
        const cb = h("input", { type: "checkbox", "aria-label": `shortlist ${d.id}`, ...(short.has(d.id) ? { checked: true } : {}) });
        cb.addEventListener("click", (e) => e.stopPropagation());
        cb.addEventListener("change", () => { cb.checked ? short.set(d.id, short.get(d.id) || "") : short.delete(d.id); saveShortlist(jobId, short); renderTable(); renderPlots(); renderShort(); });
        const tr = h("tr", { class: d.id === st.active ? "active" : "", "aria-selected": d.id === st.active ? "true" : "false", "data-design": d.id, onclick: () => select(d.id) },
          h("td", {}, cb), h("td", { class: "num" }, String(order(d))), h("td", {}, h("button", { type: "button", class: "link", onclick: (e) => { e.stopPropagation(); select(d.id); } }, d.id)),
          ...st.cols.map((c) => h("td", { class: "num" }, fmtMetric(dict.byId.get(c), d.metrics[c]))));
        return tr;
      })));
    tableBox.replaceChildren(table);
  }

  function renderPlots() {
    const ctx = plotCtx();
    const options = (sel) => dict.list.map((m) => h("option", { value: m.id, ...(m.id === sel ? { selected: true } : {}) }, metricLabel(m)));
    const sx = h("select", { "aria-label": "horizontal axis", onchange: (e) => { st.x = e.target.value; renderPlots(); } }, ...options(st.x));
    const sy = h("select", { "aria-label": "vertical axis", onchange: (e) => { st.y = e.target.value; renderPlots(); } }, ...options(st.y));
    plotBox.replaceChildren(
      h("h3", {}, "Two metrics against each other"),
      h("p", { class: "controls" }, h("label", {}, "horizontal: ", sx), " ", h("label", {}, "vertical: ", sy)),
      scatter(ctx, st.x, st.y),
      h("h3", {}, "Every metric of the table: one dot per design"),
      strips(ctx, st.cols),
      h("p", { class: "muted" }, "Each dot is one design. Blue: design; orange: the selected design; dark ring: on your shortlist. Sideways or up-down position inside a row carries no value. Hover or focus a dot to read it."));
  }

  function renderInfo() {
    const d = byId.get(st.active);
    infoBox.replaceChildren(
      h("h3", {}, `Selected: ${d.id}`),
      h("p", {}, `Binder length ${d.metrics.binder_length}; mean interface PAE ${fmtMetric(dict.byId.get("ipae_mean"), d.metrics.ipae_mean)} Å; binder placement RMSD ${fmtMetric(dict.byId.get("binder_placement_rmsd"), d.metrics.binder_placement_rmsd)} Å.`),
      h("p", {}, h("a", { href: `#/job/${job.id}/${d.id}` }, "Open the page of this design (sequence, PAE matrix, all metrics, downloads)")));
  }

  const shortItems = () => designs.filter((d) => short.has(d.id)).map((d) => [d.id, short.get(d.id)]);   // in the order of the table's numbers, not of the ticking
  function renderShort() {
    const items = shortItems();
    shortBox.replaceChildren(
      h("h3", {}, "Your shortlist"),
      items.length ? h("div", {}, ...items.map(([id, why]) => {
        const ta = h("textarea", { rows: 2, "aria-label": `why ${id}`, placeholder: "Why this design? (optional; kept in this browser only)" }, why);
        ta.addEventListener("input", () => { short.set(id, ta.value); saveShortlist(jobId, short); });
        return h("div", { class: "short-item" }, h("strong", {}, id), " ", h("button", { type: "button", class: "small", onclick: () => { short.delete(id); saveShortlist(jobId, short); renderTable(); renderPlots(); renderShort(); } }, "remove"), ta);
      }), h("p", {}, h("button", { type: "button", onclick: () => download(`shortlist_${job.id}.txt`, summaryText()) }, "Download the summary (text)")))
        : h("p", { class: "muted" }, "Tick the box in the first column of the table to add a design. The shortlist and your reasons stay in this browser; nothing is sent anywhere."));
  }
  function summaryText() {
    const items = shortItems();
    const working = WORKING.includes(job.status);
    const lines = [`Shortlist from the job ${job.id}`, job.title, `Validator: ${job.versions.validator}`,
      `${designs.length} designs in the job${working ? ` so far (the job was still running: ${job.inputs.seeds.length - designs.length - job.failed_calls.length} call(s) not finished)` : ""}; none removed. Order below = the order in which the designs were made (no ranking).`, ""];
    for (const [id, why] of items) {
      const d = byId.get(id);
      lines.push(`Design ${id} (number ${order(d)}, seed ${d.seed})`, `Reason given: ${why || "(none)"}`);
      for (const m of dict.list) lines.push(`  ${metricLabel(m)}: ${fmtMetric(m, d.metrics[m.id])}`);
      lines.push("  Binder sequence: " + d.sequence.binder, "");
    }
    return lines.join("\n");
  }

  // column chooser
  const chooser = h("details", { class: "card columns" }, h("summary", {}, "Choose the columns of the table"),
    ...["esmfold2", "design"].map((src) => h("fieldset", {}, h("legend", {}, "From " + SOURCE_NAME[src]),
      ...dict.list.filter((m) => m.source === src).map((m) => {
        const cb = h("input", { type: "checkbox", ...(st.cols.includes(m.id) ? { checked: true } : {}) });
        cb.addEventListener("change", () => {
          st.cols = dict.list.map((x) => x.id).filter((id) => (id === m.id ? cb.checked : st.cols.includes(id)));
          if (!st.cols.includes(st.sort.key) && st.sort.key !== "design" && st.sort.key !== "order") st.sort = { key: "order", dir: 1 };
          renderTable(); renderPlots();
        });
        return withMetricTip(h("label", { class: "check" }, cb, " ", metricLabel(m)), m);
      }))));

  // The parts of the page that depend on the state of the job: they are drawn again when the job changes (a design arrives, the job ends or is stopped).
  const topBox = h("div"), leadBox = h("div"), failedBox = h("div");
  const running = () => local && WORKING.includes(job.status);
  const run = running() ? runCard(app, () => job, { hasTable: true, after: async () => { await refresh(); } }) : null;
  function drawTop() {
    if (running()) { if (!topBox.contains(run.el)) topBox.replaceChildren(run.el); run.update(shownNow()); }
    else topBox.replaceChildren(...(local && job.status !== "done" ? [stoppedNotice(app, job)] : []), ...(local && job.status === "done" ? [jobDownloads(app, job)] : []));
    const n = designs.length, m = job.inputs.seeds.length;
    leadBox.replaceChildren(h("p", { class: "lead" },
      `${n} design${n === 1 ? "" : "s"}${running() ? ` so far (of ${m} call${m === 1 ? "" : "s"})` : ""}. The table lists them in the order in which they were made (No. 1 to ${n}); the app does not rank them, mark them good or bad or leave any out. `
      + "Click a metric name to sort by it yourself; hover or focus it to read what it measures and where it can mislead."));
    failedBox.replaceChildren(...(job.failed_calls.length
      ? [h("div", { class: "card" }, failedCallsBlock(app, job, { heading: `${job.failed_calls.length} of ${job.inputs.seeds.length} calls produced no design` }),
          h("p", { class: "muted" }, "These are shown, not hidden: a call that ran out of memory gives no structure to evaluate."))]
      : []));
  }

  const refBox = referenceSection(app);
  const root = h("div", { class: "job-page" },
    h("p", { class: "crumbs" }, h("a", { href: "#/jobs" }, "Jobs"), " › ", job.id),
    h("h1", {}, job.title),
    topBox, leadBox,
    h("div", { class: "job-grid" },
      h("div", { class: "job-main" }, recipeCard(job, { open: false }), h("h2", {}, "Designs"), chooser, tableBox, failedBox, ...(refBox ? [refBox] : []), h("h2", {}, "Plots"), plotBox, shortBox),
      h("aside", { class: "job-side" }, h("h2", {}, "3D view"), viewer.el, infoBox)));

  // ---- live: while the job runs the page asks the service again every few seconds and adds the designs that are finished. Nothing else changes: the sort, the columns, the selected
  // design, the shortlist and the open parts of the page stay as they are, and a new design never takes the selection.
  let now = job.server_time, received = performance.now(), timer = null, tick = null;
  const shownNow = () => new Date(Date.parse(now) + (performance.now() - received)).toISOString();
  const announce = h("p", { class: "visually-hidden", role: "status", "aria-live": "polite" });
  root.append(announce);
  const stopPolling = () => { clearInterval(timer); clearInterval(tick); timer = tick = null; };
  let plotsStale = false;
  plotBox.addEventListener("focusout", () => { if (plotsStale) setTimeout(() => { if (!plotBox.contains(document.activeElement)) { plotsStale = false; renderPlots(); } }, 0); });
  let chain = Promise.resolve();
  const refresh = () => (chain = chain.then(refreshOnce));   // one at a time: the timer and the stop button must not both add the same design
  async function refreshOnce() {
    let j;
    try { j = await backend.job(jobId); } catch (e) { return; }   // keep what is shown; the next try may work
    const known = new Set(designs.map((d) => d.id));
    const fresh = j.designs.filter((d) => !known.has(d.id));
    job = j; now = j.server_time; received = performance.now();   // before the files are read, so that backend.design finds the new entries
    const added = [];
    for (const e of fresh) {
      try { const d = await backend.design(job, e.id); designs.push(d); byId.set(d.id, d); added.push(d.id); } catch (err) { /* its files are not readable yet: it is listed at the next try */ job = { ...job, designs: job.designs.filter((x) => x.id !== e.id) }; }
    }
    if (added.length) {
      renderTable(); renderShort();
      if (plotBox.contains(document.activeElement)) plotsStale = true; else renderPlots();   // do not close a menu the reader has open
      announce.textContent = `${added.length === 1 ? "Design" : "Designs"} ${added.join(", ")} added: ${designs.length} so far.`;
    }
    drawTop();
    if (!running()) { stopPolling(); renderShort(); }
  }
  if (running()) {
    timer = setInterval(() => { if (!root.isConnected) stopPolling(); else refresh(); }, 3000);
    tick = setInterval(() => { if (root.isConnected && running()) run.update(shownNow()); }, 1000);
  }
  drawTop();
  renderTable(); renderPlots(); renderInfo(); renderShort();
  root.addEventListener("mounted", () => { if (st.active) viewer.show(job, byId.get(st.active)).catch(showError); });
  return root;
}

// ---------------------------------------------------------------- design page
export async function designPage(app, jobId, did) {
  const { backend, dict } = app;
  const job = await backend.job(jobId);
  const d = await backend.design(job, did);
  const pae = await backend.pae(d);
  const viewer = createViewer(backend, { height: 420 });
  const hot = new Set(job.inputs.hotspots.map((x) => `${x.chain}:${x.res_id}`));
  const res = d.esm.residues, pl = d.esm.plddt;
  const shade = (i) => { const v = pl[i]; return { bg: rampHex(v, 0.5, 1), fg: v > 0.8 ? "#ffffff" : "#191919" }; };
  const chains = [...new Set(res.map((r) => r[0]))];
  const strip = (c) => {
    const idx = res.map((r, i) => i).filter((i) => res[i][0] === c);
    return sequenceStrip(c === "A" ? "A (binder)" : fileRange(job, c) ? `${c}; ${fileRange(job, c)}` : c, idx.map((i) => res[i]), {
      shade: (k) => shade(idx[k]), mark: (resi) => (hot.has(`${c}:${resi}`) ? "hot" : ""),
      title: (r, k) => [h("strong", {}, `${r[0]}${r[1]} ${r[2]}`), ...(fileLabel(job, r[0], r[1]) ? [` (${fileLabel(job, r[0], r[1])} in your file)`] : []), h("br"), `pLDDT ${fmt(pl[idx[k]], 3)}`, ...(hot.has(`${r[0]}:${r[1]}`) ? [h("br"), "hotspot residue"] : [])],
    });
  };

  // PAE heat map on a canvas of n x n pixels, scaled by the stylesheet
  const n = pae.n;
  const canvas = h("canvas", { width: n, height: n, class: "pae", role: "img", "aria-label": "PAE matrix of the predicted complex" });
  const lut = Array.from({ length: 256 }, (_, k) => rampHex(k * pae.step, 0, 32));
  const ctx2 = canvas.getContext("2d");
  const img = ctx2.createImageData(n, n);
  for (let k = 0; k < n * n; k++) { const c = lut[pae.data[k]]; img.data[4 * k] = parseInt(c.slice(1, 3), 16); img.data[4 * k + 1] = parseInt(c.slice(3, 5), 16); img.data[4 * k + 2] = parseInt(c.slice(5, 7), 16); img.data[4 * k + 3] = 255; }
  ctx2.putImageData(img, 0, 0);
  ctx2.fillStyle = "#191919";
  for (let k = 1; k < res.length; k++) if (res[k][0] !== res[k - 1][0]) { ctx2.fillRect(k, 0, 1, n); ctx2.fillRect(0, k, n, 1); }
  const at = (ev) => {
    const r = canvas.getBoundingClientRect();
    const j = Math.max(0, Math.min(n - 1, Math.floor(((ev.clientX - r.left) / r.width) * n))), i = Math.max(0, Math.min(n - 1, Math.floor(((ev.clientY - r.top) / r.height) * n)));
    return [i, j];
  };
  const q = (i) => `${res[i][0]}${res[i][1]} ${res[i][2]}`;
  const paeTipFor = (ev) => { const [i, j] = at(ev); return [h("strong", {}, `${fmt(pae.data[i * n + j] * pae.step, 2)} Å`), h("br"), `row (scored): ${q(i)}`, h("br"), `column (aligned on): ${q(j)}`]; };
  canvas.addEventListener("pointermove", (ev) => showTip(paeTipFor(ev), ev.clientX, ev.clientY));
  canvas.addEventListener("pointerleave", hideTip);
  const paeCsv = () => Array.from({ length: n }, (_, i) => Array.from({ length: n }, (_, j) => (pae.data[i * n + j] * pae.step).toFixed(3)).join(",")).join("\n") + "\n";

  const bar = h("div", { class: "colorbar" }, h("div", { class: "bar", style: `background:linear-gradient(90deg,${RAMP.join(",")})` }),
    h("div", { class: "ticks" }, ...[0, 8, 16, 24, 32].map((v) => h("span", {}, `${v} Å`))));

  const metricRows = dict.list.map((m) => h("tr", {},
    h("th", { scope: "row" }, metricLabel(m), h("br"), h("span", { class: "muted" }, "from " + SOURCE_NAME[m.source])),
    h("td", { class: "num" }, fmtMetric(m, d.metrics[m.id]), d.metrics[m.id] == null ? "" : (m.unit ? " " + m.unit : "")),
    ...(app.reference ? [referenceCell(app, m)] : []),
    h("td", {}, m.says, ...(m.does_not_say ? [h("br"), h("span", { class: "muted" }, "Does not say: " + m.does_not_say)] : []), ...(m.limits ? [h("br"), h("span", { class: "muted" }, "Limits: " + m.limits)] : []))));

  const root = h("div", { class: "design-page" },
    h("p", { class: "crumbs" }, h("a", { href: "#/jobs" }, "Jobs"), " › ", h("a", { href: `#/job/${job.id}` }, job.id), " › ", d.id),
    h("h1", {}, `Design ${d.id}`),
    h("p", { class: "lead" }, `${job.title}. Binder of ${d.sequence.binder.length} residues, made with seed ${d.seed}.`),
    h("div", { class: "design-grid" },
      h("section", {}, h("h2", {}, "3D view"), viewer.el),
      h("section", {}, h("h2", {}, "Provenance"),
        h("dl", { class: "card" },
          h("dt", {}, "Seed"), h("dd", {}, String(d.seed)), h("dt", {}, "Binder length"), h("dd", {}, `${d.sequence.binder.length} residues, drawn from ${job.inputs.binder_length_range}`),
          h("dt", {}, "Hotspot"), h("dd", {}, hotspotText(job.inputs.hotspots, job)),
          h("dt", {}, "Generation"), h("dd", {}, `${d.generation.wall_s} s on ${job.kind === "local" ? (app.hosted ? "the GPU of the server" : "the GPU of this computer") : "the pilot GPU (8 GB)"}, peak GPU memory ${d.generation.gpu_peak_MiB} MiB, ${d.generation.total_tokens} tokens`),
          h("dt", {}, "Design model"), h("dd", {}, job.versions.design_model), h("dt", {}, "Validator"), h("dd", {}, job.versions.validator)),
        h("h2", {}, "Downloads"),
        h("ul", { class: "downloads" },
          h("li", {}, h("a", { href: backend.fileUrl(d, "design.cif"), download: `${job.id}_${d.id}_design.cif` }, "design.cif"), " the designed complex (mmCIF; binder = chain A) with the record of the job inside: who made it, the request, ",
            job.kind === "local" ? "the target file you gave, " : "", "the numbering of your file, the versions and settings, and the numbers of the check. The residue numbers of the target are those of the file you gave. ",
            job.kind === "local" ? "Load it on the New job page to run it again, with or without changes." : ""),
          h("li", {}, h("a", { href: backend.fileUrl(d, "esmfold2.cif.gz"), download: `${job.id}_${d.id}_esmfold2.cif.gz` }, "esmfold2.cif.gz"), " the predicted complex (mmCIF, compressed), in the frame of the prediction"),
          h("li", {}, h("a", { href: backend.fileUrl(d, "metrics.json"), download: `${job.id}_${d.id}_metrics.json` }, "metrics.json"), " all metrics of this design"),
          h("li", {}, h("button", { type: "button", class: "link", onclick: () => download(`${job.id}_${d.id}.fasta`, fasta(job, d)) }, "sequences.fasta"), " binder and target sequences")))),
    h("h2", {}, "All metrics of this design"),
    h("table", { class: "metrics" }, h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Metric"), h("th", { scope: "col" }, "Value"), ...(app.reference ? [h("th", { scope: "col" }, "Medians for designs tested by other groups")] : []), h("th", { scope: "col" }, "What it says, what it does not, known limits"))), h("tbody", {}, ...metricRows)),
    ...(app.reference ? [h("p", { class: "muted" }, "Reference medians: ESMFold2-Fast numbers for designs that other groups made and tested in the laboratory, and for shuffled sequences. Hover a cell for the ranges. These are context, not limits: ", h("a", { href: "#/learn/reference-data" }, "what the reference set is and what it can and cannot say"), ".")] : []),
    h("h2", {}, "Sequences with the predictor's confidence per residue"),
    h("p", { class: "muted" }, "Background: pLDDT of the ESMFold2-Fast prediction, light = lower, dark = higher (0.5 to 1.0). Underline: hotspot residue. Hover a residue to read its value."),
    ...["A", ...chains.filter((c) => c !== "A")].map(strip),
    h("h2", {}, "Predicted aligned error (PAE) of the predicted complex"),
    h("div", { class: "pae-wrap" }, canvas, bar),
    h("p", {}, h("button", { type: "button", onclick: () => download(`${job.id}_${d.id}_pae.csv`, paeCsv()) }, "Download the PAE matrix (CSV, Å)"), " ", h("span", { class: "muted" }, "rows and columns in the order of the residues of the prediction: " + chains.filter((c) => c !== "A").join(", ") + " (target), then A (binder)")),
    h("p", { class: "muted" }, `Matrix as returned by the service, ${n} x ${n} residues, stored with a step of ${pae.step} Å (rounding error at most ${pae.step / 2} Å). By the usual convention, the entry in row i and column j is the expected position error of residue i when the structure is aligned on residue j; this orientation was not verified for this service. Dark lines separate the chains (target chains first, binder last). Light = lower error, dark = higher error, scale 0 to 32 Å.`));
  root.addEventListener("mounted", () => viewer.show(job, d).catch((e) => root.append(h("p", { class: "error", role: "alert" }, e.message))));
  return root;
}
