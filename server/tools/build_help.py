#!/usr/bin/env python3
"""Build web/help/help.json (the help notes the page searches) from its two sources:

  web/help/questions/*.md   one small page per question, written by hand (format: web/help/README.md)
  server/metrics.json       the metrics dictionary; one note per metric is generated from it, so the
                            explanation of a metric exists in one place only

Standard library only. Run from anywhere:

  python3 server/tools/build_help.py            # write web/help/help.json
  python3 server/tools/build_help.py --check    # exit 1 if help.json is not what the sources give, or a source is invalid

The checks are the rules of the format (required fields, unique ids, id = file name, 'see' targets exist,
a note is question-sized, every R-number in 'refs' is an entry of docs/references.md). They do not check that
an answer is true: that is the job of the reviewer (every page carries its status). Which statement rests on
which source, and how far it was checked, is kept outside this repository, in the operator's project folder.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
QDIR = REPO / "web" / "help" / "questions"
METRICS = REPO / "server" / "metrics.json"
OUT = REPO / "web" / "help" / "help.json"
REFERENCES = REPO / "docs" / "references.md"

REQUIRED = ["id", "question", "topic", "also", "keywords", "status"]
OPTIONAL = ["see", "refs"]
LISTS = {"also", "keywords", "refs"}   # separated by ';'
STATUSES = {"draft", "reviewed"}
MAX_WORDS = 300                        # a note is question-sized
MAX_SHORT_WORDS = 90                   # the first paragraph is the short answer
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_references():
    """{'R1': {'label': 'RFD4-Proteina, code and documentation', 'url': 'https://github.com/...'}, ...} from docs/references.md.
    An entry starts with a line '**R<n>. title**'; its link is the first http(s) address in the entry, or, if there is none,
    https://doi.org/ followed by the first 'DOI 10.xxxx/...' of the entry (no link if it has neither)."""
    found, cur, doi = {}, None, {}
    for ln in REFERENCES.read_text(encoding="utf-8").split("\n"):
        m = re.match(r"^\*\*(R\d+)\.\s+(.+?)\*\*", ln)
        if m:
            cur = m.group(1)
            found[cur] = {"label": m.group(2).replace("`", "").strip().rstrip("."), "url": ""}
            doi[cur] = ""
        elif ln.startswith("#") or not ln.strip():
            cur = None
        if cur and not found[cur]["url"]:
            u = re.search(r"https?://[^\s`)>\]]+", ln)
            if u:
                found[cur]["url"] = u.group(0).rstrip(".,;:")
        if cur and not doi[cur]:
            d = re.search(r"DOI\s+(10\.\d{4,9}/[^\s`,;)]+)", ln)
            if d:
                doi[cur] = d.group(1).rstrip(".")
    for k, v in found.items():
        if not v["url"] and doi[k]:
            v["url"] = "https://doi.org/" + doi[k]
    return found


def resolve_refs(page, items, references, problems):
    """'refs' lists the sources a page draws on, as R-numbers of docs/references.md (for example 'R1; R2').
       The page shows each as a link; nothing else is kept here. Returns the list that goes into help.json."""
    out = []
    for item in items:
        if not re.fullmatch(r"R\d+", item) or item not in references:
            problems.append(f"{page}: refs names {item!r}, which is not an entry (R<n>) of docs/references.md")
            continue
        out.append({"id": item, "label": references[item]["label"], "url": references[item]["url"]})
    return out


