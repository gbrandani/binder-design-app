#!/usr/bin/env python3
"""Put together the folder that is the git repository of the Hugging Face Space.

    python3 deploy/hf-space/assemble_space_folder.py OUT_DIR [--allow-uncleared-figures]
    python3 deploy/hf-space/assemble_space_folder.py CLONE_DIR --update-clone       (a git clone of the Space: its files are replaced by the new assembly)

OUT_DIR must not exist or must be empty. With --update-clone the folder must be a git clone; the files that the assembly no longer has are removed, .git and .gitattributes
are kept, and `git status` then shows what changed (nothing is committed or pushed). It gets: the Dockerfile and the Space header (as README.md) of this folder, and the parts of the repository that the app needs
at run time or at build time: server/ (without its tools and checksums), web/, data/demo/, pipeline/ (the guarded run and the ESMFold2 client script), env/ (package lists),
LICENSE. Not copied: docs/, results/, tests/ (the history of the work and the tests stay in the repository).

The script refuses while web/learn/figures/SOURCES.md has a figure whose licence status says "not cleared": a Space is public unless it is made private, and a public Space
would hand out the files. --allow-uncleared-figures overrides this (for a private Space only). It never pushes anything; the push to the Space is a separate step.
Standard library only.
"""
import argparse
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
COPY = ["server", "web", "data/demo", "pipeline", "env", "LICENSE"]
SKIP_DIRS = {"__pycache__", ".git", "exploration", "benchmark_results"}


def uncleared_figures():
    rows = []
    for line in (REPO / "web" / "learn" / "figures" / "SOURCES.md").read_text().splitlines():
        if line.startswith("| `") and "not cleared" in line.lower():
            rows.append(line.split("`")[1])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--allow-uncleared-figures", action="store_true")
    ap.add_argument("--update-clone", action="store_true", help="OUT is a git clone of the Space: replace its files")
    a = ap.parse_args()
    bad = uncleared_figures()
    if bad and not a.allow_uncleared_figures:
        sys.exit("Not assembling: these figures are not cleared for redistribution (web/learn/figures/SOURCES.md): " + ", ".join(bad)
                 + ".\nClear or replace them, or use --allow-uncleared-figures for a private Space.")
    target = Path(a.out)
    if a.update_clone:
        if not (target / ".git").is_dir():
            sys.exit(f"{target} is not a git clone")
        import tempfile
        out = Path(tempfile.mkdtemp(prefix="space-assembly-")) / "space"
    else:
        out = target
        if out.exists() and any(out.iterdir()):
            sys.exit(f"{out} exists and is not empty")
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for rel in COPY:
        src = REPO / rel
        if src.is_file():
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, out / rel)
            n += 1
            continue
        for p in sorted(src.rglob("*")):
            parts = set(p.relative_to(REPO).parts)
            if p.is_dir() or parts & SKIP_DIRS or p.suffix == ".pyc":
                continue
            dest = out / p.relative_to(REPO)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            n += 1
    shutil.copy2(HERE / "Dockerfile", out / "Dockerfile")
    shutil.copy2(HERE / "space-README.md", out / "README.md")
    if a.update_clone:
        keep = {".git", ".gitattributes"}
        for p in sorted(target.rglob("*"), key=lambda q: -len(q.parts)):   # deepest first
            rel = p.relative_to(target)
            if rel.parts[0] in keep:
                continue
            if p.is_file() and not (out / rel).exists():
                p.unlink()
            elif p.is_dir() and not any(p.iterdir()):
                p.rmdir()
        for p in out.rglob("*"):
            if p.is_file():
                dest = target / p.relative_to(out)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, dest)
        shutil.rmtree(out.parent)
        print(f"{n + 2} files copied into the clone {target}. Nothing was committed or pushed; look at `git status` there.")
        return
    print(f"{n + 2} files in {out} ({sum(f.stat().st_size for f in out.rglob('*') if f.is_file()) / 1e6:.1f} MB). Nothing was pushed.")
    if bad:
        print("WARNING: uncleared figures included (" + ", ".join(bad) + "): keep the Space private.")


if __name__ == "__main__":
    main()
