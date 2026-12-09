// Word matching between a question and the help notes. Deliberately simple; no dependencies, no DOM (so a Node test can use it).
//
// How it works (the same text is on the Help page):
//   1. A question and every note are cut into words: lower case, letters and digits only; a short list of
//      filler words (the, is, how ...) is dropped; a plural or an ending (-s, -es, -ed, -ing, -ies) is cut off,
//      so that "designs", "designed" and "designing" all count as "design".
//   2. Every note has five places where a word can be found, each worth some points:
//        its question (3), the other ways of asking it (2), its keywords (2), its short answer (1.5), the rest of the text (1).
//   3. A word of your question earns, for each place where it is found in a note, the points of that place
//      multiplied by how rare the word is among the notes (a word found in every note earns almost nothing).
//   4. Notes are listed by total points. The words that were found are shown with each result.
// Not done on purpose: synonyms (a note is only found with words it contains: that is why every note lists other ways of asking),
// spelling mistakes, word order, meaning.

export const WEIGHTS = { question: 3, also: 2, keywords: 2, short: 1.5, body: 1 };

const STOP = new Set(("a an and are as at be been being but by can could do does did for from has have had how i if in into is it its me my of on or our so than that the their them then there these they this to us was we were what when where which who whom why will with would you your " +
  "please tell about").split(" "));

export function stem(w) {
  if (w.length > 4 && w.endsWith("ies")) return w.slice(0, -3) + "y";
  if (w.length > 5 && w.endsWith("ing")) return w.slice(0, -3);
  if (w.length > 4 && w.endsWith("ed")) return w.slice(0, -2);
  if (w.length > 4 && w.endsWith("es")) return w.slice(0, -1);
  if (w.length > 3 && w.endsWith("s") && !w.endsWith("ss")) return w.slice(0, -1);
  return w;
}

// the distinct words of a text, as [stem, original] pairs in order of appearance
export function words(text) {
  const seen = new Map();
  for (const raw of text.toLowerCase().split(/[^\p{L}\p{N}]+/u)) {
    if (!raw || STOP.has(raw)) continue;
    const s = stem(raw);
    if (!seen.has(s)) seen.set(s, raw);
  }
  return seen;
}

const plain = (md) => md.replace(/\[\[([^\]]+)\]\]/g, "$1").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").replace(/[*`]/g, "");

// notes: the "notes" array of help.json
export function buildIndex(notes) {
  const entries = notes.map((n) => {
    const rest = plain(n.body.slice(n.short.length));
    const fields = { question: words(n.question), also: words(n.also.join(" ")), keywords: words(n.keywords.join(" ")), short: words(plain(n.short)), body: words(rest) };
    return { note: n, fields };
  });
  const df = new Map();
  for (const e of entries) {
    const all = new Set();
    for (const f of Object.values(e.fields)) for (const s of f.keys()) all.add(s);
    for (const s of all) df.set(s, (df.get(s) || 0) + 1);
  }
  return { entries, df, n: entries.length };
}

// Returns { results: [{ id, score, found: [original words found], places: { word: [place, ...] } }] (best first, only notes with a match),
//           unknown: [words of the question that no note contains] }
export function search(index, question) {
  const q = words(question);
  const unknown = [...q].filter(([s]) => !index.df.has(s)).map(([, o]) => o);
  const results = [];
  for (const e of index.entries) {
    let score = 0;
    const places = {};
    for (const [s, orig] of q) {
      const df = index.df.get(s);
      if (!df) continue;
      const idf = Math.log(1 + index.n / df);
      for (const [place, w] of Object.entries(WEIGHTS)) {
        if (e.fields[place].has(s)) { score += idf * w; (places[orig] = places[orig] || []).push(place); }
      }
    }
    if (score > 0) results.push({ id: e.note.id, score, found: Object.keys(places), places });
  }
  results.sort((a, b) => b.score - a.score || (a.id < b.id ? -1 : 1));
  return { results, unknown };
}
