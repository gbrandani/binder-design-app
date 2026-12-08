// Small helpers: DOM, number formatting, structure-file parsing and superposition.
// Nothing here touches the network. The structure functions run in the browser and in Node (tests/superposition_check.mjs).

// ---------- DOM ----------
export function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  fill(e, attrs, kids);
  return e;
}
export function s(tag, attrs, ...kids) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  fill(e, attrs, kids);
  return e;
}
function fill(e, attrs, kids) {
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") e.setAttribute("class", v);
    else if (k.startsWith("on") && typeof v === "function") e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : String(v));
  }
  for (const c of kids.flat(Infinity)) {
    if (c == null || c === false) continue;
    e.append(c.nodeType ? c : document.createTextNode(String(c))); // text only: names and messages are data, never markup
  }
}

// ---------- numbers ----------
export function fmt(v, digits = 2) {
  if (v == null || Number.isNaN(v)) return "n/a";
  if (Number.isInteger(v) && Math.abs(v) < 1e6) return String(v);
  return Number(v).toFixed(digits);
}
export function median(a) {
  const x = a.filter((v) => v != null).sort((p, q) => p - q);
  if (!x.length) return null;
  const m = x.length >> 1;
  return x.length % 2 ? x[m] : (x[m - 1] + x[m]) / 2;
}
export function niceTicks(lo, hi, count = 5) {
  if (!(hi > lo)) return [lo];
  const raw = (hi - lo) / count;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((t) => t >= raw);
  const out = [];
  for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + step * 1e-9; v += step) out.push(Math.round(v / step) * step);
  return out;
}

// ---------- one-hue magnitude ramp (light = lower, dark = higher; carries no good/bad meaning) ----------
export const RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#1b64be", "#0e3d7e"];
export function rampHex(v, lo, hi) {
  const t = Math.max(0, Math.min(1, (v - lo) / (hi - lo))) * (RAMP.length - 1);
  const i = Math.min(RAMP.length - 2, Math.floor(t)), f = t - i;
  const a = RAMP[i], b = RAMP[i + 1];
  const ch = (k) => Math.round(parseInt(a.slice(k, k + 2), 16) * (1 - f) + parseInt(b.slice(k, k + 2), 16) * f);
  return "#" + [1, 3, 5].map((k) => ch(k).toString(16).padStart(2, "0")).join("");
}

// ---------- structure files ----------
// An atom is {name, resn, chain, resi, x, y, z, b, elem}; a residue list keeps the order of the file.

export function parsePdb(text) {
  const atoms = [];
  for (const line of text.split("\n")) {
    if (!(line.startsWith("ATOM") || line.startsWith("HETATM"))) continue;
    atoms.push({
      name: line.slice(12, 16).trim(), resn: line.slice(17, 20).trim(), chain: line[21], resi: parseInt(line.slice(22, 26), 10),
      x: +line.slice(30, 38), y: +line.slice(38, 46), z: +line.slice(46, 54), b: +line.slice(60, 66), elem: line.slice(76, 78).trim(),
    });
  }
  return atoms;
}

