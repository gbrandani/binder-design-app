#!/usr/bin/env python3
"""Write design.cif (the design with the record of its job inside) for every design of a data folder that has none.

    /home/brandani/anaconda3/envs/esm-env/bin/python -I server/tools/add_design_files.py data/demo [--force]

The demo jobs were not made from an uploaded file, so their files hold the recipe, the versions, the settings and the numbers but no request and no target file
(they cannot be run again from the file). Run server/tools/make_demo_data.py first when the demo data are rebuilt, then this, then write the checksums again.
"""
import argparse
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
import design_cif  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("--force", action="store_true", help="rewrite files that exist")
    a = ap.parse_args()
    n = 0
    for ddir in sorted(Path(a.data_dir).glob("jobs/*/designs/*")):
        if (ddir / "design.pdb").exists() and (a.force or not (ddir / "design.cif").exists()):
            design_cif.write_for_design(ddir.parents[1], ddir.name)
            n += 1
    sums = Path(a.data_dir) / "SHA256SUMS"
    if sums.exists():   # the list of checksums covers every file of the folder (as written by make_demo_data.py)
        files = sorted(str(p.relative_to(a.data_dir)) for p in Path(a.data_dir).rglob("*") if p.is_file() and p.name != "SHA256SUMS")
        sums.write_text("".join(f"{hashlib.sha256((Path(a.data_dir) / f).read_bytes()).hexdigest()}  {f}\n" for f in files))
    print(f"wrote {n} design files in {a.data_dir}")


if __name__ == "__main__":
    main()
