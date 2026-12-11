#!/usr/bin/env python3
"""Print the table of the Learn chapter `reference-data` from data/demo/reference.json, with the number format of the results page
(web/js/common.js: fmtMetric, refTriple). The chapter's table must be this output; tests/test_learn_reference.py checks it.

    python3 server/tools/make_reference_table.py
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SHOWN = ["ipae_mean", "iptm", "ipsae_d0res", "plddt_binder", "binder_fold_rmsd", "binder_placement_rmsd"]


def fmt(m, v):
    if v is None:
        return "n/a"
    if float(v).is_integer():
        return str(int(v))
    r = m.get("range")
    nd = 3 if r and r[1] == 1 else 2
    return f"{v:.{nd}f}"


def triple(m, x):
    return f"{fmt(m, x['median'])} ({fmt(m, x['p10'])} to {fmt(m, x['p90'])})"


def table():
    ref = json.loads((REPO / "data/demo/reference.json").read_text(encoding="utf-8"))
    d = json.loads((REPO / "data/demo/metrics.json").read_text(encoding="utf-8"))
    ms = d["metrics"] if isinstance(d, dict) and "metrics" in d else d
    by_id = {m["id"]: m for m in (ms if isinstance(ms, list) else ms.values())}
    A, N = ref["populations"]["all_eligible_weighted"], ref["populations"]["not_preselected"]
    rows = [f"| Metric | Binders, {A['experiments']} experiments | Non-binders, {A['experiments']} experiments | Binders, {N['experiments']} not pre-selected | Non-binders, {N['experiments']} not pre-selected | Binder sequence shuffled |",
            "| --- | --- | --- | --- | --- | --- |"]
    for k in SHOWN:
        m, r = by_id[k], ref["metrics"][k]
        label = m["label"] + (f" ({m['unit']})" if m.get("unit") else "")
        rows.append(f"| {label} | {triple(m, r['binders']['all_eligible_weighted'])} | {triple(m, r['non_binders']['all_eligible_weighted'])} | "
                    f"{triple(m, r['binders']['not_preselected'])} | {triple(m, r['non_binders']['not_preselected'])} | {triple(m, r['shuffled'])} |")
    return "\n".join(rows)


if __name__ == "__main__":
    print(table())
