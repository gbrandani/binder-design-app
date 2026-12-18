#!/usr/bin/env python3
"""One table of every design made by a survey service: the app's own numbers (ESMFold2) and the AF2 check (when it has run).

    /home/brandani/anaconda3/envs/esm-env/bin/python -I summarise_survey.py --root /media/brandani/data/tools/rfd4/runs/course_targets --out designs.tsv [--groups groups.tsv]

Job titles are '<target> / <condition>' (as written by survey_driver.py). Reads only: jobs/<job>/job.json, designs/<d>/metrics.json, sequence.json and af2/out/results.jsonl.
No threshold and no verdict is applied; the optional groups table gives the median and the interquartile range of every number per target and condition.
"""
import argparse, csv, json, os, statistics

ESM = ["plddt_binder", "binder_fold_rmsd", "binder_placement_rmsd", "target_rmsd", "ipae_mean", "ipae_min_pair", "ipsae_d0res", "ipsae_d0chn", "iptm", "ptm", "epitope_recovery",
       "contact_residues_designed", "contact_residues_predicted", "hotspot_atoms_total", "hotspot_atoms_within_4p5_designed", "design_contact_target_atoms", "design_min_distance"]
AF2 = ["plddt", "ptm", "i_ptm", "i_pae_A", "plddt_binder", "rmsd_to_design"]
PROF = ["binder_fold", "binder_placed", "target_rmsd", "ipae_min_pair", "ipsae_d0res_min", "ipsae_d0chn_min", "ipsae_d0dom_min", "pred_contact_residues", "epitope_recovery"]
HYD = set("AVILMFWC")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--groups", default=None)
    ap.add_argument("--af2-profile", default=None, help="af2_profile.tsv written by pipeline/target_set/failure_profile.py on the survey's validation folder: adds the AF2 columns of F2 to F6")
    a = ap.parse_args()
    jobs_dir = os.path.join(a.root, "data", "jobs")
    af2 = {}
    p = os.path.join(a.root, "af2", "out", "results.jsonl")
    if os.path.exists(p):
        for line in open(p):
            j = json.loads(line)
            if "error" not in j:
                af2[j["design"]] = j
    prof = {}
    if a.af2_profile and os.path.exists(a.af2_profile):
        for r in csv.DictReader(open(a.af2_profile), delimiter="\t"):
            if r.get("af2_status") == "ok":
                prof[r["design"]] = r
    rows = []
    for job in sorted(os.listdir(jobs_dir)):
        jf = os.path.join(jobs_dir, job, "job.json")
        if not os.path.exists(jf):
            continue
        j = json.load(open(jf))
        target, _, cond = [x.strip() for x in (j.get("title") or "").partition(" / ")]
        job_cond = cond
        if cond.endswith("_b"):      # a continuation of a condition with more seeds is the same condition
            cond = cond[:-2]
        if cond == "lit20":          # the main condition: 20 designs, seeds 1-20
            cond = "lit"
        elif cond == "lit":          # the first version of the main condition: 6 designs, seeds 101-106 (pilot); kept apart from lit
            cond = "lit_pilot"
        h = j.get("inputs", {}).get("hotspot_atoms")
        nhot = h if isinstance(h, int) else len(h or [])
        for d in j.get("designs", []):
            dd = os.path.join(jobs_dir, job, "designs", d["id"])
            try:
                m = json.load(open(os.path.join(dd, "metrics.json")))
                seq = json.load(open(os.path.join(dd, "sequence.json")))["binder"]
            except OSError:
                continue
            r = dict(target=target, condition=cond, job_condition=job_cond, job=job, design=d["id"], seed=d.get("seed"), binder_length=d.get("binder_length"), n_hotspot_atoms=nhot,
                     gen_wall_s=m.get("generation", {}).get("wall_s"), gen_gpu_peak_MiB=m.get("generation", {}).get("gpu_peak_MiB"),
                     frac_hydrophobic=round(sum(c in HYD for c in seq) / max(1, len(seq)), 3), net_charge=sum(c in "KR" for c in seq) - sum(c in "DE" for c in seq))
            for k in ESM:
                r["esm_" + k] = m["metrics"].get(k)
            a2 = af2.get(f"{job}__{d['id']}", {})
            for k in AF2:
                r["af2_" + k] = a2.get(k)
            pr = prof.get(f"{job}__{d['id']}", {})
            for k in PROF:
                r["af2_" + k] = pr.get("af2_" + k)
            rows.append(r)
    if not rows:
        raise SystemExit("no designs")
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0].keys()), delimiter="\t")
        w.writeheader(); w.writerows(rows)
    print(len(rows), "designs ->", a.out)
    if a.groups:
        keys = [k for k in rows[0] if k.startswith(("esm_", "af2_", "frac_", "net_"))]
        groups = {}
        for r in rows:
            groups.setdefault((r["target"], r["condition"]), []).append(r)
        with open(a.groups, "w", newline="") as fh:
            w = csv.writer(fh, delimiter="\t")
            w.writerow(["target", "condition", "n"] + [f"{k}_{s}" for k in keys for s in ("med", "q1", "q3")])
            for (t, c), rs in sorted(groups.items()):
                out = [t, c, len(rs)]
                for k in keys:
                    v = sorted(float(r[k]) for r in rs if r[k] not in (None, ""))
                    if len(v) >= 2:
                        q = statistics.quantiles(v, n=4, method="inclusive")
                        out += [round(statistics.median(v), 3), round(q[0], 3), round(q[2], 3)]
                    elif v:
                        out += [round(v[0], 3), "", ""]
                    else:
                        out += ["", "", ""]
                w.writerow(out)
        print(len(groups), "groups ->", a.groups)


main()
