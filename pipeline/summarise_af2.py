#!/usr/bin/env python3
"""Tabulate the JSON files written by af2_check.py (one row per checked design).

Usage:  python3 -I summarise_af2.py <af2_check_dir> > af2_summary.tsv

Columns: set (JSON file name), design, binder_len, target_len, plddt (0-1), i_pae_A (interface PAE in Angstrom,
= i_pae x 31), rmsd_to_design (binder C-alpha RMSD to the RFD4 backbone after aligning on the target),
pass_lt_10A (interface PAE below 10 A, the success threshold of Bennett et al. 2023), sec_first/sec_next (seconds for the
first prediction, which includes JIT compilation, and for the second).
Python standard library only. Values are copied from the JSON files, nothing is recomputed.
"""
import glob
import json
import os
import sys

COLS = ["set", "design", "binder_len", "target_len", "plddt", "i_pae_A", "rmsd_to_design", "pass_lt_10A", "sec_first", "sec_next"]


def main():
    d = sys.argv[1]
    print("\t".join(COLS))
    for path in sorted(glob.glob(os.path.join(d, "*.json"))):
        name = os.path.basename(path)[:-5]
        for r in json.load(open(path)):
            row = {"set": name, "design": r["design"], "binder_len": r["binder_len"], "target_len": r["target_len"],
                   "plddt": r["plddt"], "i_pae_A": r["i_pae_A"], "rmsd_to_design": r["rmsd_to_design"],
                   "pass_lt_10A": "yes" if r["i_pae_A"] < 10 else "no", "sec_first": r["sec_first"], "sec_next": r["sec_next"]}
            print("\t".join(str(row[c]) for c in COLS))


if __name__ == "__main__":
    main()
