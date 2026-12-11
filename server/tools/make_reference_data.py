"""Write data/demo/reference.json from the saved tables of the reference analysis (results/2026-12-benchmark-reference/descriptive_real/).

    python3 server/tools/make_reference_data.py            # writes data/demo/reference.json (and prints what it holds)
    python3 server/tools/make_reference_data.py --check    # fails if the file is not what the tables give

What it holds: for the metrics that can be computed for the experimentally tested designs (docs/logbook/2026-12-09_benchmark-reference.md): the median and the
10th and 90th percentile for binders and for non-binders, in two populations in which every experiment counts once in each group (the weighting that the
logbook found necessary because the experiments differ in size and in their share of binders), and for the 200 designs with a shuffled binder sequence.
Nothing is computed here beyond reading the table; no threshold, verdict or ranking is made.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TABLE = REPO / "results" / "2026-12-benchmark-reference" / "descriptive_real" / "summary_pooled.tsv"
OUT = REPO / "data" / "demo" / "reference.json"

POPULATIONS = {
    "all_eligible_weighted": ("equal_stratum_weight", "the 13 experiments that had enough binders and designs for the comparison, each experiment counted once in each group"),
    "not_preselected": ("equal_stratum_weight_not_prefiltered", "the 7 of them whose designs do not look pre-selected with AlphaFold2 (fewer than 85 % of their designs have an AlphaFold2 interface PAE below 10 Å; inferred from the scores, not checked in the papers of the experiments), each experiment counted once in each group"),
}


def build():
    rows = list(csv.DictReader(open(TABLE), delimiter="\t"))
    get = lambda pop, grp: {r["metric"]: r for r in rows if r["population"] == pop and r["group"] == grp}
    ids = sorted({r["metric"] for r in rows})
    out = {"format_version": 1, "validator": "esmfold2-fast-2026-05",
           "what": "ESMFold2-Fast numbers for designs that other groups made and tested in the laboratory, and for the same kind of design with the binder sequence shuffled.",
           "dataset": "Overath et al., Zenodo record 15722219, version 1.0.0, CC-BY-4.0: 3,611 designs after cleaning, 386 binders and 3,225 non-binders, 15 targets, 20 experiments",
           "analysis": "docs/logbook/2026-12-09_benchmark-reference.md; table results/2026-12-benchmark-reference/descriptive_real/summary_pooled.tsv",
           "table_sha256": hashlib.sha256(TABLE.read_bytes()).hexdigest(),
           "percentiles": "median, and the 10th and 90th percentile (the middle 80 % of the group lies between them)",
           "populations": {}, "metrics": {}}
    for key, (pop, text) in POPULATIONS.items():
        b = next(iter(get(pop, "binder").values()))
        n = next(iter(get(pop, "non_binder").values()))
        out["populations"][key] = {"text": text, "experiments": int(b["strata"]), "binders": int(b["n"]), "non_binders": int(n["n"]),
                                   "effective_binders": round(float(b["n_eff"]), 1), "effective_non_binders": round(float(n["n_eff"]), 1)}
    s = next(iter(get("control_200", "shuffled").values()))
    out["populations"]["shuffled"] = {"text": "200 of the designs, drawn at random, with the binder sequence shuffled (same composition, fixed seed)", "designs": int(s["n"])}
    for m in ids:
        entry = {}
        for key, (pop, _) in POPULATIONS.items():
            for grp, name in (("binder", "binders"), ("non_binder", "non_binders")):
                r = get(pop, grp)[m]
                entry.setdefault(name, {})[key] = {"median": float(r["median"]), "p10": float(r["p10"]), "p90": float(r["p90"])}
        r = get("control_200", "shuffled")[m]
        entry["shuffled"] = {"median": float(r["median"]), "p10": float(r["p10"]), "p90": float(r["p90"])}
        out["metrics"][m] = entry
    return out


if __name__ == "__main__":
    data = json.dumps(build(), indent=1) + "\n"
    if "--check" in sys.argv:
        same = OUT.exists() and OUT.read_text() == data
        print(("ok: " if same else "FAIL: ") + str(OUT.relative_to(REPO)) + (" is what the table gives" if same else " differs from what the table gives"))
        sys.exit(0 if same else 1)
    OUT.write_text(data)
    d = json.loads(data)
    print(f"wrote {OUT.relative_to(REPO)}: {len(d['metrics'])} metrics; populations: " + "; ".join(f"{k}: {v.get('experiments', '')} experiments" if 'experiments' in v else k for k, v in d["populations"].items()))
