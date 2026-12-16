#!/usr/bin/env python3
"""Build the two long pages of the app, Learn and Tutorial, from their chapter files.

  web/learn/chapters/*.md      Learn: how the method works and how it was trained (one chapter per file)
  web/tutorial/steps/*.md      Tutorial: one worked example, step by step, what to do in the app (one step per file)
  ->  web/learn/learn.json     web/tutorial/tutorial.json

Standard library only (it reuses the source-link code of build_help.py). Run from anywhere:

  python3 server/tools/build_pages.py            # write both json files
  python3 server/tools/build_pages.py --check    # exit 1 if a json file is not what the sources give, or a source is invalid

Format of a file (see web/learn/README.md):
    ---
    id: training-data                (= file name without .md; a-z, 0-9, - and _)
    title: What the model was trained on
    order: 1                         (whole number; the page lists the files in this order; unique within the page)
    summary: one line, at most 40 words
    status: outline | draft | reviewed
    refs: R2; R14                    (optional; sources as R-numbers of docs/references.md, shown as links)
    tutorial: pick-a-target          (Learn only, optional; ids of the Tutorial steps this chapter explains)
    builtin: metrics                 (Learn only, optional: metrics or references; the page's own code adds content to this chapter, so its body may be empty)
    learn: training-data             (Tutorial only, optional; ids of the Learn chapters that explain the model side of the step)
    ---
    body (a small Markdown: see web/js/markdown.js). An outline has no body: it only announces the chapter.

References of the Learn page: web/learn/references.txt lists them (key | citation | link). A chapter cites one with [[ref:key]] or several with
[[ref:key1,key2]]. This script numbers them in the order of their first citation on the page, replaces the keys by the numbers in learn.json and writes
the numbered list there ("references"); the chapter with "builtin: references" shows the list. A key that is not defined, and a reference that no
chapter cites, are problems. The Tutorial does not cite.

The checks are the rules of the format. They do not check that a text is true: every statement of a draft or reviewed chapter needs a row in the operator's evidence
register (outside this repository) before the status may go beyond "outline", and the operator reviews every chapter.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_help  # noqa: E402  (read_references, resolve_refs)

REPO = HERE.parents[1]
WEB = REPO / "web"
PAGES = {
    "learn": dict(src=REPO / "web" / "learn" / "chapters", out=REPO / "web" / "learn" / "learn.json", other="tutorial", link_key="tutorial", item="chapters"),
    "tutorial": dict(src=REPO / "web" / "tutorial" / "steps", out=REPO / "web" / "tutorial" / "tutorial.json", other="learn", link_key="learn", item="steps"),
}
REFS_FILE = REPO / "web" / "learn" / "references.txt"
BUILTINS = {"metrics", "references"}
CITE_RE = re.compile(r"\[\[ref:([a-z0-9_]+(?:,[a-z0-9_]+)*)\]\]")
REQUIRED = ["id", "title", "order", "summary", "status"]
STATUSES = {"outline", "draft", "reviewed"}
MAX_SUMMARY_WORDS = 40
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def parse(path, section, problems, references):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        problems.append(f"{path.name}: no front matter (the file must start with a line '---')")
        return None
    meta = {}
    allowed = REQUIRED + ["refs", PAGES[section]["link_key"]] + (["builtin"] if section == "learn" else [])
    for ln in m.group(1).split("\n"):
        if not ln.strip():
            continue
        k, sep, v = ln.partition(":")
        k, v = k.strip(), v.strip()
        if not sep or k not in allowed:
            problems.append(f"{path.name}: unknown or malformed front-matter line for the {section} page: {ln!r}")
            continue
        if k in meta:
            problems.append(f"{path.name}: field '{k}' given twice")
        meta[k] = v
    for k in REQUIRED:
        if not meta.get(k):
            problems.append(f"{path.name}: required field '{k}' is missing or empty")
    if meta.get("id") and meta["id"] != path.stem:
        problems.append(f"{path.name}: id {meta['id']!r} differs from the file name")
    if meta.get("id") and not ID_RE.match(meta["id"]):
        problems.append(f"{path.name}: id {meta['id']!r} has characters other than a-z, 0-9, '-' and '_'")
    if meta.get("builtin") and meta["builtin"] not in BUILTINS:
        problems.append(f"{path.name}: builtin must be one of {sorted(BUILTINS)}")
    if meta.get("status") and meta["status"] not in STATUSES:
        problems.append(f"{path.name}: status must be one of {sorted(STATUSES)}")
    try:
        order = int(meta.get("order", ""))
    except ValueError:
        order = 0
        problems.append(f"{path.name}: order must be a whole number")
    if len(meta.get("summary", "").split()) > MAX_SUMMARY_WORDS:
        problems.append(f"{path.name}: summary has more than {MAX_SUMMARY_WORDS} words")
    body = m.group(2).strip()
    if meta.get("status") == "outline" and body:
        problems.append(f"{path.name}: an outline has no body (give it status draft when it has one)")
    if meta.get("status") in ("draft", "reviewed") and not body and not meta.get("builtin"):
        problems.append(f"{path.name}: status {meta['status']} but the body is empty")
    # a figure is a block of its own: ![alt text](learn/figures/name.svg "caption"); the file must exist under web/ and the alt text and caption must be given
    for blk in re.split(r"\n{2,}", body):
        if blk.startswith("!["):
            fm = re.match(r'^!\[([^\]]+)\]\(((?:learn|tutorial)/figures/[a-z0-9_-]+\.(?:svg|png))\s+"([^"]+)"\)$', blk.strip())
            if not fm:
                problems.append(f"{path.name}: a figure must be written ![alt text](learn/figures/name.svg \"caption\") on a line of its own: {blk[:60]!r}")
            elif not (WEB / fm.group(2)).is_file():
                problems.append(f"{path.name}: the figure file {fm.group(2)} does not exist under web/")
    lk = PAGES[section]["link_key"]
    links = [x.strip() for x in meta.get(lk, "").split(",") if x.strip()]
    refs = build_help.resolve_refs(path.name, [x.strip() for x in meta.get("refs", "").split(";") if x.strip()], references, problems)
    return dict(id=meta.get("id", path.stem), title=meta.get("title", ""), order=order, summary=meta.get("summary", ""), status=meta.get("status", ""), refs=refs, links=links,
                builtin=meta.get("builtin", ""), body=body)


def read_reference_list(problems):
    """web/learn/references.txt -> list of dict(key, text, url) in file order."""
    entries, seen = [], set()
    for n, line in enumerate(REFS_FILE.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = [x.strip() for x in line.split(" | ")]
        if len(parts) != 3 or not all(parts):
            problems.append(f"references.txt line {n}: expected 'key | citation | link'")
            continue
        key, text, url = parts
        if not re.fullmatch(r"[a-z0-9_]+", key):
            problems.append(f"references.txt line {n}: key {key!r} has characters other than a-z, 0-9 and '_'")
        if key in seen:
            problems.append(f"references.txt line {n}: key {key!r} is defined twice")
        if not url.startswith("https://"):
            problems.append(f"references.txt line {n}: the link of {key!r} must start with https://")
        seen.add(key)
        entries.append(dict(key=key, text=text, url=url))
    return entries


def number_citations(items, entries, problems):
    """Replace [[ref:key,...]] in the bodies of the Learn chapters (in page order) by [[ref:n,...]], numbered by first citation. Returns the numbered list."""
    by_key = {e["key"]: e for e in entries}
    number = {}
    for it in items:
        def sub(m, it=it):
            nums = []
            for k in m.group(1).split(","):
                if k not in by_key:
                    problems.append(f"learn/{it['id']}: cites the reference {k!r}, which references.txt does not define")
                    continue
                number.setdefault(k, len(number) + 1)
                nums.append(str(number[k]))
            return "[[ref:" + ",".join(nums) + "]]"
        it["body"] = CITE_RE.sub(sub, it["body"])
    for e in entries:
        if e["key"] not in number:
            problems.append(f"references.txt: the reference {e['key']!r} is not cited by any chapter")
    return [dict(n=number[e["key"]], **e) for e in sorted((e for e in entries if e["key"] in number), key=lambda e: number[e["key"]])]


def build():
    problems, built = [], {}
    references = build_help.read_references()
    for section, cfg in PAGES.items():
        items = [p for p in (parse(f, section, problems, references) for f in sorted(cfg["src"].glob("*.md"))) if p]
        ids = [i["id"] for i in items]
        for dup in sorted({x for x in ids if ids.count(x) > 1}):
            problems.append(f"{section}: id {dup!r} is used twice")
        orders = [i["order"] for i in items]
        for dup in sorted({x for x in orders if orders.count(x) > 1}):
            problems.append(f"{section}: order {dup} is used twice")
        built[section] = sorted(items, key=lambda i: (i["order"], i["id"]))
    for section, cfg in PAGES.items():
        other_ids = {i["id"] for i in built[cfg["other"]]}
        for i in built[section]:
            for t in i["links"]:
                if t not in other_ids:
                    problems.append(f"{section}/{i['id']}: links to {cfg['other']} {t!r}, which does not exist")
            for t in re.findall(r"\[\[(learn|tutorial):([a-z0-9_-]+)\]\]", i["body"]):
                if t[1] not in {x["id"] for x in built[t[0]]}:
                    problems.append(f"{section}/{i['id']}: the text links to {t[0]}:{t[1]}, which does not exist")
    for i in built["tutorial"]:
        if CITE_RE.search(i["body"]):
            problems.append(f"tutorial/{i['id']}: the Tutorial does not cite references ([[ref:...]]); the numbered list belongs to the Learn page")
    numbered = number_citations(built["learn"], read_reference_list(problems), problems)
    if any(i["builtin"] == "references" for i in built["learn"]) is False:
        problems.append("learn: no chapter has 'builtin: references', so the list of references would not be shown")
    extra = {"learn": {"references": numbered}, "tutorial": {}}
    texts = {s: json.dumps({"format_version": 1, "section": s, cfg["item"]: built[s], **extra[s]}, indent=1, ensure_ascii=False) + "\n" for s, cfg in PAGES.items()}
    return texts, problems


def main():
    check = "--check" in sys.argv[1:]
    texts, problems = build()
    if check:
        for s, cfg in PAGES.items():
            if not cfg["out"].exists() or cfg["out"].read_text(encoding="utf-8") != texts[s]:
                problems.append(f"{cfg['out'].relative_to(REPO)} is not what the sources give; run build_pages.py")
    for p in problems:
        print("PROBLEM:", p)
    if problems:
        sys.exit(1)
    if not check:
        for s, cfg in PAGES.items():
            cfg["out"].write_text(texts[s], encoding="utf-8")
            print(f"wrote {cfg['out'].relative_to(REPO)}: {json.loads(texts[s])[cfg['item']].__len__()} {cfg['item']}")
    else:
        print("ok: both pages are valid and up to date")


if __name__ == "__main__":
    main()
