// Click-through test of the web page in headless Chrome, with no packages: a small static server plus the Chrome DevTools protocol.
// Usage: TMPDIR=<scratch folder> node tests/browser_check.mjs <screenshot_dir> [examples|jobs|job|failed|design|new|tutorial|learn|help|live|real|start ...]
// (part "live" starts tests/live_server.py with the esm-env Python, ESM_PY to change it, and checks the pages that exist only with the local service;
//  part "real" runs ONLY when named: it drives a real job (one design, GPU, Biohub calls) through the page of a service you started yourself:
//  LIVE_URL=http://127.0.0.1:8765 REAL_UPLOAD=<mmCIF file of 5O45> node tests/browser_check.mjs <dir> real)
// (the temporary Chrome profile is created below TMPDIR; CHROME_GL="<flags>" replaces the software-GL flags, e.g. to try the real GPU)
// Checks per page what is on it; records every request (all must go to the local server), every console message and every failed request.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";

const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const outDir = path.resolve(process.argv[2] || path.join(os.tmpdir(), "binder-shots"));
fs.mkdirSync(outDir, { recursive: true });
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".pdb": "text/plain", ".u8": "application/octet-stream", ".gz": "application/gzip", ".md": "text/plain", ".svg": "image/svg+xml" };

// ---- static server on a folder (like `python3 -m http.server`: a folder URL serves its index.html) ----
const requests = [];
const makeServer = (root, log) => http.createServer((req, res) => {
  const p = decodeURIComponent(req.url.split("?")[0]);
  let f = path.join(root, p);
  if (log) log.push(p);
  if (f.startsWith(root) && fs.existsSync(f) && fs.statSync(f).isDirectory() && fs.existsSync(path.join(f, "index.html"))) f = path.join(f, "index.html");
  if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); res.end("not found"); return; }
  res.writeHead(200, { "content-type": TYPES[path.extname(f)] || "application/octet-stream" });
  fs.createReadStream(f).pipe(res);
});
const server = makeServer(repo, requests);
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const base = `http://127.0.0.1:${server.address().port}`;

// ---- Chrome ----
const dbgPort = 9300 + Math.floor(Math.random() * 500);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "chrome-profile-"));
const chrome = spawn("google-chrome", ["--headless=new", `--remote-debugging-port=${dbgPort}`, `--user-data-dir=${profile}`, "--no-first-run", "--no-default-browser-check",
  ...(process.env.CHROME_GL !== undefined ? process.env.CHROME_GL.split(" ").filter(Boolean) : ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]), "--window-size=1400,1100", "about:blank"], { stdio: "ignore" });
let wsUrl = null;
for (let i = 0; i < 100 && !wsUrl; i++) {
  try { const l = await (await fetch(`http://127.0.0.1:${dbgPort}/json/list`)).json(); wsUrl = (l.find((t) => t.type === "page") || {}).webSocketDebuggerUrl; } catch { /* not up yet */ }
  if (!wsUrl) await new Promise((r) => setTimeout(r, 100));
}
if (!wsUrl) { console.log("FAIL could not start Chrome"); process.exit(2); }
const ws = new WebSocket(wsUrl);
await new Promise((r) => ws.addEventListener("open", r));
let nextId = 1;
const pending = new Map();
const consoleMsgs = [], failedReq = [], extReq = [];
let liveBase = null; // address of the test service while the part "live" runs; requests to it are local too
let providerBase = null; // address of the stand-in for Hugging Face while the part "auth" runs
ws.addEventListener("message", (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { const { res, rej } = pending.get(m.id); pending.delete(m.id); m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result); return; }
  if (m.method === "Runtime.consoleAPICalled") consoleMsgs.push(`${m.params.type}: ${m.params.args.map((a) => a.value ?? a.description ?? "").join(" ")}`);
  else if (m.method === "Runtime.exceptionThrown") consoleMsgs.push("exception: " + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
  else if (m.method === "Log.entryAdded") consoleMsgs.push(`log-${m.params.entry.level}: ${m.params.entry.text} ${m.params.entry.url || ""}`);
  else if (m.method === "Network.requestWillBeSent") { if (!m.params.request.url.startsWith(base) && !(liveBase && m.params.request.url.startsWith(liveBase)) && !(providerBase && m.params.request.url.startsWith(providerBase)) && !m.params.request.url.startsWith("blob:") && !m.params.request.url.startsWith("data:")) extReq.push(m.params.request.url); }
  else if (m.method === "Network.responseReceived" && m.params.response.status >= 400) failedReq.push(`${m.params.response.status} ${m.params.response.url}`);
});
const send = (method, params = {}) => new Promise((res, rej) => { const id = nextId++; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params })); });
const evalJs = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error("eval failed: " + (r.exceptionDetails.exception?.description || r.exceptionDetails.text) + " in " + expr.slice(0, 80));
  return r.result.value;
};
const waitFor = async (expr, what, ms = 15000) => {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) { try { if (await evalJs(`!!(${expr})`)) return; } catch { /* page still loading */ } await new Promise((r) => setTimeout(r, 100)); }
  throw new Error("timeout waiting for: " + what);
};
if (process.env.TRACE_GL) { // diagnostic: report a stack trace whenever a draw call leaves a WebGL error behind
  await send("Page.addScriptToEvaluateOnNewDocument", { source: `for (const C of [WebGLRenderingContext, WebGL2RenderingContext]) for (const fn of ["drawArrays", "drawElements"]) { const orig = C.prototype[fn]; C.prototype[fn] = function (...a) { const r = orig.apply(this, a); const e = this.getError(); if (e) console.warn("GLTRACE " + fn + " error " + e + "\\n" + new Error().stack); return r; }; }` });
}
await send("Page.enable"); await send("Runtime.enable"); await send("Log.enable"); await send("Network.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1400, height: 1100, deviceScaleFactor: 1, mobile: false });

let bad = 0;
const ok = (c, msg) => { console.log((c ? "ok   " : "FAIL ") + msg); if (!c) bad++; };
const shot = async (name) => { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync(path.join(outDir, name + ".png"), Buffer.from(r.data, "base64")); };
const note = (label) => { if (process.env.VERBOSE) console.log(`  [${label}] console messages so far: ${consoleMsgs.length}`); };
const go = async (hash, readyExpr, what) => {
  await send("Page.navigate", { url: `${base}/web/index.html${hash}` });
  await waitFor(`document.readyState === 'complete'`, "load");
  await waitFor(readyExpr, what);
  note(`after loading ${hash}`);
};
const q = (sel) => `document.querySelectorAll(${JSON.stringify(sel)}).length`;
// Counts pixels of a PNG (8 bit, RGB or RGBA, not interlaced) that satisfy a test on (r, g, b).
function countPixels(png, test) {
  let pos = 8, w = 0, hgt = 0, ct = 0; const idat = [];
  while (pos < png.length) {
    const len = png.readUInt32BE(pos), type = png.toString("ascii", pos + 4, pos + 8), body = png.subarray(pos + 8, pos + 8 + len);
    if (type === "IHDR") { w = body.readUInt32BE(0); hgt = body.readUInt32BE(4); ct = body[9]; if (body[8] !== 8 || body[12] !== 0) throw new Error("unsupported PNG"); }
    if (type === "IDAT") idat.push(body);
    pos += 12 + len;
  }
  const bpp = ct === 6 ? 4 : 3, stride = w * bpp, raw = zlib.inflateSync(Buffer.concat(idat)), out = Buffer.alloc(stride * hgt);
  for (let y = 0; y < hgt; y++) {
    const f = raw[y * (stride + 1)], row = raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1));
    for (let x = 0; x < stride; x++) {
      const a = x >= bpp ? out[y * stride + x - bpp] : 0, b = y ? out[(y - 1) * stride + x] : 0, c = x >= bpp && y ? out[(y - 1) * stride + x - bpp] : 0;
      let v = row[x];
      if (f === 1) v += a; else if (f === 2) v += b; else if (f === 3) v += (a + b) >> 1;
      else if (f === 4) { const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c); v += pa <= pb && pa <= pc ? a : pb <= pc ? b : c; }
      out[y * stride + x] = v & 255;
    }
  }
  let n = 0;
  for (let i = 0; i < w * hgt; i++) if (test(out[i * bpp], out[i * bpp + 1], out[i * bpp + 2])) n++;
  return { n, total: w * hgt };
}
// screenshot of the 3D view only, as pixel counts
const viewerPixels = async (test) => {
  const r = await evalJs(`(() => { const e = document.querySelector('.viewer-canvas'); e.scrollIntoView({ block: 'center' }); const b = e.getBoundingClientRect(); return { x: b.left + scrollX, y: b.top + scrollY, width: b.width, height: b.height }; })()`);
  await new Promise((res) => setTimeout(res, 400));
  const shotData = await send("Page.captureScreenshot", { format: "png", clip: { ...r, scale: 1 } });
  return countPixels(Buffer.from(shotData.data, "base64"), test);
};
const isOrange = (r, g, b) => r > 220 && g > 90 && g < 150 && b < 90;      // binder, #f47230
const isAqua = (r, g, b) => g > 140 && g > r + 50 && b > r + 30 && b <= g + 10; // predicted binder, #00b894 (lit, so lighter)
const isGrey = (r, g, b) => Math.abs(r - g) < 8 && Math.abs(g - b) < 8 && r > 100 && r < 215;  // target
const isBlue = (r, g, b) => r < 80 && g > 90 && g < 170 && b > 190;        // hotspot, #257de0
const settle = (ms = 800) => new Promise((r) => setTimeout(r, ms));
// the app gives information, not verdicts: no page may call a design passed, best, top, recommended ... (the plain statement "good or bad" is allowed)
const noVerdict = async (name) => {
  // "pass rate" is the name of a statistic of the preprint's benchmark, quoted on the Learn chapters; every other verdict word stays forbidden
  // the list of references quotes the titles of papers as they are (one contains "success"), so it is left out of this check
  const t = (await evalJs(`(() => { const c = document.getElementById('app').cloneNode(true); c.querySelectorAll('ol.refs-list').forEach((e) => e.remove()); return c.innerText; })()`)).replace(/good or bad/gi, "").replace(/\b(clustered )?pass rates?/gi, "");   // no closing \b: the text of a table row runs its cells together ("rateabsolute")
  const m = t.match(/\b(pass|passed|success|successful|best|worst|top[- ]?(ranked|design)|recommended|promising|winner|reject(ed)?)\b/gi);
  const at = m ? t.search(new RegExp("\\b" + m[0] + "\\b", "i")) : -1;
  ok(!m, `${name}: no verdict words${m ? " (found: " + [...new Set(m)].join(", ") + "; first: ..." + t.slice(Math.max(0, at - 60), at + 40).replace(/\s+/g, " ") + "...)" : ""}`);
};
const REF = JSON.parse(fs.readFileSync(path.join(repo, "data", "demo", "reference.json"), "utf8"));
const NMETRICS = JSON.parse(fs.readFileSync(path.join(repo, "server", "metrics.json"), "utf8")).metrics.length;
const only = process.argv.slice(3);
const want = (n) => (!only.length && n !== "real") || only.includes(n);