def parse_page(path, problems, references):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        problems.append(f"{path.name}: no front matter (the file must start with a line '---')")
        return None
    meta = {}
    for ln in m.group(1).split("\n"):
        if not ln.strip():
            continue
        k, sep, v = ln.partition(":")
        k, v = k.strip(), v.strip()
        if not sep or k not in REQUIRED + OPTIONAL:
            problems.append(f"{path.name}: unknown or malformed front-matter line: {ln!r}")
            continue
        if k in meta:
            problems.append(f"{path.name}: field '{k}' given twice")
        meta[k] = [x.strip() for x in v.split(";") if x.strip()] if k in LISTS else v
    for k in REQUIRED:
        if k not in meta or meta[k] in ("", []):
            problems.append(f"{path.name}: required field '{k}' is missing or empty")
    body = m.group(2).strip()
    if meta.get("id") and meta["id"] != path.stem:
        problems.append(f"{path.name}: id '{meta['id']}' differs from the file name")
    if meta.get("id") and not ID_RE.match(meta["id"]):
        problems.append(f"{path.name}: id '{meta['id']}' has characters other than a-z, 0-9, '-' and '_'")
    if meta.get("status") and meta["status"] not in STATUSES:
        problems.append(f"{path.name}: status must be one of {sorted(STATUSES)}")
    if not body:
        problems.append(f"{path.name}: empty body")
        return None
    short = body.split("\n\n")[0].strip()
    if short.startswith(("-", "#", "|")):
        problems.append(f"{path.name}: the first paragraph is the short answer and must be plain text")
    words = len(body.split())
    if words > MAX_WORDS:
        problems.append(f"{path.name}: {words} words; a question-sized page has at most {MAX_WORDS} (split it)")
    if len(short.split()) > MAX_SHORT_WORDS:
        problems.append(f"{path.name}: short answer has {len(short.split())} words; at most {MAX_SHORT_WORDS}")
    meta["see"] = [x.strip() for x in meta.get("see", "").split(",") if x.strip()]
    refs = resolve_refs(path.name, meta.get("refs", []), references, problems)
    return {"id": meta.get("id", path.stem), "kind": "page", "question": meta.get("question", ""), "topic": meta.get("topic", ""),
            "also": meta.get("also", []), "keywords": meta.get("keywords", []), "refs": refs,
            "status": meta.get("status", ""), "see": meta["see"], "short": short, "body": body}


def metric_note(m):
    label = m["label"]
    scale = ""
    if m.get("range"):
        lo, hi = m["range"]
        scale = f" Values from {lo}, no upper limit." if hi is None else f" Range {lo} to {hi}."
    parts = [m["says"] + scale]
    if m.get("does_not_say"):
        parts.append("**Does not say:** " + m["does_not_say"])
    if m.get("limits"):
        parts.append("**Known limits:** " + m["limits"])
    words = m["id"].replace("_", " ")
    return {"id": "metric-" + m["id"], "kind": "metric", "question": f"What does \"{label}\" mean?", "topic": "Reading the numbers",
            "also": [f"how do I read {label}", f"what is {words}", f"what is {label}"], "keywords": [label, words, m["id"]],
            "refs": [],
            "status": "draft", "see": [], "short": parts[0], "body": "\n\n".join(parts),
            "learn": m["id"]}


def build():
    problems = []
    notes = []
    references = read_references()
    for p in sorted(QDIR.glob("*.md")):
        n = parse_page(p, problems, references)
        if n:
            notes.append(n)
    dictionary = json.loads(METRICS.read_text(encoding="utf-8"))
    notes += [metric_note(m) for m in dictionary["metrics"]]
    ids = [n["id"] for n in notes]
    for i in sorted({x for x in ids if ids.count(x) > 1}):
        problems.append(f"id '{i}' is used twice")
    known = set(ids)
    for n in notes:
        for s in n["see"]:
            if s not in known:
                problems.append(f"{n['id']}: 'see' names an unknown note '{s}'")
            if s == n["id"]:
                problems.append(f"{n['id']}: 'see' names the note itself")
        for ref in re.findall(r"\[\[([^\]]+)\]\]", n["body"]):
            page = re.fullmatch(r"(learn|tutorial):([a-z0-9_-]+)", ref)
            if page:   # a link to a chapter of the Learn page or a step of the Tutorial: the file must exist
                folder = REPO / "web" / ("learn" if page.group(1) == "learn" else "tutorial") / ("chapters" if page.group(1) == "learn" else "steps")
                if not (folder / f"{page.group(2)}.md").exists():
                    problems.append(f"{n['id']}: body links to {page.group(1)} page '{page.group(2)}', which does not exist")
            elif ref not in known:
                problems.append(f"{n['id']}: body links to an unknown note '{ref}'")
    out = {"format_version": 1,
           "built_from": {"questions": {p.name: sha256(p) for p in sorted(QDIR.glob("*.md"))}, "server/metrics.json": sha256(METRICS), "docs/references.md": sha256(REFERENCES)},
           "notes": notes}
    return out, problems


def main():
    check = "--check" in sys.argv[1:]
    out, problems = build()
    text = json.dumps(out, ensure_ascii=False, indent=1) + "\n"
    if problems:
        print("\n".join("PROBLEM " + p for p in problems))
        return 1
    if check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print(f"PROBLEM {OUT.relative_to(REPO)} is not what the sources give; run: python3 server/tools/build_help.py")
            return 1
        print(f"ok: {len(out['notes'])} notes ({sum(n['kind'] == 'page' for n in out['notes'])} pages, {sum(n['kind'] == 'metric' for n in out['notes'])} from the metrics dictionary); help.json is up to date")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}: {len(out['notes'])} notes, {len(text)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
