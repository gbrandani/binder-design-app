"""A design as one mmCIF file that carries its own record.

The file is what a user downloads and what they may send on: the designed complex (atom_site) plus, in categories whose names start with
_bdapp_, everything needed to see what was done and to run it again: who ran it, the full request (target selection, hotspots, length,
seeds, rationale), the uploaded target file itself (gzip + base64), the numbering table between the user's file and the model, the
versions and settings of the design model, the validator, and the numbers of the check. Nothing here is a proof of anything: a file can be edited.

    build_text(design_pdb, record)      -> mmCIF text
    record_for_design(job_dir, design)  -> the record of one design of a job folder (reads job.json, request.json, inputs/, designs/<design>/)
    write_for_design(job_dir, design)   -> writes designs/<design>/design.cif
    read_text(text)                     -> what the file says (dict); raises DesignFileError if it is not a design file of this app

Numbers of residues: label_seq_id (and the chain ids) are the model's (binder A, targets B, C ... each numbered from 1); auth_seq_id and
pdbx_PDB_ins_code of the target residues are the numbers of the user's own file, so that a viewer shows the numbers the user knows. The chain
ids stay the model's, because the user's chain A would otherwise clash with the binder's chain A. The table with the user's chain ids is _bdapp_numbering.

Needs numpy and biotite (the python of the service and of the runner). See docs/app-design.md (design file) for the decisions.
"""
import base64
import datetime
import gzip
import hashlib
import io
import json
import re
import textwrap
from pathlib import Path

import biotite.structure.io.pdb as pdb
import biotite.structure.io.pdbx as pdbx

FORMAT_VERSION = 1
DESCRIPTION = ("A protein binder designed with RFD4-Proteina (design model) and checked with ESMFold2-Fast. The atoms are the designed complex: "
               "chain A is the binder, the other chains are the target. The _bdapp_ categories hold the record of how it was made.")
NUM_COLUMNS = ["model_chain", "model_number", "file_chain", "file_number", "file_insertion_code", "residue_name"]


class DesignFileError(ValueError):
    pass


def _s(x):
    """A value as text for a CIF column: missing values are '?'."""
    return "?" if x is None or x == "" else str(x)


def _wrap(b: bytes) -> str:
    return "\n".join(textwrap.wrap(base64.b64encode(gzip.compress(b, 9, mtime=0)).decode(), 76))


def _block_name(job_id, design_id):
    return re.sub(r"[^A-Za-z0-9_]", "_", f"{job_id}__{design_id}")[:80]


def _cat(**cols):
    return pdbx.CIFCategory({k: [_s(v)] for k, v in cols.items()})


def build_text(design_pdb, record):
    """mmCIF text of one design. design_pdb: path of design.pdb (the model's numbering). record: see record_for_design."""
    atoms = pdb.PDBFile.read(str(design_pdb)).get_structure(model=1)
    info = record["info"]
    f = pdbx.CIFFile()
    pdbx.set_structure(f, atoms, data_block=_block_name(info["job_id"], info["design_id"]))
    block = f.block
    # the numbers of the user's file on the target residues (label_seq_id stays the model's)
    table = {(r["model_chain"], int(r["model_number"])): r for r in record.get("numbering", [])}
    site = block["atom_site"]
    chains = site["label_asym_id"].as_array(str)
    nums = site["label_seq_id"].as_array(int)
    auth_seq, ins = [], []
    for c, n in zip(chains, nums):
        r = table.get((str(c), int(n)))
        auth_seq.append(str(r["file_number"]) if r else str(int(n)))
        ins.append(_s(r["file_insertion_code"]) if r else "?")
    site["auth_seq_id"] = pdbx.CIFColumn(auth_seq)
    site["pdbx_PDB_ins_code"] = pdbx.CIFColumn(ins)
    user = record.get("user") or {}
    block["bdapp_file"] = _cat(format_version=FORMAT_VERSION, description=DESCRIPTION, written=info.get("written") or datetime.datetime.now().astimezone().isoformat(timespec="seconds"))
    block["bdapp_job"] = _cat(job_id=info["job_id"], design_id=info["design_id"], seed=info.get("seed"), title=info.get("title"), rationale=info.get("rationale"),
                              created=info.get("created"), rerun_of=info.get("rerun_of"), based_on=info.get("based_on"), binder_sequence=info.get("binder_sequence"))
    block["bdapp_user"] = _cat(name=user.get("name"), email=user.get("email"))
    rq = record.get("request")
    block["bdapp_recipe"] = _cat(binder_length_range=(rq or {}).get("binder_length"), targets="; ".join((rq or {}).get("targets", [])) or None,
                                 hotspots="; ".join((rq or {}).get("hotspots", [])) or None, seeds=", ".join(str(x) for x in (rq or {}).get("seeds", [])) or None,
                                 **{k: (record.get("recipe") or {}).get(k) for k in ("label", "atoms_given", "coordinates")})
    v, st = record.get("versions") or {}, record.get("settings") or {}
    block["bdapp_versions"] = _cat(**{k: v.get(k) for k in ("design_model", "checkpoint_revision", "checkpoint_sha256", "validator")})
    block["bdapp_settings"] = _cat(**{k: st.get(k) for k in ("preset", "precision", "attention", "batch_size", "sampling_steps", "recycling")})
    m = record.get("metrics") or {}
    if m:
        block["bdapp_metric"] = pdbx.CIFCategory({"name": list(m), "value": [_s(m[k]) for k in m]})
    g = record.get("generation") or {}
    if g:
        block["bdapp_generation"] = _cat(**g)
    rows = record.get("numbering") or []
    if rows:
        block["bdapp_numbering"] = pdbx.CIFCategory({c: [_s(r[c]) for r in rows] for c in NUM_COLUMNS})
    if rq is not None:
        block["bdapp_request"] = pdbx.CIFCategory({"json": [json.dumps(rq, indent=1, ensure_ascii=False)]})
    up = record.get("upload")
    if up:
        block["bdapp_upload"] = pdbx.CIFCategory({"name": [up["name"]], "sha256": [hashlib.sha256(up["bytes"]).hexdigest()], "size_bytes": [str(len(up["bytes"]))],
                                                  "encoding": ["gzip, then base64"], "data": [_wrap(up["bytes"])]})
    buf = io.StringIO()
    f.write(buf)
    return buf.getvalue()