try {
  if (want("examples")) {
    await go("#/examples", `${q(".card.target")} >= 4`, "examples");
    ok((await evalJs(q(".card.target"))) === 4 && (await evalJs(q(".card.target.disabled"))) === 0, "Examples: four example cards (the 'bring your own target' card is gone: that is the New job page)");
    ok((await evalJs(`document.querySelector('#app h1').textContent`)) === "Examples", "Examples: the page is called Examples");
    ok((await evalJs(`[...document.querySelectorAll('#nav a')].map((a) => a.textContent).join(', ')`)) === "New job, Jobs, Learn, Tutorial, Examples, Help", "the menu is New job, Jobs, Learn, Tutorial, Examples, Help (operator's order)");
    ok((await evalJs(`document.querySelector('#nav a.on').textContent`)) === "Examples", "the menu marks the page on the screen");
    ok((await evalJs(`document.getElementById('banner')`)) === null, "no banner at the top of the page (removed at the operator's request)");
    ok((await evalJs(`document.querySelector('.start-help')`)) == null, "the 'page has not started' help is gone once the page runs");
    await noVerdict("examples");
    await shot("01-examples");
    await go("#/targets", `document.querySelector('#app h1') && document.querySelector('#app h1').textContent === 'Examples'`, "old address of the Examples page");
    ok(true, "the old address #/targets opens the Examples page");
    // the first page is New job
    await send("Page.navigate", { url: `${base}/web/index.html` });
    await waitFor(`document.readyState === 'complete'`, "load");
    await waitFor(`document.querySelector('#app h1') && document.querySelector('#app h1').textContent !== 'Loading…' && document.querySelector('#nav a.on')`, "first page");
    ok((await evalJs(`document.querySelector('#nav a.on').textContent`)) === "New job" && (await evalJs(`document.querySelector('a.brand').getAttribute('href')`)) === "#/new", "the page that opens first is New job (and the title of the site leads to it)");
  }
  if (want("jobs")) {
    await go("#/jobs", `${q("table.designs tbody tr")} >= 8`, "jobs");
    ok((await evalJs(q("table.designs tbody tr"))) === 8, "Jobs: eight pre-computed jobs listed");
    await noVerdict("jobs");
    await shot("02-jobs");
  }
  if (want("job")) {
    await go("#/job/pdl1__recipe", `${q("table.designs tbody tr")} === 4 && document.querySelector('.viewer-canvas canvas')`, "job page");
    ok((await evalJs(q("table.designs tbody tr"))) === 4, "Job page: four designs in the table (PD-L1, recipe)");
    // the example carries a short rationale from the literature (why these hotspots), in the recipe card
    const rat = await evalJs(`[...document.querySelectorAll('.recipe dt')].filter((e) => e.textContent === 'Rationale').map((e) => e.nextElementSibling.textContent)`);
    ok(rat.length === 1 && rat[0].includes("PD-1") && rat[0].includes("AlphaProteo") && rat[0].length < 800, "Job page: the recipe card gives the rationale of the example (PD-L1: site of PD-1, from the literature)");
    ok((await evalJs(q("svg.plot:not(.strips) .hit"))) === 4, "scatter plot: one hit area per design");
    ok((await evalJs(q("svg.strips .hit"))) === 4 * 10, "strip plots: one dot per design for each of the 10 default columns");
    // the reference values for tested designs of other groups, shown with the results (operator, 2026-12-11)
    ok((await evalJs(q("details.reference[open] table tbody tr"))) === Object.keys(REF.metrics).length, `Job page: the reference table is open and has a row for each of the ${Object.keys(REF.metrics).length} metrics that have reference values`);
    const refRow = async (label) => evalJs(`[...document.querySelectorAll('details.reference tbody tr')].find((r) => r.querySelector('th').textContent.startsWith(${JSON.stringify(label)})).innerText`);
    const tri = (x, dg) => `${x.median.toFixed(dg)} (${x.p10.toFixed(dg)} to ${x.p90.toFixed(dg)})`;
    const rowI = await refRow("Mean interface PAE");
    const m = REF.metrics.ipae_mean;
    ok([tri(m.binders.all_eligible_weighted, 2), tri(m.non_binders.all_eligible_weighted, 2), tri(m.binders.not_preselected, 2), tri(m.non_binders.not_preselected, 2), tri(m.shuffled, 2)].every((t) => rowI.includes(t)), `Job page: the reference row of the mean interface PAE shows the five groups exactly as the data file gives them (${tri(m.binders.all_eligible_weighted, 2)} ...)`);
    const p = REF.metrics.plddt_binder;
    ok((await refRow("Binder pLDDT")).includes(tri(p.non_binders.not_preselected, 3)), "Job page: a metric of range 0 to 1 is shown with three decimals");
    ok((await evalJs(`document.querySelector('details.reference').innerText`)).includes("overlap widely") && (await evalJs(`!!document.querySelector('details.reference a[href="#/learn/reference-data"]')`)), "Job page: the reference section says that the ranges overlap and links to the Learn chapter");
    await settle(1500);
    note("viewer first drawn");
    if (process.env.EVAL) {
      const before = consoleMsgs.length;
      const result = await evalJs(`(async () => { const v = document.querySelector('.viewer-canvas').v3d; ${process.env.EVAL} })()`);
      await settle(600);
      console.log(`  EVAL result: ${JSON.stringify(result)}; new console messages: ${consoleMsgs.length - before}`);
    }
    ok((await evalJs(`document.querySelector('.viewer-status').textContent`)) === "", "3D viewer started without a message");
    ok((await evalJs(`document.querySelector('.error')`)) == null, "no error message on the page");
    const nAtoms = (await (await fetch(`${base}/data/demo/jobs/pdl1__recipe/designs/seed101/design.pdb`)).text()).split("\n").filter((l) => l.startsWith("ATOM")).length;
    await waitFor(`document.querySelector('.viewer-canvas').dataset.atoms`, "scene built");
    ok((await evalJs(`Number(document.querySelector('.viewer-canvas').dataset.atoms)`)) === nAtoms, `3D scene holds all ${nAtoms} atoms of the design file`);
    const px = { orange: await viewerPixels(isOrange), grey: await viewerPixels(isGrey), blue: await viewerPixels(isBlue) };
    ok(px.orange.n > 300 && px.grey.n > 300 && px.blue.n > 30, `3D view shows binder (orange ${px.orange.n} px), target (grey ${px.grey.n} px) and hotspot (blue ${px.blue.n} px)`);
    await noVerdict("job page");
    await shot("03-job-pdl1-recipe");
    // the order of the table is the order in which the designs were made, numbered 1 to n; nothing is ranked
    const numbers = await evalJs(`[...document.querySelectorAll('table.designs tbody tr')].map((r) => r.children[1].textContent).join(',')`);
    ok(numbers === "1,2,3,4", `Job page: the table starts in the order of making, numbered 1 to n (${numbers})`);
    const idsInOrder = await evalJs(`[...document.querySelectorAll('table.designs tbody tr')].map((r) => r.dataset.design)`);
    ok(idsInOrder.join(",") === [...idsInOrder].sort().join(","), `Job page: the ids come in the order of the job file (${idsInOrder.join(", ")})`);
    ok((await evalJs(`document.querySelector('table.designs thead th[aria-sort=ascending] .th-btn').textContent`)).startsWith("No."), "Job page: the column that is sorted at the start is No. (the order of making)");
    ok((await evalJs(`document.querySelector('.lead').textContent`)).includes("in the order in which they were made"), "Job page: the page says that the order is the order of making and that nothing is ranked");
    // sorting
    const firstBefore = await evalJs(`document.querySelector('table.designs tbody tr').dataset.design`);
    await evalJs(`[...document.querySelectorAll('.th-btn')].find((b) => b.textContent.startsWith('Mean interface PAE')).click()`);
    const sortedIds = await evalJs(`[...document.querySelectorAll('table.designs tbody tr')].map((r) => r.dataset.design)`);
    const sortedVals = await evalJs(`(() => { const th = [...document.querySelectorAll('table.designs thead th')]; const i = th.findIndex((x) => x.textContent.startsWith('Mean interface PAE')); return [...document.querySelectorAll('table.designs tbody tr')].map((r) => parseFloat(r.children[i].textContent)); })()`);
    ok(sortedVals.every((v, i) => i === 0 || v >= sortedVals[i - 1]), `sorting by mean interface PAE ascending: ${sortedVals.join(", ")} (order ${sortedIds.join(", ")}; first before: ${firstBefore})`);
    // selection by clicking a row
    await evalJs(`document.querySelectorAll('table.designs tbody tr')[2].click()`);
    const sel = await evalJs(`document.querySelector('table.designs tbody tr[aria-selected=true]').dataset.design`);
    ok(sel === sortedIds[2], `clicking a row selects it (${sel})`);
    ok((await evalJs(`document.querySelector('.job-side .card h3').textContent`)).includes(sel), "the side panel names the selected design");
    note("row clicked");
    // viewer options
    await evalJs(`[...document.querySelectorAll('.viewer-controls input')].find((i) => i.parentElement.textContent.includes('predicted complex')).click()`);
    await settle(2500);
    note("predicted on");
    ok((await evalJs(`document.querySelector('.viewer-status').textContent`)) === "", "predicted complex placed and drawn without a message");
    ok((await evalJs(`document.querySelector('.legend').textContent`)).includes("predicted binder"), "legend lists the predicted binder");
    ok((await evalJs(`document.querySelector('.error')`)) == null, "no error message after switching the prediction on");
    const aq = await viewerPixels(isAqua);
    ok(aq.n > 150, `predicted binder drawn in aqua (${aq.n} px)`);
    await evalJs(`[...document.querySelectorAll('.viewer-controls input')].find((i) => i.parentElement.textContent.includes('contact residues')).click()`);
    await settle(1200);
    note("contacts on");
    await shot("04-job-viewer-predicted-contacts");
    // shortlist survives a reload
    await evalJs(`document.querySelector('table.designs tbody tr input[type=checkbox]').click()`);
    ok((await evalJs(`Object.keys(JSON.parse(localStorage.getItem('binder-design-demo:shortlist:pdl1__recipe') || '{}')).length`)) === 1, "shortlist: one design stored in the browser");
    await go("#/job/pdl1__recipe", `${q("table.designs tbody tr")} === 4`, "reload");
    ok((await evalJs(q("table.designs tbody tr input:checked"))) === 1, "shortlist kept after reload");
    await evalJs(`localStorage.clear()`);
    // column chooser
    await evalJs(`(() => { const cb = [...document.querySelectorAll('.columns input')].find((i) => i.parentElement.textContent.includes('Contact residues (prediction)')); cb.click(); })()`);
    ok((await evalJs(q("table.designs thead th"))) === 3 + 11, "column chooser adds one column");
  }
  if (want("failed")) {
    await go("#/job/38_TNFalpha__recipe", `${q("table.designs tbody tr")} === 2`, "tnf job");
    ok((await evalJs(`document.body.innerText`)).includes("2 of 4 calls produced no design"), "TNF-alpha: the two failed calls are shown with their reason");
    ok((await evalJs(`document.body.innerText`)).includes("CUDA out-of-memory"), "the reason names the out-of-memory error");
  }
  if (want("design")) {
    await go("#/job/pdl1__recipe/seed104", `${q("canvas.pae")} === 1 && ${q("table.metrics tbody tr")} === ${NMETRICS}`, "design page");
    ok((await evalJs(q("table.metrics tbody tr"))) === NMETRICS, `Design page: all ${NMETRICS} metrics of the dictionary listed with explanations`);
    ok((await evalJs(q("table.metrics thead th"))) === 4 && (await evalJs(q("table.metrics td.ref"))) === Object.keys(REF.metrics).length, `Design page: a column of reference medians, filled for the ${Object.keys(REF.metrics).length} metrics that have them`);
    const cellI = await evalJs(`[...document.querySelectorAll('table.metrics tbody tr')].find((r) => r.querySelector('th').textContent.startsWith("Mean interface PAE")).querySelector('td.ref').innerText`);
    ok(cellI.includes(`binders ${REF.metrics.ipae_mean.binders.all_eligible_weighted.median.toFixed(2)}, non-binders ${REF.metrics.ipae_mean.non_binders.all_eligible_weighted.median.toFixed(2)}`) && cellI.includes(`shuffled sequence: ${REF.metrics.ipae_mean.shuffled.median.toFixed(2)}`), "Design page: the reference medians of the mean interface PAE are the ones of the data file");
    ok((await evalJs(`document.querySelector('table.metrics td.ref').title`)).includes(" to "), "Design page: the ranges are in the title of the cell");
    ok((await evalJs(`document.querySelector('canvas.pae').width`)) === (await evalJs(`document.querySelectorAll('.seq .aa').length`)), "PAE matrix size equals the number of residues in the sequence strips");
    const nonblank = await evalJs(`(() => { const c = document.querySelector('canvas.pae'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] !== 255 || d[i + 1] !== 255 || d[i + 2] !== 255) n++; return n / (d.length / 4); })()`);
    ok(nonblank > 0.99, `PAE canvas fully painted (${(nonblank * 100).toFixed(1)} % of pixels)`);
    await evalJs(`(() => { const e = document.querySelector('canvas.pae'); const r = e.getBoundingClientRect(); e.dispatchEvent(new PointerEvent('pointermove', { clientX: r.left + 10, clientY: r.top + 10, bubbles: true })); })()`);
    ok(!(await evalJs(`document.querySelector('.tip').hidden`)), "hovering the PAE matrix shows a tooltip");
    await settle(1500);
    await noVerdict("design page");
    await shot("05-design-pdl1-seed104");
  }
  if (want("new")) {
    await go("#/new?target=38_TNFalpha", `${q(".new-grid .seq")} === 3 && document.querySelector('.viewer-canvas canvas')`, "new job page");
    ok((await evalJs(q(".new-grid .seq"))) === 3, "New job: three sequence strips for the TNF-alpha trimer");
    ok((await evalJs(`document.body.innerText`)).includes("2 of 4 calls ran out of GPU memory"), "New job: measured memory failure is stated");
    await settle(1500);
    await noVerdict("new job page");
    await shot("06-new-job-tnf");
    await evalJs(`(() => { const i = [...document.querySelectorAll('.step input[type=text]')].find((x) => x.value === '50-120'); i.value = '60-90'; i.dispatchEvent(new Event('input', { bubbles: true })); })()`);
    ok((await evalJs(`document.querySelector('.notice') && document.querySelector('.notice').textContent`)).includes('you typed "60-90"'), "typed length differing from the pre-computed job is reported");
    await evalJs(`document.querySelector('a.button.primary').click()`);
    await waitFor(`location.hash === '#/job/38_TNFalpha__recipe'`, "navigate to the job");
    ok(true, "the submit button opens the pre-computed job");
  }
  // Learn and Tutorial are each one page with every part on it and a contents list at the side; the same checks apply to both
  const docChecks = async (section, parts, label) => {
    const T = label;
    await go(`#/${section}`, `${q(".doc-chapter")} === ${parts.length}`, section);
    ok((await evalJs(q(".doc-chapter"))) === parts.length, `${T}: all ${parts.length} parts are on one page (nothing hidden)`);
    ok((await evalJs(`document.querySelectorAll('h1').length`)) === 1 && (await evalJs(`document.querySelectorAll('.doc-chapter > h2').length`)) === parts.length, `${T}: one page title, one heading per part`);
    ok(!(await evalJs(`document.body.innerText`)).match(/not yet reviewed/i) && (await evalJs(q(".badge"))) === 0, `${T}: no draft or review label on the page (operator, 2026-12-10)`);
    ok((await evalJs(`document.body.innerText`)).includes("not written yet") === parts.some((x) => x.status === "outline"), `${T}: unwritten parts are marked (and only when there are some)`);
    const ids = await evalJs(`[...document.querySelectorAll('#app [id]')].map((e) => e.id)`);
    ok(new Set(ids).size === ids.length, `${T}: every element id on the page is unique (${ids.length} ids)`);
    const targets = await evalJs(`[...document.querySelectorAll('.doc-toc a')].map((a) => a.dataset.target)`);
    ok(parts.every((c) => targets.includes(c.id)) && targets.length > parts.length, `${T}: the contents list has the ${parts.length} parts and ${targets.length - parts.length} sections`);
    ok((await evalJs(`[...document.querySelectorAll('.doc-toc a')].every((a) => a.getAttribute('href') === '#/${section}/' + a.dataset.target && document.getElementById(a.dataset.target))`)), `${T}: every entry of the contents list points to an element of the page`);
    ok((await evalJs(`getComputedStyle(document.querySelector('.doc-toc')).position`)) === "sticky", `${T}: the contents list stays in view while reading`);
    await noVerdict(`${section} page`);
    // each part: title, body, sources, tables and call-out boxes drawn, no raw markdown
    for (const c of parts) {
      const scope = `#${c.id}`;
      ok((await evalJs(`document.querySelector('${scope} > h2').textContent`)).endsWith(c.title), `${T}/${c.id}: title shown`);
      ok((await evalJs(`!!document.querySelector('${scope} .course-body')`)) === !!c.body || !!c.builtin, `${T}/${c.id}: ${c.body ? "body shown" : c.builtin ? "built-in content" : "announced, no body"}`);
      ok((await evalJs(`document.querySelectorAll('${scope} .help-refs a').length`)) === c.refs.filter((r) => r.url).length, `${T}/${c.id}: ${c.refs.length} source link(s)`);
      if (c.body) {
        const nTables = (c.body.match(/^\|.*\|\n\|(?:\s*:?-{3,}:?\s*\|)+$/gm) || []).length;
        const nBoxes = c.body.split(/\n{2,}/).filter((b) => b.split("\n").every((l) => l.startsWith("> "))).length;
        ok((await evalJs(q(`${scope} table.course-table`))) === nTables, `${T}/${c.id}: ${nTables} table(s) rendered`);
        ok((await evalJs(q(`${scope} aside.callout`))) === nBoxes, `${T}/${c.id}: ${nBoxes} call-out box(es) rendered`);
        ok(!(await evalJs(`document.querySelector('${scope} .course-body').innerText`)).match(/(^|\n)\s*\|.*\|\s*(\n|$)|\*\*[^*]+\*\*|\[\[|\]\(/), `${T}/${c.id}: no raw markdown left in the text`);
      }
    }
    // a link inside the page moves to the place without drawing the page again, and the list marks it
    await evalJs(`window.__page = document.querySelector('.doc-page'); window.scrollTo(0, 0);`);
    const second = parts[3].id;
    await evalJs(`document.querySelector('.doc-toc a[data-target="${second}"]').click()`);
    await waitFor(`location.hash === '#/${section}/${second}'`, "contents link");
    await waitFor(`Math.abs(document.getElementById('${second}').getBoundingClientRect().top) < 120`, "scrolled to the part");
    ok((await evalJs(`window.__page === document.querySelector('.doc-page')`)), `${T}: a link inside the page moves to the place and does not draw the page again`);
    await waitFor(`document.querySelector('.doc-toc a.on') && document.querySelector('.doc-toc a.on').dataset.target === '${second}'`, "contents entry marked");
    ok(true, `${T}: the contents list marks the part on the screen`);
    const sec = targets.find((t) => t.includes("--"));
    await evalJs(`document.querySelector('.doc-toc a[data-target="${sec}"]').click()`);
    await waitFor(`Math.abs(document.getElementById('${sec}').getBoundingClientRect().top) < 120`, "scrolled to the section");
    ok(true, `${T}: a section link moves to the section`);
    await shot(`${section}-section`);
    // an address from another page opens the page at the place; an address that matches nothing opens it at the top
    const first = parts[1].id;
    await go(`#/${section}/${first}`, `document.getElementById('${first}') && Math.abs(document.getElementById('${first}').getBoundingClientRect().top) < 120`, "address");
    ok(true, `${T}: #/${section}/<part> opens the page at the part`);
    await go(`#/${section}/nonsense`, `document.querySelector('.doc-page')`, "unknown id");
    ok((await evalJs(`window.scrollY`)) === 0, `${T}: an address that matches nothing opens the page at the top`);
    return targets;
  };
  if (want("learn")) {
    const learn = JSON.parse(fs.readFileSync(path.join(repo, "web/learn/learn.json"), "utf8")).chapters;
    await docChecks("learn", learn, "Learn");
    await shot("07-learn");
    // the metrics chapter holds the dictionary; the old address of a metric still works
    await go("#/learn", `${q(".doc-chapter")} === ${learn.length}`, "learn");
    ok((await evalJs(q("#metrics article.metric"))) === NMETRICS, `Learn: the metrics chapter explains ${NMETRICS} metrics`);
    await go("#/learn/iptm", `document.getElementById('metric-iptm') && Math.abs(document.getElementById('metric-iptm').getBoundingClientRect().top) < 120`, "old metric address");
    ok(true, "Learn: #/learn/<metric> opens the page at the metric");
    await go("#/learn/describing-structures", `document.querySelector('#describing-structures table')`, "chapter with a table");
    await shot("07c-learn-chapter-table");
    // the story order, the two figures of the chapter (both our own drawings), and the chapter that the results pages link to
    ok((await evalJs(`[...document.querySelectorAll('.doc-chapter')].map((c) => c.id).join(' ')`)) === learn.map((c) => c.id).join(" ") && learn[0].id === "the-problem", "Learn: the chapters stand in the story order, the problem first");
    await go("#/learn/opening-the-box", `document.querySelectorAll('#opening-the-box figure.figure img').length === 2`, "chapter with two figures");
    await settle(400);
    ok((await evalJs(`[...document.querySelectorAll('#opening-the-box figure.figure img')].every((i) => i.complete && i.naturalWidth > 300 && i.alt.length > 30)`)), "Learn: both figures load and have a text alternative");
    ok((await evalJs(`[...document.querySelectorAll('#opening-the-box figcaption')].every((c) => c.textContent.length > 80)`)), "Learn: both figures have a caption");
    await evalJs(`document.querySelector("#opening-the-box figure.figure").scrollIntoView()`); await settle(300);
    await shot("07d-learn-figures");
    await go("#/learn/reference-data", `document.getElementById('reference-data') && Math.abs(document.getElementById('reference-data').getBoundingClientRect().top) < 120`, "reference chapter");
    // five tables: sources (6 rows), per target (15), all designs pooled (6 rows, 3 columns), every experiment once (6 rows, 6 columns), separation (5)
    const shape = await evalJs(`[...document.querySelectorAll('#reference-data table')].map((tb) => tb.querySelectorAll('tbody tr').length + 'x' + tb.querySelectorAll('th').length).join(' ')`);
    ok(shape === "6x3 15x5 6x3 6x6 5x3", `Learn: #/learn/reference-data opens the chapter with its five tables (rows x columns: ${shape})`);
    await shot("07e-learn-reference");
    // citations: [n] with a link to the list; the list is numbered like the citations; the chapter of the list has no raw markup
    const refs = JSON.parse(fs.readFileSync(path.join(repo, "web/learn/learn.json"), "utf8")).references;
    ok((await evalJs(q("#references ol.refs-list > li"))) === refs.length && refs.length >= 20, `Learn: the list of references has ${refs.length} entries`);
    ok(!(await evalJs(`document.getElementById('app').innerText.includes('[[ref')`)), "Learn: no citation is left as raw text");
    const cites = await evalJs(`[...document.querySelectorAll('.doc-main span.cite a')].map((a) => a.getAttribute('href'))`);
    ok(cites.length > 40 && cites.every((h) => /^#\/learn\/references--ref-\d+$/.test(h) && refs.some((r) => h.endsWith("-" + r.n))), `Learn: ${cites.length} citations, each links to an entry of the list`);
    await go("#/learn/references--ref-12", `document.getElementById('references--ref-12') && Math.abs(document.getElementById('references--ref-12').getBoundingClientRect().top) < 150`, "a reference");
    ok((await evalJs(`document.getElementById('references--ref-12').textContent.includes('Bennett')`)), "Learn: a citation link opens the page at its entry (number 12 is Bennett et al.)");
    await shot("07f-learn-reference-list");
  }
  if (want("tutorial")) {
    const steps = JSON.parse(fs.readFileSync(path.join(repo, "web/tutorial/tutorial.json"), "utf8")).steps;
    await docChecks("tutorial", steps, "Tutorial");
    await shot("08-tutorial");
    const appLinks = new Set();
    for (const s of steps) if (s.body) for (const a of await evalJs(`[...document.querySelectorAll('#${s.id} .course-body a')].map((a) => a.getAttribute('href')).filter((x) => x && x.startsWith('#/'))`)) appLinks.add(a);
    await go("#/tutorial/read-the-numbers", `document.querySelector('#read-the-numbers table')`, "step with a table");
    ok((await evalJs(`document.querySelectorAll('#read-the-numbers table.course-table tbody tr').length`)) === 4, "Tutorial/read-the-numbers: the table of the four PD-L1 designs is drawn");
    await shot("08c-tutorial-table");
    // every link from a step into the app opens a page (and not "Page not found" or an error)
    for (const href of appLinks) {
      await go(href, `document.querySelector('#app h1')`, "link " + href);
      const t = await evalJs(`document.querySelector('#app h1').textContent`);
      ok(!["Page not found", "Something went wrong"].includes(t) && (!href.match(/^#\/(learn|tutorial)\/(.+)$/) || (await evalJs(`!!document.getElementById(decodeURIComponent(${JSON.stringify(href.replace(/^#\/(learn|tutorial)\//, ""))})) || !!document.getElementById('metric-' + ${JSON.stringify(href.replace(/^#\/(learn|tutorial)\//, ""))})`))), `Tutorial links: ${href} opens "${t}" at an element that exists`);
    }
    // links between the two pages and from a step into the app
    await go("#/tutorial", `document.querySelector('#pick-a-target')`, "first step");
    ok((await evalJs(`[...document.querySelectorAll('#pick-a-target a')].some((a) => a.getAttribute('href') === '#/learn/training-data')`)), "Tutorial: the step points to the Learn chapter that explains its model side");
    ok((await evalJs(`!!document.querySelector('#pick-a-target .callout')`)) && (await evalJs(`[...document.querySelectorAll('#pick-a-target .course-body a')].some((a) => a.getAttribute('href') === '#/examples')`)), "Tutorial: the first step has its note on the demo and its 'Do.' line links into the app");
    await go("#/learn/training-data", `document.querySelector('#training-data')`, "chapter");
    ok((await evalJs(`[...document.querySelectorAll('#training-data a')].some((a) => a.getAttribute('href') === '#/tutorial/pick-a-target')`)), "Learn: the chapter points back to the Tutorial step that uses it");
  }
  if (want("help")) {
    const help = JSON.parse(fs.readFileSync(path.join(repo, "web/help/help.json"), "utf8"));
    const typeQuestion = async (text) => { await evalJs(`(() => { const i = document.getElementById('help-q'); i.value = ${JSON.stringify(text)}; i.dispatchEvent(new Event('input', { bubbles: true })); })()`); };
    await go("#/help", `${q(".help-all li")} === ${help.notes.length}`, "help");
    ok((await evalJs(q(".help-all li"))) === help.notes.length, `Help: all ${help.notes.length} notes are listed (nothing hidden)`);
    ok((await evalJs(`document.body.innerText`)).includes("of them are drafts"), "Help: the draft status is stated");
    await typeQuestion("How long is the binder going to be?");
    ok((await evalJs(`document.querySelector('.help-list li h3 a').textContent`)) === "Who decides how long the binder is?", "searching 'How long is the binder going to be?' gives the length note first");
    ok((await evalJs(`document.querySelector('.help-list li .muted').textContent`)).startsWith("Words found:"), "the result shows which words were found");
    await typeQuestion("How do I order the gene for a design?");
    ok((await evalJs(`document.querySelector('.help-results').innerText`)).includes("no note contains: gene"), "a word that no note contains is reported");
    await typeQuestion("What is the capital of France?");
    ok((await evalJs(`document.querySelector('.help-results').innerText`)).includes("No note contains any word of your question"), "a question with no common word says so and points to the full list");
    await typeQuestion("What is ipTM?");
    await shot("10-help-search");
    await evalJs(`document.querySelector('.help-list li h3 a').click()`);
    await waitFor(`location.hash === '#/help/metric-iptm'`, "open the ipTM note");
    await waitFor(`document.querySelector('.help-note h1')`, "note page");
    ok((await evalJs(`document.querySelector('.help-note').innerText`)).includes("Does not say:"), "the metric note shows what the metric does not say");
    await evalJs(`[...document.querySelectorAll('.help-note a')].find((a) => a.textContent === 'Learn page').click()`);
    await waitFor(`location.hash === '#/learn/iptm' && ${q("article.metric")} === ${NMETRICS}`, "Learn page at the metric");
    ok(true, "the metric note links to its entry on the Learn page");
    await go("#/help?q=what%20is%20a%20hotspot", `document.querySelector('.help-list')`, "help with a question in the address");
    ok((await evalJs(`document.getElementById('help-q').value`)) === "what is a hotspot" && (await evalJs(`document.querySelector('.help-list li h3 a').textContent`)).startsWith("What is a hotspot"), "a question given in the address is searched");
    await go("#/help/binder-length", `document.querySelector('.help-note h1')`, "note page");
    ok((await evalJs(`[...document.querySelectorAll('.help-note h2')].map((e) => e.textContent).join()`)).includes("Related questions") && (await evalJs(q(".help-note ul a"))) >= 2, "a note lists its related questions");
    ok((await evalJs(`document.querySelector('.help-refs').innerText`)).includes("R14: AtomWorks") && (await evalJs(`document.querySelector('.help-refs').innerText`)).includes("R1: RFD4-Proteina") && (await evalJs(`[...document.querySelectorAll('.help-refs a')].every((a) => a.href.startsWith('https://'))`)), "a note lists its sources as links, with the number and the title of the reference");
    await shot("11-help-note");
    // every note opens, shows its question as title, has a body and lists every one of its sources
    let broken = [];
    for (const n of help.notes) {
      await evalJs(`location.hash = '#/help/${n.id}'`);
      try { await waitFor(`document.querySelector('.help-note h1') && document.querySelector('.help-note h1').textContent === ${JSON.stringify(n.question)} && document.querySelectorAll('.help-note .card p').length >= 1 && document.querySelectorAll('.help-note .help-refs li').length === ${n.refs.length}`, n.id, 4000); } catch { broken.push(n.id); }
    }
    ok(broken.length === 0, `all ${help.notes.length} notes open with their question as title, a body and all their sources` + (broken.length ? ": " + broken.join(", ") : ""));
    await go("#/help/no-such-note", `document.querySelector('h1')`, "missing note");
    ok((await evalJs(`document.querySelector('h1').textContent`)) === "Note not found", "an unknown note id gives a plain message");
  }
  // whole-session checks
  ok(extReq.length === 0, "no request left the local server" + (extReq.length ? ": " + [...new Set(extReq)].join(", ") : ""));
  ok(failedReq.length === 0, "no request failed" + (failedReq.length ? ": " + failedReq.join(", ") : ""));
  const bad2 = consoleMsgs.filter((m) => !m.startsWith("debug") && !m.startsWith("info"));
  ok(bad2.length === 0, "console is free of warnings and errors" + (bad2.length ? ":\n    " + [...new Set(bad2)].slice(0, 8).join("\n    ") : ""));
  // ways of starting the page that go wrong (run last: they leave errors in the console on purpose)
  if (only.includes("real")) {
    liveBase = (process.env.LIVE_URL || "").replace(/\/$/, "");
    const upload = process.env.REAL_UPLOAD;
    if (!liveBase || !upload || !fs.existsSync(upload)) throw new Error("part real needs LIVE_URL (a running service) and REAL_UPLOAD (the mmCIF file of 5O45)");
    const typeInto = (sel, value) => evalJs(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); e.value = ${JSON.stringify(value)}; e.dispatchEvent(new Event('input', { bubbles: true })); })()`);
    await send("Page.navigate", { url: `${liveBase}/web/index.html#/new` });
    await waitFor(`document.getElementById('upload')`, "new job page");
    const doc = await send("DOM.getDocument", {});
    const node = await send("DOM.querySelector", { nodeId: doc.root.nodeId, selector: "#upload" });
    await send("DOM.setFileInputFiles", { files: [upload], nodeId: node.nodeId });
    await waitFor(`${q(".new-grid table.designs tbody tr")} >= 1`, "chains of the file");
    await evalJs(`document.querySelector('[aria-label="use chain A as target"]').click()`);
    await typeInto('[aria-label="residue range of chain A"]', "17-131");
    await typeInto("#hotspot-residues", "A:56, A:115, A:123");
    await waitFor(`${q("fieldset.atoms")} === 3`, "hotspot atoms of three residues");
    const flagged = await evalJs(`[...document.querySelectorAll('fieldset.atoms')].map((f) => f.querySelector('legend').textContent.split(':')[0] + ' ' + [...f.querySelectorAll('input:checked')].map((i) => i.parentElement.querySelector('span').textContent).join(','))`);
    console.log("  flagged atoms by the default rule: " + flagged.join(" | "));
    await typeInto('.step input[type=text][value="50-120"]', "50-120");
    await typeInto('.step input[type=number]', "1");
    await evalJs(`document.querySelector('.step textarea:not(#hotspot-residues)').value = 'real end-to-end check of the page (slice 3)'; document.querySelector('.step textarea:not(#hotspot-residues)').dispatchEvent(new Event('input'))`);
    await shot("20-real-new-job");
    const t0 = Date.now();
    await waitFor(`!document.getElementById('start-job').disabled`, "Start enabled");
    await evalJs(`document.getElementById('start-job').click()`);
    await waitFor(`/^#\\/job\\/j\\d/.test(location.hash)`, "navigate to the job");
    const jobHash = await evalJs(`location.hash`);
    ok(true, "real: the job was started from the page: " + jobHash);
    await waitFor(`document.querySelector('.chip-running')`, "job running", 120000);
    await shot("21-real-running");
    const seenStages = new Set();
    for (let k = 0; k < 600 && !(await evalJs(`!!document.querySelector('table.designs tbody tr') || !!document.querySelector('.notice-card .chip-failed') || !!document.querySelector('.notice-card .chip-interrupted')`)); k++) {
      seenStages.add(await evalJs(`(document.querySelector('.card[role=status] p:nth-of-type(2)') || {}).textContent || ''`));
      await settle(1000);
    }
    console.log("  stages seen on the page while the job ran:\n    " + [...seenStages].map((x) => x.replace(/\d+ (min \d+ )?s? in this step/, "<time> in this step")).filter((x, i, a) => a.indexOf(x) === i).join("\n    "));
    console.log(`  time from Start to the results page: ${Math.round((Date.now() - t0) / 1000)} s`);
    await waitFor(`${q("table.designs tbody tr")} === 1 && document.querySelector('.viewer-canvas canvas')`, "results of the real job", 30000);
    ok(true, "real: the finished job opens as the results page with one design");
    const rec = await evalJs(`document.querySelector('.recipe').textContent`);
    ok(rec.includes("chain A of your file, residues 17 to 131"), "real: numbering row names the residues of the file");
    ok(/A56 in your file/.test(rec) && /A115 in your file/.test(rec) && /A123 in your file/.test(rec), "real: the hotspot residues are shown with the numbers of the file");
    await shot("22-real-results");
  }
  if (want("live")) {
    const py = process.env.ESM_PY || "/home/brandani/anaconda3/envs/esm-env/bin/python";
    if (!fs.existsSync(py)) console.log("skip live: no esm-env Python at " + py + " (set ESM_PY)");
    else {
      const svc = spawn(py, ["-I", path.join(repo, "tests", "live_server.py")], { stdio: ["pipe", "pipe", "inherit"] });
      let seen = "";
      const info = await new Promise((res, rej) => {
        svc.stdout.on("data", (d) => { seen += d; const m = seen.match(/PORT (\d+) UPLOAD (\S+) DESIGN (\S+)/); if (m) res({ port: m[1], upload: m[2], design: m[3] }); });
        svc.on("exit", () => rej(new Error("the test service exited"))); setTimeout(() => rej(new Error("the test service did not start")), 30000);
      });
      liveBase = `http://127.0.0.1:${info.port}`;
      const goLive = async (hash, readyExpr, what) => {
        await send("Page.navigate", { url: `${liveBase}/web/index.html${hash}` });
        await waitFor(`document.readyState === 'complete'`, "load");
        await waitFor(readyExpr, what);
      };
      const setMode = (m) => fetch(`${liveBase}/_test/mode`, { method: "POST", body: new URLSearchParams({ mode: m }) });
      const typeInto = (sel, value) => evalJs(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); e.value = ${JSON.stringify(value)}; e.dispatchEvent(new Event('input', { bubbles: true })); })()`);
      const click = (sel) => evalJs(`document.querySelector(${JSON.stringify(sel)}).click()`);
      try {
        // ---- Examples and Jobs with the service
        await goLive("#/examples", `${q(".card.target")} >= 4`, "examples (service)");
        ok((await evalJs(q(".card.target"))) === 4, "service: Examples lists the four demo examples and nothing of the user's own (those are on the Jobs page)");
        ok((await evalJs(`document.getElementById('banner')`)) === null, "service: no banner at the top of the page");
        ok((await evalJs(`document.getElementById('foot').textContent`)).includes("talks to the service on this computer"), "service: the footer says what leaves the computer (the static footer would be false here)");
        ok((await evalJs(`document.title`)) === "Examples · Binder design", "service: the title does not say demo");
        ok((await evalJs(`document.querySelector('a[href="#/new?target=05_CD45"]')`)) == null, "service: no 'New job with this target' button (a demo target has no structure file to upload)");
        await goLive("#/jobs", `${q("tr[data-job]")} >= 1`, "jobs (service)");
        ok((await evalJs(q("tr[data-job]"))) === 1 && (await evalJs(q("table.designs tbody tr"))) === 9, "service: Jobs lists the one job of this computer, then the eight demo jobs");
        ok((await evalJs(`document.querySelector('tr[data-job] .chip').textContent`)) === "done", "service: the state of the job is shown as a chip");
        await shot("10-live-jobs");
        // ---- the results page of a finished job of this computer, with the numbering of an uploaded file
        await goLive("#/job/jfixture", `${q("table.designs tbody tr")} === 4 && document.querySelector('.viewer-canvas canvas')`, "fixture job");
        const recipe = await evalJs(`document.querySelector('.recipe').textContent`);
        ok(recipe.includes("Numbering") && recipe.includes("chain A of your file, residues 101 to"), "service: the recipe card says which numbers of the file the model's numbers are");
        ok(/\(A\d+ in your file\)/.test(recipe), "service: the hotspot is shown with its numbers in the file too");
        ok((await evalJs(`document.querySelector('.notice-card')`)) == null, "service: a finished job has no 'stopped' message");
        ok((await evalJs(`(() => { const a = document.getElementById('download-full-log'); return !!a && a.getAttribute('download') === 'jfixture_full_log.txt' && a.href.endsWith('/api/jobs/jfixture/full-log'); })()`)), "service: a finished job offers the download of its full log");
        ok((await evalJs(`(() => { const a = document.getElementById('download-job-zip'); return !!a && a.getAttribute('download') === 'jfixture.zip' && a.href.endsWith('/api/jobs/jfixture/download'); })()`)), "service: a finished job offers the whole job as one zip file");
        ok((await evalJs(`document.querySelector('.keep-notice')`)) === null, "service on this computer: no notice about jobs being erased (only the hosted version has it)");
        const fl = await evalJs(`fetch(document.getElementById('download-full-log').href).then(async (r) => ({ s: r.status, d: r.headers.get('content-disposition'), t: await r.text() }))`);
        ok(fl.s === 200 && fl.d.includes('attachment; filename="jfixture_full_log.txt"') && fl.t.startsWith("BINDER DESIGN APP: FULL LOG OF ONE JOB") && fl.t.includes("END OF THE FULL LOG"), "service: the full log downloads as a text file with all its sections");
        await shot("11-live-job");
        const did = (await (await fetch(`${liveBase}/api/jobs/jfixture`)).json()).designs[0].id;
        await goLive(`#/job/jfixture/${did}`, `${q(".seq-chain")} >= 2`, "fixture design page");
        const dl = await evalJs(`[...document.querySelectorAll('ul.downloads a')].map((a) => a.getAttribute('download') + ' <- ' + a.getAttribute('href')).join(' | ')`);
        ok(dl.includes("_design.cif <- ") && !dl.includes("design.pdb"), "service: the structure is offered as mmCIF (design.cif) and not as PDB (" + dl.slice(0, 90) + "…)");
        const cifHref = await evalJs(`document.querySelector('ul.downloads a[download$="_design.cif"]').href`);
        const cifText = await evalJs(`fetch(${JSON.stringify(cifHref)}).then((r) => r.text()).then((t) => t.slice(0, 40))`);
        ok(cifText.startsWith("data_"), "service: the link of design.cif gives an mmCIF file (starts with " + JSON.stringify(cifText.slice(0, 20)) + ")");
        ok((await evalJs(`[...document.querySelectorAll('.seq-chain')].map((e) => e.textContent).join(' | ')`)).includes("of your file"), "service: the sequence strips of the target say which residues of the file they are");
        // ---- New job started from a design file: the request and the target file inside fill the form
        await goLive("#/new", `document.getElementById('design-file')`, "new job (design file)");
        const doc0 = await send("DOM.getDocument", {});
        const dn = await send("DOM.querySelector", { nodeId: doc0.root.nodeId, selector: "#design-file" });
        await send("DOM.setFileInputFiles", { files: [info.design], nodeId: dn.nodeId });
        await waitFor(`document.querySelector('dl.record') && document.querySelector('[aria-label="use chain A as target"]') && document.querySelector('[aria-label="use chain A as target"]').checked`, "form filled from the design file");
        const rec = await evalJs(`document.querySelector('dl.record').innerText`);
        ok(rec.includes("A. User") && rec.includes("user@example.org") && rec.includes("seed101"), "design file: the page shows who made it and which design it is");
        await waitFor(q("fieldset.atoms"), "hotspot atoms from the file");
        ok((await evalJs(`document.querySelector('[aria-label="residue range of chain A"]').value`)) === "10-13" && (await evalJs(`document.getElementById('hotspot-residues').value`)) === "A:10", "design file: target range and hotspot residue are filled in");
        ok((await evalJs(`[...document.querySelectorAll('fieldset.atoms input:checked')].length`)) === 1 && (await evalJs(`document.querySelector('fieldset.atoms legend').textContent`)).includes("edited by hand"), "design file: the hotspot atom of the file (CA only) is ticked, exactly as in the file");
        ok((await evalJs(`[...document.querySelectorAll('.step input[type=text]')].some((i) => i.value === "50-60")`)) && (await evalJs(`document.querySelector('textarea:not(#hotspot-residues)').value`)) === "a rationale written by the user", "design file: length range and rationale are filled in");
        const rc = await evalJs(`document.querySelector('.job-side .recipe').textContent`);
        ok(rc.includes("Started from") && rc.includes("job1/seed101") && rc.includes("2 (seeds 101, 102)"), "design file: the recipe card says what the job was started from and shows the two seeds");
        await shot("11b-live-new-job-from-design-file");
        // a structure file that is not a design file of the app is refused with a sentence
        await send("DOM.setFileInputFiles", { files: [info.upload], nodeId: dn.nodeId });
        await waitFor(`document.querySelector('#design-file').closest('section').querySelector('.error[role=alert]')`, "message for a file without a record");
        ok((await evalJs(`document.querySelector('#design-file').closest('section').querySelector('.error').textContent`)).includes("not a readable mmCIF") || (await evalJs(`document.querySelector('#design-file').closest('section').querySelector('.error').textContent`)).includes("no record"), "design file: a file without the app's record is refused with a sentence");
        // ---- New job with an uploaded file (leave the page first: the same address would keep the form as it is)
        await setMode("crash");
        await goLive("#/jobs", `document.querySelector('#app h1')`, "jobs");
        await goLive("#/new", `document.getElementById('upload')`, "new job (service)");
        ok((await evalJs(`document.body.innerText`)).includes("The job runs on this computer"), "New job (service): says that the job runs on this computer");
        ok((await evalJs(`document.getElementById('start-job').disabled`)), "New job: Start is disabled until a file and a target are chosen");
        const doc = await send("DOM.getDocument", {});
        const node = await send("DOM.querySelector", { nodeId: doc.root.nodeId, selector: "#upload" });
        ok((await evalJs(`document.getElementById('upload').accept`)) === ".cif,.mmcif", "New job: the file chooser offers mmCIF files only");
        // a PDB-format file is refused with a sentence that says what to do
        const pdbDir = fs.mkdtempSync(path.join(os.tmpdir(), "pdbfmt-"));
        const pdbFile = path.join(pdbDir, "x.pdb");
        fs.writeFileSync(pdbFile, "HEADER    TEST\nATOM      1  N   ALA A  10       0.000   0.000   0.000  1.00  0.00           N\n");
        await send("DOM.setFileInputFiles", { files: [pdbFile], nodeId: node.nodeId });
        await waitFor(`document.body.innerText.includes('the app reads only mmCIF (.cif) files')`, "the refusal of a PDB-format file");   // not 'PDB-format file': the note under the file chooser says that too, before any answer
        ok((await evalJs(`document.body.innerText`)).includes("the app reads only mmCIF (.cif) files"), "New job: a PDB-format file is refused and the page says that only mmCIF is read");
        await send("DOM.setFileInputFiles", { files: [info.upload], nodeId: node.nodeId });
        await waitFor(`${q(".new-grid table.designs tbody tr")} === 2`, "chains of the uploaded file");
        ok((await evalJs(`document.body.innerText`)).includes("2 chains"), "New job: the file's chains are listed");
        ok((await evalJs(`document.querySelector('[aria-label="use chain A as target"]').checked`)) === false, "New job: no chain is chosen for the user");
        await click('[aria-label="use chain A as target"]');
        await waitFor(`${q(".new-grid .seq")} === 1 && document.querySelector('.viewer-canvas canvas')`, "sequence strip and viewer (whole chain)");
        // the file has residues missing between 13 and 20: the whole chain is accepted and cut into two chains for the model; the page says where, and offers each segment on its own
        const note = await evalJs(`(document.querySelector('.segments-note') || {}).textContent || ''`);
        ok(note.includes("Chain A has 1 break in the residues you chose: residues are missing from the file between 13 and 20"), "New job: a range with a break is explained (where)");
        ok(note.includes("The 2 continuous segments are given to the design model as separate chains") && note.includes("10-13, 20."), "New job: the page says that the segments become separate chains and lists them");
        ok(!(await evalJs(`document.body.innerText`)).includes("cannot be started") && !(await evalJs(`document.getElementById('start-job').disabled`)), "New job: a selection with a break is not refused; Start is enabled");
        ok((await evalJs(`document.body.innerText`)).includes("1 break (residues missing from the file)"), "New job: the chain table says that the chain has a break");
        ok((await evalJs(`document.querySelector('.recipe').textContent`)).includes("given to the model as 2 separate chains (10-13, 20)"), "New job: the recipe card says that the target goes to the model as 2 separate chains");
        await evalJs(`[...document.querySelectorAll('.segments-note button')].find((b) => b.textContent === 'only 10-13').click()`);
        await settle(400);
        ok((await evalJs(`document.querySelector('[aria-label="residue range of chain A"]').value`)) === "10-13" && !(await evalJs(`document.body.innerText`)).includes("residues are missing from the file between"), "New job: the button 'only 10-13' sets the range to that segment and the note goes away");
        await typeInto('[aria-label="residue range of chain A"]', "10-13");
        await settle(400);
        // what is not chosen (chain B here) is drawn slightly transparent; what is chosen is not
        ok((await evalJs(`(() => { const v = document.querySelector('.viewer-canvas').v3d; const o = v.selectedAtoms({ chain: 'B' })[0].style.cartoon.opacity; const t = v.selectedAtoms({ chain: 'A', resi: 11 })[0].style.cartoon.opacity; return o > 0.2 && o < 0.8 && (t === undefined || t === 1); })()`)), "New job: the chain that is not chosen is slightly transparent and the chosen residues are not");
        ok((await evalJs(`document.querySelector('.new-grid .seq-chain').textContent`)) === "Chain A (5 residues)", "New job: the strip shows the chosen range (10, 11, 12, 12A, 13)");
        await typeInto("#hotspot-residues", "A:10");
        await waitFor(q("fieldset.atoms"), "hotspot atoms");
        ok((await evalJs(`document.querySelector('fieldset.atoms legend').textContent`)).startsWith("Ala 10, chain A"), "New job: the atoms of the hotspot residue are listed with the residue's name");
        ok((await evalJs(q("fieldset.atoms input[type=checkbox]"))) === 5, "New job: every atom of the residue (N, CA, C, O, CB) can be ticked");
        ok(/^\s*[A-Z0-9]+\s+\d+\.\d\s*$/.test(await evalJs(`document.querySelector('fieldset.atoms label.atom').textContent`)), "New job: each atom is followed by its SASA as a bare number, with no label or unit");
        ok((await evalJs(`document.querySelector('.step:has(fieldset.atoms)').innerText`)).includes("SASA), measured in Å², is shown next to the atom names for each hotspot residue"), "New job: the sentence above the atoms says that the numbers are SASA in Å²");
        const flagged0 = await evalJs(`document.querySelectorAll('fieldset.atoms input:checked').length`);
        ok(flagged0 >= 1 && flagged0 <= 3, "New job: the default rule flags at most three atoms (" + flagged0 + ")");
        await click("fieldset.atoms input[type=checkbox]");
        ok((await evalJs(`document.querySelector('fieldset.atoms legend').textContent`)).includes("edited by hand"), "New job: a hand-edited residue says so");
        await evalJs(`(() => { const s = document.getElementById('hotspot-rule'); s.value = 'exposed_all'; s.dispatchEvent(new Event('change')); })()`);
        await waitFor(`!document.querySelector('fieldset.atoms legend').textContent.includes('edited by hand') && document.querySelectorAll('fieldset.atoms input:checked').length >= ${flagged0}`, "rule change resets the hand edits");
        ok(true, "New job: choosing another rule starts again from the rule");
        await typeInto("#hotspot-residues", "A:99");
        await waitFor(`document.querySelector('.error[role=alert]')`, "message for a residue that is not in the file");
        ok((await evalJs(`document.querySelector('#start-job').disabled`)), "New job: a hotspot that cannot be used keeps Start disabled");
        await typeInto("#hotspot-residues", "10, 11");   // one chain is the target: the numbers alone are enough
        await waitFor(`document.querySelectorAll('fieldset.atoms').length === 2`, "hotspot atoms of two residues given by number only");
        ok((await evalJs(`document.querySelector('fieldset.atoms legend').textContent`)).startsWith("Ala 10, chain A"), "New job: hotspot residues given as plain numbers work when one chain is the target");
        ok((await evalJs(`document.querySelector('label[for=hotspot-residues]').textContent`)).includes("for example 76, 77, 79 (add the chain, for example A:56, B:20, when more than one chain is the target)"), "New job: the hotspot label says that numbers are enough and when the chain is needed");
        await typeInto("#hotspot-residues", "A:10");
        await waitFor(q("fieldset.atoms"), "hotspot atoms again");
        await typeInto('.step input[type=text][value="50-120"]', "50-60");
        // the number of designs: a number field with arrows and limits; too large a number is refused by the page and does not build anything
        ok((await evalJs(`document.querySelector('.step input[type=number]').value`)) === "8", "New job: the default number of designs is 8");
        ok((await evalJs(`(() => { const e = document.querySelector('.step input[type=number]'); return [e.min, e.max, e.step].join(',') })()`)) === "1,20,1", "New job: the number of designs is a number field with limits 1 to 20 and step 1");
        await typeInto('.step input[type=number]', "1000000000");
        await settle(300);
        ok((await evalJs(`document.getElementById('start-job').disabled`)) && (await evalJs(`document.body.innerText`)).includes("from 1 to 20"), "New job: 1000000000 designs keeps Start disabled and the page answers with the limit");
        await evalJs(`document.querySelector('.step input[type=number]').dispatchEvent(new Event('change', { bubbles: true }))`);
        ok((await evalJs(`document.querySelector('.step input[type=number]').value`)) === "20", "New job: a number above the limit is set back to 20 when the field is left");
        await evalJs(`document.querySelector('.step input[type=number]').stepUp()`);
        await typeInto('.step input[type=number]', "21");
        await evalJs(`document.querySelector('.step input[type=number]').dispatchEvent(new Event('change', { bubbles: true }))`);
        ok((await evalJs(`document.querySelector('.step input[type=number]').value`)) === "20", "New job: 21 becomes 20");
        await typeInto('.step input[type=number]', "1");
        await settle(800);
        await noVerdict("new job page (service)");
        await shot("12-live-new-job");
        const recipeNew = await evalJs(`document.querySelector('.job-side .recipe').textContent`);
        ok(recipeNew.includes("50-60 residues") && recipeNew.includes("Hotspot") && recipeNew.includes("A 10:") && recipeNew.includes("What leaves this computer"), "New job: the recipe card shows the exact input and what leaves the computer");
        await waitFor(`!document.getElementById('start-job').disabled`, "Start enabled");
        await click("#start-job");
        await waitFor(`/^#\\/job\\/j\\d/.test(location.hash)`, "navigate to the new job");
        ok(true, "New job: Start puts the job in the queue and opens its page");
        // the stand-in runner crashes: the page follows the job to its failed state and offers to run it again
        await waitFor(`document.querySelector('.notice-card .chip-failed')`, "failed job", 30000);
        const stopped = await evalJs(`document.querySelector('.notice-card').textContent`);
        ok(stopped.includes("Run again with the same inputs") && stopped.length > 80, "service: the page follows a job to its end and says what happened (" + stopped.slice(0, 60).replace(/\s+/g, " ") + "…)");
        ok((await evalJs(`!!document.querySelector('.notice-card #download-full-log')`)), "service: the message of a stopped job offers the full log too");
        ok((await evalJs(`document.querySelector('.notice-card').textContent`)).startsWith("failed"), "service: the state of a failed job is said once, by the chip (" + (await evalJs(`document.querySelector('.notice-card p').textContent`)).slice(0, 50) + ")");
        await shot("13-live-failed");
        await setMode("hang");
        const failedHash = await evalJs(`location.hash`);
        await evalJs(`[...document.querySelectorAll('.notice-card button')].find((b) => b.textContent.startsWith('Run again')).click()`);
        await waitFor(`location.hash !== ${JSON.stringify(failedHash)} && /^#\\/job\\/j\\d/.test(location.hash)`, "navigate to the rerun");
        await waitFor(`document.querySelector('.chip-running')`, "running job");
        ok((await evalJs(`document.body.innerText`)).includes("Designs finished so far: 0"), "service: a running job says how many designs are finished");
        ok((await evalJs(`!!document.querySelector('#download-full-log')`)), "service: a running job offers its full log (it is made from what exists so far)");
        await shot("14-live-running");
        await goLive("#/jobs", `${q("tr[data-job]")} === 3`, "jobs after two submissions");
        const chips = await evalJs(`[...document.querySelectorAll('tr[data-job] .chip')].map((e) => e.textContent).sort().join(',')`);
        ok(chips === "done,failed,running", "service: Jobs shows done, failed and running (" + chips + ")");
        ok((await evalJs(`document.querySelector('tr[data-job] a').getAttribute('href')`)).startsWith("#/job/j"), "service: newest job first");
        await shot("15-live-jobs-after");
        // ---- the results arrive while the job runs; the stop button
        const post = (route, fields) => fetch(`${liveBase}${route}`, { method: "POST", body: new URLSearchParams(fields) }).then((r) => r.json());
        const rows = () => evalJs(`[...document.querySelectorAll('table.designs tbody tr')].map((r) => r.children[1].textContent + ':' + r.dataset.design).join(' ')`);
        const clickText = (sel, start) => evalJs(`[...document.querySelectorAll(${JSON.stringify(sel)})].find((b) => b.textContent.startsWith(${JSON.stringify(start)})).click()`);
        // (1) a job of the worker, still without a design: the page of a running job; then its first design arrives and the page turns into the results page
        const hangId = (await evalJs(`document.querySelector('tr[data-job] a').getAttribute('href')`)).replace("#/job/", "");
        const queuedForm = new FormData();
        queuedForm.append("target", "A:10-13"); queuedForm.append("binder_length", "50-60"); queuedForm.append("seed", "101");
        queuedForm.append("file", new Blob([fs.readFileSync(info.upload)]), "t.cif");
        const queuedId = (await (await fetch(`${liveBase}/api/jobs`, { method: "POST", body: queuedForm })).json()).id;   // waits behind the running job
        await goLive(`#/job/${hangId}`, `document.querySelector('#run-card')`, "page of the running job");
        ok(!(await evalJs(`document.body.innerText`)).includes("when the whole job is done"), "live: no sentence says that the designs appear only when the whole job is done");
        ok((await evalJs(q("table.designs tbody tr"))) === 0, "live: with no design finished there is no table yet");
        ok((await evalJs(`!!document.querySelector('#stop-job')`)), "live: a running job has a stop button");
        await post("/_test/add-design", { job: hangId });
        await waitFor(`${q("table.designs tbody tr")} === 1 && document.querySelector('#run-card')`, "the first design appears on the page", 20000);
        ok(true, "live: the first finished design appears and the page becomes the results page, with the running card still on top");
        ok((await evalJs(`document.querySelector('#run-card').textContent`)).includes("Designs finished so far: 1"), "live: the card counts the finished designs");
        await post("/_test/add-design", { job: hangId });
        await waitFor(`${q("table.designs tbody tr")} === 2`, "the second design appears", 20000);
        // the reader selects the second design and sorts by a metric: both must survive the arrival of the next design
        await evalJs(`document.querySelectorAll('table.designs tbody tr')[1].click()`);
        const picked = await evalJs(`document.querySelector('table.designs tbody tr[aria-selected=true]').dataset.design`);
        await clickText('.th-btn', 'Mean interface PAE');
        await clickText('.th-btn', 'Mean interface PAE');   // descending
        const sortLabel = await evalJs(`document.querySelector('table.designs thead th[aria-sort=descending] .th-btn').textContent`);
        await post("/_test/add-design", { job: hangId });
        await waitFor(`${q("table.designs tbody tr")} === 3`, "the third design appears", 20000);
        ok((await evalJs(`document.querySelector('table.designs tbody tr[aria-selected=true]').dataset.design`)) === picked, "live: a new design does not take the selection (" + picked + ")");
        ok((await evalJs(`document.querySelector('table.designs thead th[aria-sort=descending] .th-btn').textContent`)) === sortLabel, "live: the sort chosen by the reader is kept when a design arrives (" + sortLabel.trim() + ")");
        await clickText('.th-btn', 'No.');
        ok((await evalJs(`[...document.querySelectorAll('table.designs tbody tr')].map((r) => r.children[1].textContent).join(',')`)) === "1,2,3", "live: sorting by No. gives the order of making, 1 to 3 (arrival order, no ranking)");
        await shot("16-live-results-arriving");
        // the stop button asks first, then stops; the finished designs stay
        await click("#stop-job");
        const ask = await evalJs(`document.querySelector('.stop-control').textContent`);
        ok(ask.includes("3 designs that are finished stay") && ask.includes("The call in progress is lost"), "stop: the question says what is lost and what stays (" + ask.slice(0, 70) + "…)");
        await click("#stop-job-keep");
        ok((await evalJs(`!!document.querySelector('#stop-job')`)) && (await evalJs(`!!document.querySelector('.chip-running')`)), "stop: 'No, keep it running' goes back and the job still runs");
        await click("#stop-job");
        await click("#stop-job-confirm");
        await waitFor(`document.querySelector('.notice-card .chip-stopped')`, "the stopped job", 20000);
        ok((await evalJs(q("table.designs tbody tr"))) === 3 && !(await evalJs(`!!document.querySelector('#run-card')`)), "stop: the stopped job keeps its 3 designs on the page and the running card is gone");
        const stoppedText = await evalJs(`document.querySelector('.notice-card').textContent`);
        ok(stoppedText.includes("Stopped on request") && stoppedText.includes("Run again with the same inputs") && stoppedText.includes("Download the full log"), "stop: the message says that it was stopped on request and offers to run it again and the full log");
        await shot("17-live-stopped-with-designs");
        // (2) the job that was waiting now runs (the worker took the next one); it is stopped while it is still waiting? it is not any more: stop it through its own page, with no design
        await goLive(`#/job/${queuedId}`, `document.querySelector('#run-card')`, "page of the next job");
        ok((await evalJs(`document.querySelector('#stop-job')`)) != null, "stop: the next job has its stop button");
        await click("#stop-job"); await click("#stop-job-confirm");
        await waitFor(`document.querySelector('.notice-card .chip-stopped')`, "the second stopped job", 20000);
        ok(true, "stop: a job without any design can be stopped; it shows the message of a stopped job");
        // (3) a job that the worker does not own, shown as running with two designs: designs arrive, then it ends; nothing is lost on the page
        await post("/_test/make-running", { job: "jlive", n: "2" });
        await goLive("#/job/jlive", `${q("table.designs tbody tr")} === 2 && document.querySelector('#run-card')`, "results page of a running job with two designs");
        ok((await rows()) === "1:seed101 2:seed102", "live: two designs, numbered in the order of making (" + (await rows()) + ")");
        await post("/_test/add-design", { job: "jlive" });
        await waitFor(`${q("table.designs tbody tr")} === 3`, "the third design of jlive", 20000);
        ok((await rows()) === "1:seed101 2:seed102 3:seed103", "live: the new design is added at the end, number 3 (" + (await rows()) + ")");
        ok((await evalJs(`document.querySelector('.lead').textContent`)).includes("so far"), "live: the page says that the list is not complete yet");
        await post("/_test/end-job", { job: "jlive", status: "done" });
        await waitFor(`!document.querySelector('#run-card') && document.querySelector('#download-full-log')`, "the job ends", 20000);
        ok((await evalJs(q("table.designs tbody tr"))) === 3 && !(await evalJs(`document.querySelector('.lead').textContent`)).includes("so far"), "live: when the job ends the card goes, the full log is offered and the designs stay");
        await goLive("#/jobs", `${q("tr[data-job]")} >= 4`, "jobs list with stopped jobs");
        ok((await evalJs(`[...document.querySelectorAll('tr[data-job] .chip')].filter((e) => e.textContent === 'stopped').length`)) === 2, "stop: the Jobs list shows the two stopped jobs");
        // Help, Learn and Tutorial work the same with the service
        await goLive("#/learn/describing-structures", `document.querySelector('#describing-structures table')`, "learn (service)");
        ok(true, "service: Learn chapters load");
      } finally {
        svc.stdin.end();
        await new Promise((r) => { svc.on("exit", r); setTimeout(r, 15000); });
        liveBase = null;
      }
    }
  }
  if (want("auth")) {
    // the hosted version: the sign-in is on, against a stand-in for Hugging Face (tests/live_server.py --auth)
    const py = process.env.ESM_PY || "/home/brandani/anaconda3/envs/esm-env/bin/python";
    if (!fs.existsSync(py)) console.log("skip auth: no esm-env Python at " + py + " (set ESM_PY)");
    else {
      const svc = spawn(py, ["-I", path.join(repo, "tests", "live_server.py"), "--auth"], { stdio: ["pipe", "pipe", "inherit"] });
      let seen = "";
      const info = await new Promise((res, rej) => {
        svc.stdout.on("data", (d) => { seen += d; const m = seen.match(/PORT (\d+) UPLOAD (\S+) DESIGN (\S+) PROVIDER (\d+)/); if (m) res({ port: m[1], upload: m[2], design: m[3], provider: m[4] }); });
        svc.on("exit", () => rej(new Error("the test service exited"))); setTimeout(() => rej(new Error("the test service did not start")), 30000);
      });
      liveBase = `http://127.0.0.1:${info.port}`; providerBase = `http://127.0.0.1:${info.provider}`;
      const goAuth = async (hash, readyExpr, what) => {
        await send("Page.navigate", { url: `${liveBase}/web/index.html${hash}` });
        await waitFor(`document.readyState === 'complete'`, "load");
        await waitFor(readyExpr, what);
      };
      const click = (sel) => evalJs(`document.querySelector(${JSON.stringify(sel)}).click()`);
      const asProfile = (name) => fetch(`${providerBase}/_test/profile`, { method: "POST", body: new URLSearchParams({ name }) });
      try {
        // signed out: the page is open, the pages that need the service say what to do
        await goAuth("#/new", `document.getElementById('sign-in-card')`, "sign-in card on New job");
        ok((await evalJs(`document.getElementById('banner')`)) === null, "hosted: no banner at the top of the page");
        ok((await evalJs(`document.getElementById('foot').textContent`)).includes("kept on its disk until the Space goes to sleep or restarts"), "hosted: the footer says that an uploaded file is kept on the server's disk");
        ok((await evalJs(`document.getElementById('sign-in') !== null && document.getElementById('who') === null`)), "hosted: the top bar offers the sign-in");
        ok((await evalJs(`!document.getElementById('upload')`)), "hosted: signed out, the New job form is not shown");
        await noVerdict("sign-in card");
        await shot("16-auth-signed-out");
        ok((await evalJs(`fetch('/api/jobs').then((r) => r.status)`)) === 401 && (await evalJs(`fetch('/data/index.json').then((r) => r.status)`)) === 401, "hosted: the API and the job data answer 401 to a person who is not signed in");
        await goAuth("#/jobs", `document.getElementById('sign-in-card') && document.querySelector('table.designs')`, "jobs signed out");
        ok((await evalJs(`document.querySelectorAll('table.designs tbody tr').length`)) >= 4, "hosted: signed out, the Jobs page still lists the demo jobs");
        await goAuth("#/learn/the-problem", `document.querySelector('#the-problem')`, "learn signed out");
        ok(true, "hosted: Learn is open without a sign-in");
        // inside another page (the Hugging Face page of a Space) no sign-in cookie is kept: the card and the top bar offer the app's own tab instead of a button that would fail
        await send("Page.navigate", { url: `${liveBase}/_test/frame` });
        await waitFor(`document.readyState === 'complete'`, "frame page");
        const inner = `document.getElementById('f').contentDocument`;
        await waitFor(`${inner} && ${inner}.getElementById('sign-in-card') && ${inner}.querySelector('#account a')`, "sign-in card inside a frame", 30000);
        ok((await evalJs(`${inner}.querySelectorAll('a.sign-in-own-tab').length`)) === 2 && (await evalJs(`${inner}.getElementById('sign-in')`)) === null && (await evalJs(`${inner}.querySelector('#sign-in-card button')`)) === null,
           "hosted, inside another page: the card and the top bar offer a link to the app's own tab, not a sign-in button");
        ok((await evalJs(`(() => { const a = ${inner}.querySelector('#sign-in-card a.sign-in-own-tab'); return a.target === '_blank' && a.href.includes('signin=1') && a.href.includes('/web/index.html') && a.href.endsWith('#/new'); })()`)), "hosted, inside another page: the link opens a new tab on the same address with signin=1 and the page the person was on");
        // a person who is not on the list is refused with a sentence and gets nothing
        await asProfile("stranger");
        await goAuth("#/new", `document.getElementById('sign-in')`, "sign-in button");
        await click("#sign-in");
        await waitFor(`location.pathname.includes('/oauth/huggingface/callback')`, "answer page");
        const refusal = await evalJs(`document.body.innerText`);
        ok(refusal.includes("not on the list"), "hosted: an account that is not on the list is refused with a sentence (" + refusal.slice(0, 80).replace(/\s+/g, " ") + ")");
        ok((await evalJs(`fetch('/api/me').then((r) => r.json()).then((j) => j.signed_in)`)) === false, "hosted: the refused person is not signed in");
        // a person on the list: back to the page they were on
        await asProfile("prof");
        await goAuth("#/new", `document.getElementById('sign-in')`, "sign-in button again");
        await click("#sign-in");
        await waitFor(`document.getElementById('who') && location.hash === '#/new'`, "signed in and back on New job", 30000);
        ok((await evalJs(`document.getElementById('who').textContent`)) === "Signed in as prof", "hosted: the top bar says who is signed in");
        await waitFor(`document.getElementById('upload')`, "New job form");
        const lead = await evalJs(`document.body.innerText`);
        ok(lead.includes("The job runs on the server of this app") && lead.includes("Where the data go") && !lead.includes("What leaves this computer"), "hosted: New job says that the job runs on the server and where the data go");
        await shot("17-auth-signed-in");
        ok((await evalJs(`fetch('/api/jobs').then((r) => r.status)`)) === 200, "hosted: signed in, the API answers");
        await goAuth("#/jobs", `document.querySelector('tr[data-job]')`, "jobs signed in");
        ok((await evalJs(`document.getElementById('sign-in-card')`)) === null, "hosted: signed in, the Jobs page lists the jobs of the app and has no sign-in card");
        ok((await evalJs(`(() => { const n = document.querySelector('.keep-notice'); return !!n && n.textContent.includes('Download each job as one zip file'); })()`)), "hosted: the Jobs page says that the server erases its jobs when it sleeps or restarts, and to download them");
        // sign out
        await click("#sign-out");
        await waitFor(`document.getElementById('sign-in') && location.pathname === '/web/index.html'`, "signed out again");
        ok((await evalJs(`fetch('/api/jobs').then((r) => r.status)`)) === 401, "hosted: after signing out the API is closed again");
        // the own tab opened by that link goes to Hugging Face at once (and the signin=1 is removed from the address), then back to the page the person was on
        await goAuth("?signin=1#/new", `document.getElementById('who') && location.hash === '#/new'`, "signed in by the own-tab link", 30000);
        ok((await evalJs(`location.search`)) === "" && (await evalJs(`document.getElementById('who').textContent`)) === "Signed in as prof", "hosted: the own tab started the sign-in by itself and came back signed in, without signin=1 in the address");
        await click("#sign-out");
        await waitFor(`document.getElementById('sign-in')`, "signed out again (own tab)");
        // a user name on the list needs no verified e-mail address
        await asProfile("named");
        await goAuth("#/new", `document.getElementById('sign-in')`, "sign-in button (named)");
        await click("#sign-in");
        await waitFor(`document.getElementById('who')`, "signed in by user name", 30000);
        ok((await evalJs(`document.getElementById('who').textContent`)) === "Signed in as teacher", "hosted: a user name on the list is let in without a verified e-mail address");
      } finally {
        svc.stdin.end();
        await new Promise((r) => { svc.on("exit", r); setTimeout(r, 15000); });
        liveBase = null; providerBase = null;
      }
    }
  }
  if (want("start")) {
    // (a) opened as a file: scripts are blocked, so the explanation must appear
    await send("Page.navigate", { url: `file://${repo}/web/index.html` });
    await waitFor(`document.readyState === 'complete'`, "file load");
    await settle(3600);
    const sh = await evalJs(`(() => { const e = document.querySelector('.start-help'); return e ? { opacity: getComputedStyle(e).opacity, text: e.innerText } : null; })()`);
    ok(sh && sh.opacity === "1" && sh.text.includes("python3 -m http.server 8000") && sh.text.includes("file://"), "opened as a file: the page explains why it is empty and how to start it");
    await shot("08-opened-as-file");
    // (b) the repository root opens the page
    await send("Page.navigate", { url: `${base}/` });
    await waitFor(`location.pathname === '/web/index.html' && document.querySelector('#nav a.on') && document.querySelector('#nav a.on').textContent === 'New job'`, "redirect from the repository root");
    ok(true, "the repository root redirects to web/index.html and the page starts");
    // (c) a server started inside web/ cannot see data/: the error must say what to do
    const inner = makeServer(path.join(repo, "web"));
    await new Promise((r) => inner.listen(0, "127.0.0.1", r));
    await send("Page.navigate", { url: `http://127.0.0.1:${inner.address().port}/index.html` });
    await waitFor(`document.querySelector('.card.error h1')`, "start error");
    const t = await evalJs(`document.querySelector('.card.error').innerText`);
    ok(t.includes("The page could not start") && t.includes("python3 -m http.server 8000") && t.includes("web/"), "server started inside web/: the error says to start it in the repository folder");
    await shot("09-server-inside-web");
    inner.close();
    // (d) the new main.js with an older backend.js, as in a browser that kept an old file: the error names the likely cause and the cure
    const mix = fs.mkdtempSync(path.join(os.tmpdir(), "mixed-"));
    fs.cpSync(path.join(repo, "web"), path.join(mix, "web"), { recursive: true });
    fs.symlinkSync(path.join(repo, "data"), path.join(mix, "data"));
    const bj = path.join(mix, "web", "js", "backend.js");
    const old = fs.readFileSync(bj, "utf8").replace(/^\s*reference\(\).*$/gm, "");
    ok(old !== fs.readFileSync(bj, "utf8"), "mixed versions: the test copy of backend.js really lacks reference()");
    fs.writeFileSync(bj, old);
    const mixed = makeServer(mix);
    await new Promise((r) => mixed.listen(0, "127.0.0.1", r));
    await send("Page.navigate", { url: `http://127.0.0.1:${mixed.address().port}/web/index.html` });
    await waitFor(`document.querySelector('.card.error h1')`, "start error with mixed versions");
    const t2 = await evalJs(`document.querySelector('.card.error').innerText`);
    ok(t2.includes("backend.reference is not a function") && t2.includes("older copy of a page file") && t2.includes("Ctrl+Shift+R"), "mixed versions: the error says that the browser probably holds an older file and to press Ctrl+Shift+R");
    await shot("09b-mixed-versions");
    mixed.close();
  }
} catch (e) {
  console.log("FAIL " + e.message);
  if (consoleMsgs.length) console.log("  console during the run:\n    " + [...new Set(consoleMsgs)].slice(0, 10).join("\n    "));
  if (failedReq.length) console.log("  failed requests: " + failedReq.join(", "));
  try { console.log("  page state: " + JSON.stringify(await evalJs(`({ hash: location.hash, threeDmol: typeof window.$3Dmol, viewerHtml: (document.querySelector('.viewer-canvas') || {}).innerHTML?.slice(0, 300), status: (document.querySelector('.viewer-status') || {}).textContent, h1: (document.querySelector('h1') || {}).textContent })`))); } catch { /* page not available */ }
  bad++;
  try { await shot("failure"); } catch { /* ignore */ }
}
if (consoleMsgs.length) console.log("console messages seen:\n    " + [...new Set(consoleMsgs)].join("\n    "));
console.log(`${bad} problems; ${requests.length} requests served; screenshots in ${outDir}`);
ws.close(); server.close();
const exited = new Promise((r) => chrome.on("exit", r));
chrome.kill();
await Promise.race([exited, new Promise((r) => setTimeout(r, 5000))]);
try { fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 }); } catch (e) { console.log("note: could not remove the temporary Chrome profile " + profile); }
process.exit(bad ? 1 : 0);
