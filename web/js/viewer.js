// 3D viewer for one design: target (grey), designed binder (orange), hotspot residues (blue), optional contact residues and the
// predicted complex (ESMFold2-Fast) placed on the design by superposing the targets. Drawing is done by 3Dmol.js (vendored, BSD-3-Clause).
import { h, parsePdb, parseCif, placePrediction, contactResidues, RAMP, rampHex } from "./util.js";

const OTHER_OPACITY = 0.45;
const COL = { other: "#a8a8a8", target: "#b3b3b3", binder: "#f47230", hotspot: "#257de0", predicted: "#00b894", contact: "#666666" };
// confidence ramp: one blue hue, light = lower value (single-hue magnitude scale, no good/bad colours)
const ramp = (v) => parseInt(rampHex(v, 0.5, 1.0).slice(1), 16);

// Viewers whose page has been left must give their WebGL context back: a browser allows only a few at a time, and a viewer that is
// still alive in a removed element keeps rendering and makes WebGL log warnings (found in the browser test). main.js calls this after each page change.
const live = new Set();
export function releaseDetachedViewers() {
  for (const r of [...live]) if (!r.canvas.isConnected) { r.destroy(); live.delete(r); }
}

export function createViewer(backend, { height = 380, targetOnly = false } = {}) {
  const canvas = h("div", { class: "viewer-canvas", style: `height:${height}px` });
  const opt = { hotspot: true, contacts: false, predicted: false, plddt: false };
  const legend = h("ul", { class: "legend" });
  const status = h("p", { class: "viewer-status", "aria-live": "polite" });
  const box = (key, text, onChange) => {
    const input = h("input", { type: "checkbox", ...(opt[key] ? { checked: true } : {}) });
    input.addEventListener("change", () => { opt[key] = input.checked; (onChange || draw)(); });
    return h("label", { class: "check" }, input, " ", text);
  };
  const plddtBox = box("plddt", "colour the predicted binder by pLDDT");
  plddtBox.hidden = true;
  const el = h("div", { class: "viewer" }, canvas,
    h("div", { class: "viewer-controls" },
      box("hotspot", "hotspot residues"), ...(targetOnly ? [] : [box("contacts", "contact residues (4.5 Å)"),
      box("predicted", "predicted complex (ESMFold2-Fast), placed on the design by the target", () => { plddtBox.hidden = !opt.predicted; draw(); }), plddtBox]),
      h("button", { type: "button", class: "small", onclick: () => { if (v) { v.zoomTo(); v.render(); } } }, "reset view")),
    legend, status);

  let v = null, cur = null, token = 0, framed = false;
  const placed = new Map();
  const onResize = () => { if (v && canvas.isConnected) { v.resize(); v.render(); } };
  function destroy() {
    token++; // late results of an unfinished draw are dropped
    window.removeEventListener("resize", onResize);
    if (v) {
      try { v.destroy(); } catch (e) { /* nothing more to release */ } // 3Dmol's own teardown: stops its observers and frees its WebGL resources
      v = null;
      canvas.replaceChildren();
    }
  }
  live.add({ canvas, destroy });

  function init() {
    if (v) return true;
    try {
      if (!window.$3Dmol) throw new Error("3Dmol.js did not load");
      v = window.$3Dmol.createViewer(canvas, { backgroundColor: "white", antialias: true });
      window.addEventListener("resize", onResize);
      canvas.v3d = v; // handle for the tests
      return true;
    } catch (e) {
      status.textContent = "The 3D viewer could not start (" + (e && e.message ? e.message : String(e)) + "). It needs a browser with WebGL; the table and plots still work.";
      return false;
    }
  }

  async function draw() {
    if (!cur) return;
    const my = ++token;
    const { job, design } = cur;
    status.textContent = "";
    const pdb = await backend.designPdb(design);
    const atoms = parsePdb(pdb);
    let pred = null;
    if (opt.predicted) {
      try {
        if (!placed.has(design.id)) {
          const cif = await backend.predictedCif(design);
          placed.set(design.id, placePrediction(atoms, parseCif(cif), design.esm.residues, design.esm.plddt));
        }
        pred = placed.get(design.id);
      } catch (e) { status.textContent = "The predicted structure could not be placed: " + e.message; }
    }
    if (my !== token || !canvas.isConnected) return; // a newer request replaced this one, or the page was left meanwhile
    // The 3Dmol viewer is created only now, with all data in hand: its observers render once right after creation, and rendering an
    // empty scene makes WebGL log a warning (found in the browser test with a stack trace).
    if (!init()) return;
    v.removeAllModels();
    const m = v.addModel(pdb, "pdb");
    m.setStyle({ chain: "A" }, targetOnly ? {} : { cartoon: { color: COL.binder } });
    m.setStyle({ not: { chain: "A" } }, { cartoon: { color: COL.target } });
    const byChain = new Map();
    for (const hs of job.inputs.hotspots) byChain.set(hs.chain, [...(byChain.get(hs.chain) || []), hs.res_id]);
    if (opt.hotspot) for (const [chain, resi] of byChain) m.setStyle({ chain, resi }, { cartoon: { color: COL.hotspot }, stick: { color: COL.hotspot, radius: 0.22 } }, true);
    const contacts = opt.contacts ? contactResidues(atoms) : [];
    for (const [chain, resi] of contacts) m.setStyle({ chain, resi }, { stick: { color: COL.contact, radius: 0.12 } }, true);
    if (pred) {
      const pm = v.addModel(pred.pdb, "pdb");
      pm.setStyle({ not: { chain: "A" } }, {});
      pm.setStyle({ chain: "A" }, { cartoon: opt.plddt ? { colorfunc: (a) => ramp(a.b), opacity: 0.85 } : { color: COL.predicted, opacity: 0.8 } });
    }
    v.render(); // build the geometry first; zooming before it exists makes WebGL log a warning (3Dmol 3.0.0, found by experiment)
    if (!framed) { v.zoomTo(); framed = true; }
    canvas.dataset.atoms = String(v.selectedAtoms({}).length); // for the tests: how many atoms are in the scene
    legend.replaceChildren(
      ...[["target", "target", true], ["binder", "designed binder", !targetOnly], ["hotspot", "hotspot residues", opt.hotspot && job.inputs.hotspots.length > 0], ["contact", "contact residues of the design", opt.contacts && !targetOnly],
        ["predicted", "predicted binder (ESMFold2-Fast)", !!pred && !opt.plddt]]
        .filter((x) => x[2]).map(([k, t]) => h("li", {}, h("span", { class: "swatch", style: `background:${COL[k]}` }), " ", t)),
      ...(pred && opt.plddt ? [h("li", {}, h("span", { class: "swatch", style: `background:linear-gradient(90deg,${RAMP[0]},${RAMP[5]})` }), " predicted binder by pLDDT, 0.5 (light) to 1.0 (dark)")] : []));
  }

  return {
    el,
    async show(job, design) {
      const changed = !cur || cur.design.id !== design.id || cur.job.id !== job.id;
      cur = { job, design };
      if (changed) framed = false;
      await draw();
    },
    // the structure text actually shown, for tests
    get state() { return { opt: { ...opt }, shown: cur && cur.design.id }; },
  };
}

