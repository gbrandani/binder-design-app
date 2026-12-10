// The only place where the page reads data. The pages call these methods and never know where the data come from.
// StaticBackend reads the files of a data folder (the demo). A later HttpBackend (Python service) must offer the same methods.

export class StaticBackend {
  constructor(root, helpUrl, pagesUrls = {}) {
    this.root = root.replace(/\/$/, "");
    this.helpUrl = helpUrl;
    this.pagesUrls = pagesUrls; // { learn: url, tutorial: url }: the chapter files of the Learn and Tutorial pages
    this.cache = new Map();
  }
  url(path) { return `${this.root}/${path}`; }

  async _get(path, kind) {
    const key = kind + ":" + path;
    if (!this.cache.has(key)) {
      this.cache.set(key, (async () => {
        const r = await fetch(this.url(path));
        if (!r.ok) throw new Error(`${path}: HTTP ${r.status}`);
        if (kind === "json") return r.json();
        if (kind === "text") return r.text();
        const buf = new Uint8Array(await r.arrayBuffer());
        if (kind === "bytes") return buf;
        if (kind === "gztext") { // a .gz file; if a server already removed the compression, the bytes are plain text
          if (buf[0] === 0x1f && buf[1] === 0x8b) {
            const stream = new Blob([buf]).stream().pipeThrough(new DecompressionStream("gzip"));
            return new Response(stream).text();
          }
          return new TextDecoder().decode(buf);
        }
        throw new Error("unknown kind " + kind);
      })());
      this.cache.get(key).catch(() => this.cache.delete(key)); // a failed request is not remembered
    }
    return this.cache.get(key);
  }

  index() { return this._get("index.json", "json"); }
  // The help notes (built by server/tools/build_help.py). They are part of the page, not of the data folder.
  async help() {
    if (!this._help) this._help = fetch(this.helpUrl).then((r) => { if (!r.ok) throw new Error(`${this.helpUrl}: HTTP ${r.status}`); return r.json(); }).catch((e) => { this._help = null; throw e; });
    return this._help;
  }
  // The chapters of the Learn page or the steps of the Tutorial (built by server/tools/build_pages.py). Part of the page, like the help notes.
  pages(section) {
    this._pages = this._pages || {};
    if (!this._pages[section]) {
      this._pages[section] = fetch(this.pagesUrls[section]).then((r) => { if (!r.ok) throw new Error(`${this.pagesUrls[section]}: HTTP ${r.status}`); return r.json(); })
        .catch((e) => { delete this._pages[section]; throw e; });
    }
    return this._pages[section];
  }
  dictionary() { return this._get("metrics.json", "json"); }
  async job(id) {
    const idx = await this.index();
    const ref = idx.jobs.find((j) => j.id === id);
    if (!ref) throw new Error("no such job: " + id);
    return this._get(ref.path, "json");
  }
  // Everything small about one design: metrics, sequences, per-residue confidence.
  async design(job, did) {
    const d = job.designs.find((x) => x.id === did);
    if (!d) throw new Error(`no such design: ${did}`);
    const [m, sequence, esm] = await Promise.all([
      this._get(`${d.path}/metrics.json`, "json"), this._get(`${d.path}/sequence.json`, "json"), this._get(`${d.path}/esmfold2.json`, "json")]);
    return { id: did, path: d.path, seed: d.seed, metrics: m.metrics, generation: m.generation, sequence, esm };
  }
  // All designs of a job, in the order of the job file.
  designs(job) { return Promise.all(job.designs.map((d) => this.design(job, d.id))); }
  async pae(design) {
    const bytes = await this._get(`${design.path}/${design.esm.pae.file}`, "bytes");
    const n = design.esm.pae.shape[0];
    if (bytes.length !== n * n) throw new Error(`PAE file has ${bytes.length} bytes, expected ${n * n}`);
    return { n, step: design.esm.pae.step_angstrom, data: bytes };
  }
  designPdb(design) { return this._get(`${design.path}/design.pdb`, "text"); }
  predictedCif(design) { return this._get(`${design.path}/esmfold2.cif.gz`, "gztext"); }
  fileUrl(design, name) { return this.url(`${design.path}/${name}`); }
}

export async function makeBackend(configUrl = "config.json") {
  const r = await fetch(configUrl);
  if (!r.ok) throw new Error("config.json: HTTP " + r.status);
  const cfg = await r.json();
  if (cfg.backend !== "static") throw new Error("this build only knows the static backend");
  return { backend: new StaticBackend(cfg.dataRoot, cfg.help, { learn: cfg.learn, tutorial: cfg.tutorial }), config: cfg };
}
