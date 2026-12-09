// Measures the word-matching search on a list of questions with a known answer note (tests/help_questions.tsv).
// Usage: node tests/help_check.mjs [-v]      (-v: also print the top three notes of every question)
// Output: how often the right note is first and among the first three, per author of the questions; every miss with what was found instead.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { buildIndex, search } from "../web/js/search.js";

const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const help = JSON.parse(fs.readFileSync(path.join(repo, "web/help/help.json"), "utf8"));
const known = new Set(help.notes.map((n) => n.id));
const index = buildIndex(help.notes);
const verbose = process.argv.includes("-v");
const rows = fs.readFileSync(path.join(repo, "tests/help_questions.tsv"), "utf8").split("\n").filter((l) => l && !l.startsWith("#")).map((l) => { const [q, e, a] = l.split("\t"); return { q, expected: e.split("|"), author: a || "?" }; });

let bad = 0;
const stats = {};
const f = (x) => x.toFixed(2);
for (const r of rows) {
  for (const e of r.expected) if (e !== "-" && !known.has(e)) { console.log(`FAIL unknown note id '${e}' in: ${r.q}`); bad++; }
  const { results, unknown } = search(index, r.q);
  const s = (stats[r.author] ||= { n: 0, top1: 0, top3: 0, none: 0, noneFound: 0, misses: [] });
  const top = results.slice(0, 3);
  const ids = top.map((x) => x.id);
  if (r.expected[0] === "-") {
    s.none++; if (results.length) s.noneFound++;
    console.log(`none expected  ${r.q}  -> best: ${top[0] ? `${top[0].id} (score ${f(top[0].score)}; found: ${top[0].found.join(", ")})` : "no note"}${unknown.length ? `; words in no note: ${unknown.join(", ")}` : ""}`);
    continue;
  }
  s.n++;
  const hit1 = r.expected.includes(ids[0]), hit3 = ids.some((i) => r.expected.includes(i));
  if (hit1) s.top1++;
  if (hit3) s.top3++;
  if (!hit3 || verbose) console.log(`${hit1 ? "top1" : hit3 ? "top3" : "MISS"}  ${r.q}  [expected ${r.expected.join("|")}]  -> ${top.map((x) => `${x.id} ${f(x.score)}`).join(", ") || "no note"}`);
  if (!hit3) s.misses.push(r.q);
}
console.log("");
for (const [a, s] of Object.entries(stats)) console.log(`${a}: ${s.n} questions with an answer note: right note first ${s.top1} (${Math.round(100 * s.top1 / s.n)} %), among the first three ${s.top3} (${Math.round(100 * s.top3 / s.n)} %); ${s.none} questions without a note: the search offered a note for ${s.noneFound}`);
console.log(`${bad} problems`);
process.exit(bad ? 1 : 0);
