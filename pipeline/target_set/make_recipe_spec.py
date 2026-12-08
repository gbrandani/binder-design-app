"""Write the condition specification of the recommended recipe for a shipped benchmark input of the design model.
See docs/logbook/2026-12-08_target-set-plan.md and docs/logbook/2026-12-08_recipe-input-check-pdl1.md.

Usage (python of the RFD4 environment, PYTHONNOUSERSITE=1 and -I):
    python make_recipe_spec.py SHIPPED.cif.zst NAME OUT.yaml

The shipped file has one chain that holds only the one-residue placeholder of the binder (its residue name is the length range);
every other chain is the target. The spec clears the absolute coordinate condition of the N, CA, C, O atoms of all target chains
and puts the same atoms in coordinate group 1 (one group for the whole target, so that several chains keep their relative
placement); sequence, hotspot and the other conditions of the shipped file are kept. Prints the target chains found.
"""
import sys, warnings
warnings.filterwarnings("ignore")
from atomworks.io import parse
from rfproteina.utils.parse_presets import ANNOTATED_CIF

shipped, name, out = sys.argv[1:4]
aa = parse(shipped, config=ANNOTATED_CIF)["assemblies"]["1"][0]
chains = list(dict.fromkeys(aa.chain_id.tolist()))
placeholder = [c for c in chains if (aa.chain_id == c).sum() == 1]
assert len(placeholder) == 1, f"expected exactly one one-atom chain, found {placeholder}"
target = [c for c in chains if c not in placeholder]
sel = ", ".join("{select: \"sel('%s/*/*/[N,CA,C,O]')\"}" % c for c in target)
text = f"""# Recommended recipe for protein binders (RFD4-Proteina docs: concepts/conditioning.md, how-to/input_prep/yaml-json.md) built on the
# shipped benchmark input {shipped.split('/ppi/')[-1]}: backbone-only internal coordinates of the target (one coordinate group), sequence
# and hotspots kept from the shipped file. Chain {placeholder[0]} is the one-residue placeholder of the binder, target chain(s): {','.join(target)}.
# Written by pipeline/target_set/make_recipe_spec.py. Plan: docs/logbook/2026-12-08_target-set-plan.md
{name}_recipe:
  input: {shipped}
  input_as_annotated_cif: true
  conditions:
    C_CRD:    {{false: [{sel}]}}
    C_CRDGRP: {{1:     [{sel}]}}
"""
with open(out, "w") as fh:
    fh.write(text)
print(name, "placeholder chain", placeholder[0], "target chains", ",".join(target))
