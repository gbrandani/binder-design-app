"""Write the manifest of the S0 pilot of the target-set plan (docs/logbook/2026-12-08_target-set-plan.md and its amendment 1).

Usage:  python3 -I make_s0_manifest.py > s0_manifest.tsv

One row per design (one design per call): 4 targets x 2 input variants x 4 seeds. Variants: "recipe" = backbone-only internal
coordinates (built by make_recipe_spec.py and the model's writer, see 2026-12-08_recipe-input-check-pdl1.md), "absolute" = the shipped
ppi_bb_only input as it is. The same four seeds are used for both variants. Order: the targets from the smallest to the largest,
so that the one that may not fit the 8 GB card comes last; within a target recipe first, then absolute.
Columns: run_name (folder below <tools/rfd4>/runs/), target, variant, input, input_sha256, seed.
"""
import hashlib
SRC = "/media/brandani/data/third_party/RFD4-Proteina/data/benchmarks/ppi/ppi_bb_only"
BUILT = "/media/brandani/data/tools/rfd4/runs/target_set_layer1/s0_input_check"
targets = ["05_CD45", "pdl1", "29_BHRF1", "38_TNFalpha"]
seeds = [101, 102, 103, 104]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
print("run_name\ttarget\tvariant\tinput\tinput_sha256\tseed")
for t in targets:
    for variant in ("recipe", "absolute"):
        path = f"{BUILT}/{t}/{t}_recipe.cif" if variant == "recipe" else f"{SRC}/{t}.cif.zst"
        for s in seeds:
            print(f"target_set_layer1/s0/{t}__{variant}__seed{s}\t{t}\t{variant}\t{path}\t{sha(path)}\t{s}")