export function parseCif(text) {
  const lines = text.split("\n");
  let i = 0;
  while (i < lines.length && !(lines[i].trim() === "loop_" && (lines[i + 1] || "").startsWith("_atom_site."))) i++;
  if (i >= lines.length) throw new Error("no _atom_site loop in the CIF text");
  const cols = [];
  for (i += 1; lines[i].startsWith("_atom_site."); i++) cols.push(lines[i].trim().slice(11));
  const ix = (n) => cols.indexOf(n);
  const need = ["label_atom_id", "label_comp_id", "label_asym_id", "label_seq_id", "Cartn_x", "Cartn_y", "Cartn_z"];
  for (const n of need) if (ix(n) < 0) throw new Error("CIF column missing: " + n);
  const iModel = ix("pdbx_PDB_model_num"), iB = ix("B_iso_or_equiv"), iE = ix("type_symbol");
  const atoms = [];
  for (; i < lines.length; i++) {
    const L = lines[i];
    if (!L || L[0] === "#" || L.startsWith("loop_") || L[0] === "_" || L.startsWith("data_")) break;
    const t = L.trim().split(/\s+/);
    if (iModel >= 0 && t[iModel] !== "1") continue;
    atoms.push({
      name: t[ix("label_atom_id")].replace(/"/g, ""), resn: t[ix("label_comp_id")], chain: t[ix("label_asym_id")], resi: parseInt(t[ix("label_seq_id")], 10),
      x: +t[ix("Cartn_x")], y: +t[ix("Cartn_y")], z: +t[ix("Cartn_z")], b: iB >= 0 ? +t[iB] : 0, elem: iE >= 0 ? t[iE] : "",
    });
  }
  return atoms;
}

// Residues in file order: [{chain, resi, resn, atoms: [...]}]
export function residuesOf(atoms) {
  const out = [];
  let key = null;
  for (const a of atoms) {
    const k = a.chain + "|" + a.resi;
    if (k !== key) { out.push({ chain: a.chain, resi: a.resi, resn: a.resn, atoms: [] }); key = k; }
    out[out.length - 1].atoms.push(a);
  }
  return out;
}
export function caOf(res) {
  const a = res.atoms.find((q) => q.name === "CA");
  if (!a) throw new Error(`no CA in residue ${res.chain}${res.resi}`);
  return [a.x, a.y, a.z];
}

export const AA3 = { ALA: "A", ARG: "R", ASN: "N", ASP: "D", CYS: "C", GLN: "Q", GLU: "E", GLY: "G", HIS: "H", ILE: "I", LEU: "L", LYS: "K", MET: "M", PHE: "F", PRO: "P", SER: "S", THR: "T", TRP: "W", TYR: "Y", VAL: "V" };

// ---------- superposition (Horn 1987, quaternion form) ----------
// Finds the rotation R and translation that move the points Q onto the points P with least squares error.
// Returns {apply(point) -> point, rmsd}.
export function superpose(P, Q) {
  const n = P.length;
  if (n !== Q.length || n < 3) throw new Error("superpose needs two equal point lists of at least 3 points");
  const cen = (X) => X.reduce((a, p) => [a[0] + p[0] / n, a[1] + p[1] / n, a[2] + p[2] / n], [0, 0, 0]);
  const pc = cen(P), qc = cen(Q);
  const S = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]; // S[a][b] = sum over points of q_a * p_b
  for (let k = 0; k < n; k++) for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) S[a][b] += (Q[k][a] - qc[a]) * (P[k][b] - pc[b]);
  const [Sxx, Sxy, Sxz] = S[0], [Syx, Syy, Syz] = S[1], [Szx, Szy, Szz] = S[2];
  const N = [
    [Sxx + Syy + Szz, Syz - Szy, Szx - Sxz, Sxy - Syx],
    [Syz - Szy, Sxx - Syy - Szz, Sxy + Syx, Szx + Sxz],
    [Szx - Sxz, Sxy + Syx, -Sxx + Syy - Szz, Syz + Szy],
    [Sxy - Syx, Szx + Sxz, Syz + Szy, -Sxx - Syy + Szz],
  ];
  const { values, vectors } = jacobi(N);
  let best = 0;
  for (let i = 1; i < 4; i++) if (values[i] > values[best]) best = i;
  const [q0, q1, q2, q3] = vectors.map((row) => row[best]);
  const R = [
    [q0 * q0 + q1 * q1 - q2 * q2 - q3 * q3, 2 * (q1 * q2 - q0 * q3), 2 * (q1 * q3 + q0 * q2)],
    [2 * (q1 * q2 + q0 * q3), q0 * q0 - q1 * q1 + q2 * q2 - q3 * q3, 2 * (q2 * q3 - q0 * q1)],
    [2 * (q1 * q3 - q0 * q2), 2 * (q2 * q3 + q0 * q1), q0 * q0 - q1 * q1 - q2 * q2 + q3 * q3],
  ];
  const apply = (p) => {
    const d = [p[0] - qc[0], p[1] - qc[1], p[2] - qc[2]];
    return [0, 1, 2].map((a) => R[a][0] * d[0] + R[a][1] * d[1] + R[a][2] * d[2] + pc[a]);
  };
  let ss = 0;
  for (let k = 0; k < n; k++) { const m = apply(Q[k]); ss += (m[0] - P[k][0]) ** 2 + (m[1] - P[k][1]) ** 2 + (m[2] - P[k][2]) ** 2; }
  return { apply, rmsd: Math.sqrt(ss / n) };
}
export function rmsd(P, Q) {
  let ss = 0;
  for (let k = 0; k < P.length; k++) ss += (P[k][0] - Q[k][0]) ** 2 + (P[k][1] - Q[k][1]) ** 2 + (P[k][2] - Q[k][2]) ** 2;
  return Math.sqrt(ss / P.length);
}

