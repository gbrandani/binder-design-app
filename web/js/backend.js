// The only place where the page reads data. The pages call these methods and never know where the data come from.
// StaticBackend reads the files of a data folder (the demo). HttpBackend (the local Python service, server/service/) offers the same methods, reads the jobs of
// this machine and the pre-computed demo jobs side by side, and adds the calls that only a service can answer (upload, hotspot atoms, new job, status, run again).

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
  // Who is signed in. The static demo has no sign-in.
  me() { return Promise.resolve({ sign_in_required: false, signed_in: true, user: null }); }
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
  // Reference values of the metrics for tested designs of other groups (data/demo/reference.json); null if the data folder has none.
  reference() { return this._get("reference.json", "json").catch(() => null); }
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

const DEMO = "demo/"; // paths that start with this are read from the demo folder (a prefix that only exists in the page; local job paths start with jobs/)

export class HttpBackend extends StaticBackend {
  constructor(cfg) {
    super(cfg.dataRoot, cfg.help, { learn: cfg.learn, tutorial: cfg.tutorial });
    this.live = true;
    this.hosted = cfg.deployment === "hosted"; // a server for several people (a Hugging Face Space), not the computer of the person who reads the page
    this.apiRoot = cfg.apiRoot.replace(/\/$/, "");
    this.demoRoot = cfg.demoRoot ? cfg.demoRoot.replace(/\/$/, "") : null;
    this.demoJobs = new Map();
  }
  url(path) { return path.startsWith(DEMO) ? `${this.demoRoot}/${path.slice(DEMO.length)}` : super.url(path); }
  reference() { return this._get(DEMO + "reference.json", "json").catch(() => null); }

  // A call to the service; the answer is never remembered. An error carries the service's plain-text reason.
  async api(path, opts) {
    let r;
    try { r = await fetch(`${this.apiRoot}/${path}`, opts); } catch (e) { throw new Error(this.hosted ? "the server of this app did not answer (it may be starting or asleep; try again in a minute)" : "the service on this computer did not answer (is it running?)"); }
    if (!r.ok) {
      let why = "";
      try { why = (await r.json()).detail; } catch (e) { /* not JSON */ }
      throw new Error(why || `the service answered HTTP ${r.status}`);
    }
    return (r.headers.get("content-type") || "").includes("json") ? r.json() : r.text();
  }
  _demoIndex() {
    if (!this.demoRoot) return Promise.resolve({ targets: [], jobs: [] });
    return this._get(DEMO + "index.json", "json");
  }
  // The jobs of this machine that are done (index.json, written by the service) followed by the demo jobs; fresh at every call.
  async index() {
    const [demo, localRes] = await Promise.all([this._demoIndex(), this.localData === false ? null : fetch(this.url("index.json"), { cache: "no-store" })]); // localData is false when the sign-in is on and nobody is signed in
    const local = localRes && localRes.ok ? await localRes.json() : { targets: [], jobs: [] };
    return {
      ...demo, kind: "service", title: "Binder design",
      targets: [...local.targets.map((t) => ({ ...t, source: "local" })), ...demo.targets.map((t) => ({ ...t, source: "demo" }))],
      jobs: [...local.jobs.map((j) => ({ ...j, source: "local" })), ...demo.jobs.map((j) => ({ ...j, source: "demo", path: DEMO + j.path }))],
    };
  }
  async job(id) {
    const demo = (await this._demoIndex()).jobs.find((j) => j.id === id);
    if (!demo) return this.api(`jobs/${encodeURIComponent(id)}`); // a job of this machine, in any state
    if (!this.demoJobs.has(id)) {
      const job = await this._get(DEMO + demo.path, "json");
      this.demoJobs.set(id, { ...job, designs: job.designs.map((d) => ({ ...d, path: DEMO + d.path })) });
    }
    return this.demoJobs.get(id);
  }
  // ----- what only the service can do
  status() { return this.api("status"); }
  me() { return this.api("me"); }
  jobs() { return this.api("jobs"); }
  jobZipUrl(id) { return `${this.apiRoot}/jobs/${encodeURIComponent(id)}/download`; }   // a download: the whole job (designs, tables, sequences, input, full log) as one zip file
  fullLogUrl(id) { return `${this.apiRoot}/jobs/${encodeURIComponent(id)}/full-log`; }   // a download: the whole record of one job in one text file
  jobLog(id, lines = 60, seed = null) { return this.api(`jobs/${encodeURIComponent(id)}/log?lines=${lines}${seed == null ? "" : `&seed=${encodeURIComponent(seed)}`}`); }
  rerun(id) { return this.api(`jobs/${encodeURIComponent(id)}/rerun`, { method: "POST" }); }
  stopJob(id) { return this.api(`jobs/${encodeURIComponent(id)}/stop`, { method: "POST" }); }   // stops a waiting or running job; the finished designs stay
  inspect(file) { const f = new FormData(); f.append("file", file); return this.api("inspect", { method: "POST", body: f }); }
  // the record inside a design file (mmCIF written by this app): what was requested and the target file that was given
  designFile(file) { const f = new FormData(); f.append("file", file); return this.api("design-file", { method: "POST", body: f }); }
  hotspotRules() { return this.api("hotspot-rules"); }
  hotspotAtoms(file, { targets, residues, rule, seed }) {
    const f = new FormData();
    f.append("file", file);
    targets.forEach((t) => f.append("target", t));
    residues.forEach((r) => f.append("residue", r));
    f.append("rule", rule);
    f.append("seed", String(seed));
    return this.api("hotspot-atoms", { method: "POST", body: f });
  }
  createJob(file, { targets, binderLength, seeds, hotspots, title, rationale, basedOn }) {
    const f = new FormData();
    f.append("file", file);
    targets.forEach((t) => f.append("target", t));
    f.append("binder_length", binderLength);
    seeds.forEach((s) => f.append("seed", String(s)));
    hotspots.forEach((x) => f.append("hotspot", x));
    if (title) f.append("title", title);
    if (rationale) f.append("rationale", rationale);
    if (basedOn) f.append("based_on", basedOn);
    return this.api("jobs", { method: "POST", body: f });
  }
}

export async function makeBackend(configUrl = "config.json") {
  const r = await fetch(configUrl);
  if (!r.ok) throw new Error("config.json: HTTP " + r.status);
  const cfg = await r.json();
  if (cfg.backend === "http") return { backend: new HttpBackend(cfg), config: cfg };
  if (cfg.backend !== "static") throw new Error("this build knows the backends static and http, not " + cfg.backend);
  return { backend: new StaticBackend(cfg.dataRoot, cfg.help, { learn: cfg.learn, tutorial: cfg.tutorial }), config: cfg };
}