def record_for_design(job_dir, design_id):
    """Everything that goes into the file, from the job folder. Missing pieces (a demo job has no request and no upload) stay None or empty."""
    job_dir = Path(job_dir)
    job = json.loads((job_dir / "job.json").read_text(encoding="utf-8"))
    ddir = job_dir / "designs" / design_id
    mj = json.loads((ddir / "metrics.json").read_text(encoding="utf-8"))
    seq = json.loads((ddir / "sequence.json").read_text(encoding="utf-8"))
    request = json.loads((job_dir / "request.json").read_text(encoding="utf-8")) if (job_dir / "request.json").exists() else None
    upload = None
    for fn in ("upload.pdb", "upload.cif"):   # upload.pdb: jobs made before 2026-12-16 stored a PDB-format upload; it is read only to rebuild their design file
        p = job_dir / "inputs" / fn
        if request and p.exists():
            upload = dict(name=request.get("display_name") or fn, bytes=p.read_bytes())
    inp = job.get("inputs", {})
    numbering = [dict(model_chain=r["chain"], model_number=r["model_number"], file_chain=r["upload_chain"], file_number=r["pdb_number"],
                      file_insertion_code=r.get("icode", ""), residue_name=r["name"]) for r in inp.get("target_numbering", [])]
    return dict(info=dict(job_id=job["id"], design_id=design_id, seed=mj.get("seed"), title=job.get("title"), rationale=job.get("rationale"), created=job.get("created"),
                          rerun_of=job.get("rerun_of"), based_on=(request or {}).get("based_on"), binder_sequence=seq.get("binder")),
                user=job.get("user"), request=request, upload=upload, recipe=job.get("recipe"), versions=job.get("versions"), settings=job.get("settings"),
                metrics=mj.get("metrics"), generation=mj.get("generation"), numbering=numbering)


def write_for_design(job_dir, design_id):
    ddir = Path(job_dir) / "designs" / design_id
    out = ddir / "design.cif"
    out.write_text(build_text(ddir / "design.pdb", record_for_design(job_dir, design_id)), encoding="utf-8")
    return out


def _one(cat, key):
    if cat is None or key not in cat:
        return None
    v = cat[key].as_item()
    return None if v in ("?", ".") else v


def read_text(text):
    """What a design file of this app says. Raises DesignFileError, with a sentence for the user, if it is not one."""
    try:
        f = pdbx.CIFFile.read(io.StringIO(text))
        block = f.block
    except Exception:
        raise DesignFileError("this is not a readable mmCIF file") from None
    if "bdapp_file" not in block:
        raise DesignFileError("this mmCIF file has no record of this app: it was not written by this app, or the record was removed")
    try:
        version = int(_one(block["bdapp_file"], "format_version"))
    except (TypeError, ValueError):
        raise DesignFileError("the record in this file has no format version") from None
    if version > FORMAT_VERSION:
        raise DesignFileError(f"the record in this file has format version {version}; this app reads up to {FORMAT_VERSION}")
    job, user = block.get("bdapp_job"), block.get("bdapp_user")
    out = dict(format_version=version, written=_one(block["bdapp_file"], "written"),
               info={k: _one(job, k) for k in ("job_id", "design_id", "seed", "title", "rationale", "created", "rerun_of", "based_on", "binder_sequence")},
               user={k: _one(user, k) for k in ("name", "email")}, request=None, upload=None, metrics={}, numbering=[])
    if "bdapp_request" in block:
        try:
            out["request"] = json.loads(block["bdapp_request"]["json"].as_item())
        except (KeyError, ValueError):
            raise DesignFileError("the request stored in this file cannot be read") from None
    if "bdapp_upload" in block:
        u = block["bdapp_upload"]
        try:
            raw = gzip.decompress(base64.b64decode(u["data"].as_item()))
        except Exception:
            raise DesignFileError("the target file stored in this design file cannot be read") from None
        if hashlib.sha256(raw).hexdigest() != _one(u, "sha256"):
            raise DesignFileError("the target file stored in this design file does not match its checksum: the file was changed")
        out["upload"] = dict(name=_one(u, "name"), bytes=raw, sha256=_one(u, "sha256"))
    if "bdapp_metric" in block:
        c = block["bdapp_metric"]
        out["metrics"] = {n: (None if v == "?" else float(v)) for n, v in zip(c["name"].as_array(str), c["value"].as_array(str))}
    if "bdapp_numbering" in block:
        c = block["bdapp_numbering"]
        cols = {k: c[k].as_array(str) for k in NUM_COLUMNS}
        out["numbering"] = [{k: ("" if cols[k][i] == "?" else str(cols[k][i])) for k in NUM_COLUMNS} for i in range(len(cols["model_chain"]))]
    for k in ("versions", "settings", "recipe"):
        cat = block.get("bdapp_" + k)
        out[k] = {c: _one(cat, c) for c in cat.keys()} if cat is not None else {}
    return out