// Eigen decomposition of a small symmetric matrix by cyclic Jacobi rotations.
function jacobi(M) {
  const n = M.length;
  const A = M.map((r) => r.slice());
  const V = Array.from({ length: n }, (_, i) => Array.from({ length: n }, (_, j) => (i === j ? 1 : 0)));
  for (let sweep = 0; sweep < 100; sweep++) {
    let off = 0;
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) off += A[i][j] * A[i][j];
    if (off < 1e-24) break;
    for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) {
      if (Math.abs(A[p][q]) < 1e-30) continue;
      const theta = (A[q][q] - A[p][p]) / (2 * A[p][q]);
      const t = Math.sign(theta || 1) / (Math.abs(theta) + Math.sqrt(theta * theta + 1));
      const c = 1 / Math.sqrt(t * t + 1), sn = t * c;
      for (let k = 0; k < n; k++) { const akp = A[k][p], akq = A[k][q]; A[k][p] = c * akp - sn * akq; A[k][q] = sn * akp + c * akq; }
      for (let k = 0; k < n; k++) { const apk = A[p][k], aqk = A[q][k]; A[p][k] = c * apk - sn * aqk; A[q][k] = sn * apk + c * aqk; }
      for (let k = 0; k < n; k++) { const vkp = V[k][p], vkq = V[k][q]; V[k][p] = c * vkp - sn * vkq; V[k][q] = sn * vkp + c * vkq; }
    }
  }
  return { values: A.map((r, i) => r[i]), vectors: V };
}

// ---------- the predicted complex, placed on the design ----------
// designAtoms: atoms of design.pdb (binder = chain "A", target = the other chains). predAtoms: atoms of the predicted complex
// (target chains first, binder last, same residue order as `residues` of esmfold2.json: [[chain, resi, aa], ...]).
// Returns {pdb: PDB text of the predicted complex with the design's chain ids and residue numbers, moved so that its target
// lies on the design's target (least squares on C-alpha atoms); metrics recomputed from the structures, for checking}.
export function placePrediction(designAtoms, predAtoms, residues, plddt) {
  const dres = residuesOf(designAtoms);
  const pres = residuesOf(predAtoms);
  if (pres.length !== residues.length) throw new Error(`predicted residues ${pres.length} differ from the residue list ${residues.length}`);
  for (let i = 0; i < pres.length; i++) if (AA3[pres[i].resn] !== residues[i][2]) throw new Error("predicted residue type differs from the sequence at index " + i);
  const dTarget = dres.filter((r) => r.chain !== "A"), dBinder = dres.filter((r) => r.chain === "A");
  const nT = dTarget.length;
  if (dTarget.length + dBinder.length !== pres.length) throw new Error("design and prediction have different residue counts");
  const pTarget = pres.slice(0, nT), pBinder = pres.slice(nT);
  const ca = (rs) => rs.map(caOf);
  const onTarget = superpose(ca(dTarget), ca(pTarget)); // moves the prediction's target onto the design's target
  const onBinder = superpose(ca(dBinder), ca(pBinder));
  const check = {
    target_rmsd: onTarget.rmsd,
    binder_placement_rmsd: rmsd(ca(dBinder), ca(pBinder).map(onTarget.apply)),
    binder_fold_rmsd: onBinder.rmsd,
  };
  const out = [];
  let serial = 1;
  pres.forEach((r, i) => {
    const [chain, resi] = residues[i];
    for (const a of r.atoms) {
      const [x, y, z] = onTarget.apply([a.x, a.y, a.z]);
      const nm = a.name.length < 4 ? " " + a.name.padEnd(3) : a.name;
      out.push(
        "ATOM  " + String(serial++ % 100000).padStart(5) + " " + nm + " " + r.resn.padStart(3) + " " + chain + String(resi).padStart(4) + "    " +
        x.toFixed(3).padStart(8) + y.toFixed(3).padStart(8) + z.toFixed(3).padStart(8) + "  1.00" + (plddt ? plddt[i] : 0).toFixed(2).padStart(6) +
        "          " + (a.elem || a.name[0]).padStart(2)
      );
    }
  });
  return { pdb: out.join("\n") + "\nEND\n", check };
}

// Target residues with any heavy atom within `cutoff` of any binder heavy atom (the rule of the failure profile).
export function contactResidues(atoms, cutoff = 4.5) {
  const binder = atoms.filter((a) => a.chain === "A" && a.elem !== "H");
  const c2 = cutoff * cutoff;
  const out = [];
  for (const r of residuesOf(atoms.filter((a) => a.chain !== "A" && a.elem !== "H"))) {
    if (r.atoms.some((a) => binder.some((b) => (a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2 <= c2))) out.push([r.chain, r.resi]);
  }
  return out;
}
