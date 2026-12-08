// Checks the structure code of the web page (web/js/util.js) against the metrics stored in the data:
// for every design, target RMSD, binder placement RMSD, binder fold RMSD and the number of contact residues are recomputed from
// design.pdb and esmfold2.cif.gz and compared with metrics.json. Usage: node tests/superposition_check.mjs data/demo [tolerance_in_angstrom]
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { parsePdb, parseCif, placePrediction, contactResidues, superpose } from "../web/js/util.js";

const root = process.argv[2] || "data/demo";
const tol = parseFloat(process.argv[3] || "0.01");
const index = JSON.parse(fs.readFileSync(path.join(root, "index.json"), "utf8"));
let n = 0, bad = 0, worst = 0;
for (const jr of index.jobs) {
  const job = JSON.parse(fs.readFileSync(path.join(root, jr.path), "utf8"));
  for (const d of job.designs) {
    const base = path.join(root, d.path);
    const m = JSON.parse(fs.readFileSync(path.join(base, "metrics.json"), "utf8")).metrics;
    const esm = JSON.parse(fs.readFileSync(path.join(base, "esmfold2.json"), "utf8"));
    const design = parsePdb(fs.readFileSync(path.join(base, "design.pdb"), "utf8"));
    const pred = parseCif(zlib.gunzipSync(fs.readFileSync(path.join(base, "esmfold2.cif.gz"))).toString("utf8"));
    const { pdb, check } = placePrediction(design, pred, esm.residues, esm.plddt);
    const diffs = {
      target_rmsd: Math.abs(check.target_rmsd - m.target_rmsd),
      binder_placement_rmsd: Math.abs(check.binder_placement_rmsd - m.binder_placement_rmsd),
      binder_fold_rmsd: Math.abs(check.binder_fold_rmsd - m.binder_fold_rmsd),
    };
    const contacts = contactResidues(design).length;
    n++;
    const maxd = Math.max(...Object.values(diffs));
    worst = Math.max(worst, maxd);
    const ok = maxd <= tol && contacts === m.contact_residues_designed;
    if (!ok) { bad++; console.log("MISMATCH", jr.id, d.id, diffs, "contacts", contacts, "vs", m.contact_residues_designed); }
    // the emitted PDB must parse back to the same residues and atoms
    const back = parsePdb(pdb);
    if (back.length !== pred.length) { bad++; console.log("emitted PDB has", back.length, "atoms, prediction has", pred.length, jr.id, d.id); }
  }
}
// the superposition itself: a rotated and shifted copy of a point set must be brought back with zero error
const P = Array.from({ length: 50 }, (_, i) => [Math.sin(i) * 10, Math.cos(i * 1.3) * 7, i * 0.5]);
const th = 0.7, c = Math.cos(th), sn = Math.sin(th);
const Q = P.map(([x, y, z]) => [c * x - sn * y + 5, sn * x + c * y - 3, z + 11]);
const rt = superpose(P, Q).rmsd;
if (rt > 1e-9) { bad++; console.log("round trip rmsd", rt); }
console.log(`${n} designs compared; largest difference to a stored RMSD ${worst.toFixed(4)} A (tolerance ${tol}); round-trip RMSD ${rt.toExponential(1)}; ${bad} problems`);
process.exit(bad ? 1 : 0);