// A viewer for a structure file the user has just chosen (before any job exists): the chosen target residues grey, the rest of the file light, the hotspot residues blue.
// The file never leaves the browser here; the text is drawn by 3Dmol. Same lifecycle rules as above (the context is given back when the page is left).
export function createPreviewViewer({ height = 300 } = {}) {
  const canvas = h("div", { class: "viewer-canvas", style: `height:${height}px` });
  const status = h("p", { class: "viewer-status", "aria-live": "polite" });
  const legend = h("ul", { class: "legend" });
  let v = null, framed = false, last = null;
  const el = h("div", { class: "viewer" }, canvas,
    h("div", { class: "viewer-controls" }, h("button", { type: "button", class: "small", onclick: () => { if (v) { v.zoomTo(); v.render(); } } }, "reset view")), legend, status);
  const onResize = () => { if (v && canvas.isConnected) { v.resize(); v.render(); } };
  function destroy() {
    window.removeEventListener("resize", onResize);
    if (v) { try { v.destroy(); } catch (e) { /* nothing more to release */ } v = null; canvas.replaceChildren(); }
  }
  live.add({ canvas, destroy });
  return {
    el,
    // text: the file; format "pdb" or "cif"; target: [{chain, from, to}] (numbers as in the file); hotspots: [{chain, resi}]
    show(text, format, { target = [], hotspots = [] } = {}) {
      if (!canvas.isConnected) { last = [text, format, { target, hotspots }]; return; }
      last = null;
      if (!v) {
        try {
          if (!window.$3Dmol) throw new Error("3Dmol.js did not load");
          v = window.$3Dmol.createViewer(canvas, { backgroundColor: "white", antialias: true });
          window.addEventListener("resize", onResize);
          canvas.v3d = v;
        } catch (e) { status.textContent = "The 3D viewer could not start (" + e.message + "). It needs a browser with WebGL; everything else on this page still works."; return; }
      }
      v.removeAllModels();
      const m = v.addModel(text, format);
      m.setStyle({}, { cartoon: { color: COL.other, opacity: OTHER_OPACITY } });   // what is not chosen stays visible but slightly transparent, so that the chosen residues stand out
      for (const t of target) m.setStyle({ chain: t.chain, resi: `${t.from}-${t.to}` }, { cartoon: { color: COL.target } });
      for (const x of hotspots) m.setStyle({ chain: x.chain, resi: x.resi }, { cartoon: { color: COL.hotspot }, stick: { color: COL.hotspot, radius: 0.22 } }, true);
      v.render();
      if (!framed) { v.zoomTo(); framed = true; }
      canvas.dataset.atoms = String(v.selectedAtoms({}).length);
      legend.replaceChildren(...[[COL.other, "chains and residues you did not choose (slightly transparent)", OTHER_OPACITY], [COL.target, "target residues you chose"], ...(hotspots.length ? [[COL.hotspot, "hotspot residues"]] : [])]
        .map(([c, t, o]) => h("li", {}, h("span", { class: "swatch", style: `background:${c}${o ? `;opacity:${o}` : ""}` }), " ", t)));
    },
    reset() { framed = false; },
    // call once the element is on the page (a viewer drawn into a detached element has no size)
    mounted() { if (last) this.show(...last); },
  };
}
