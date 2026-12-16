#!/usr/bin/env python3
"""Draw the schematic figures of the Learn page (web/learn/figures/*.svg).

    python3 server/tools/make_learn_figures.py            write the files
    python3 server/tools/make_learn_figures.py --check    fail if the files on disk differ from what this script draws

All figures are our own drawings of ideas (sources R2, R15, R16, R17 of docs/references.md for the first two; the third, folding and design, shows the plain definition of the two directions); they are schematics, not data.
The numbers in them (attention weights, positions of the dots) are illustrative and are marked as such in the figures
and in the captions. Only the standard library is used; a fixed seed makes the drawing repeatable.

The first figure (folding and design) draws a real protein: the backbone coordinates of one design of the app's examples (data/demo, checked by check_demo_data.py)
are drawn as a ribbon cartoon by the small renderer in this file (a Catmull-Rom spline through the C-alpha atoms, ribbon width along the direction of the carbonyl
oxygen atoms, arrow heads on strands, depth sorted polygons with simple shading). Helices and strands are assigned from the angles of the C-alpha trace (a rough rule for drawing
only; it is not DSSP).
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "web" / "learn" / "figures"
EXAMPLE = REPO / "data" / "demo" / "jobs" / "pdl1__absolute" / "designs" / "seed103"    # the design drawn in the first figure (binder = chain A of design.pdb)

INK, INK2, GRID, BLUE, ORANGE, AQUA = "#191919", "#666666", "#c9c9c9", "#257de0", "#f47230", "#00b894"
FONT = 'font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif"'


def head(w, h, title, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">\n'
            f'<title id="t">{title}</title>\n<desc id="d">{desc}</desc>\n<rect width="{w}" height="{h}" fill="#ffffff"/>\n')


TEXT_SCALE = {"denoising": 1.14}                                   # the wide figure is shown smaller on the page, so its text is drawn larger
_scale = [1.0]


def text(x, y, s, size=14, fill=INK, anchor="middle", weight="normal", style="", font=FONT):
    size = round(size * _scale[0], 1)
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" {style} {font}>{s}</text>\n'


def attention():
    _scale[0] = 1.0
    w, h = 760, 345
    s = head(w, h, "Attention: one building block takes a weighted mix of all the others",
             "Seven building blocks in a row. Block 4 is highlighted. Arcs from every block to block 4 have widths that follow illustrative weights that add up to 1.")
    xs = [80 + 100 * i for i in range(7)]
    weights = [0.04, 0.08, 0.30, 0.12, 0.28, 0.14, 0.04]      # illustrative; they add up to 1
    assert abs(sum(weights) - 1.0) < 1e-9
    y0, q = 230, 3                                            # row height; the block that asks (index 3 = block 4)
    s += text(w / 2, 28, "Attention, in one picture", 17, weight="bold")
    s += text(w / 2, 50, "Block 4 asks: which other blocks matter for me?", 14, INK2)
    for i, x in enumerate(xs):
        if i == q:
            continue
        sag = 40 + 18 * abs(i - q)
        mid = (x + xs[q]) / 2
        wd = 1.5 + weights[i] * 26
        s += (f'<path d="M{x} {y0 - 24} Q{mid} {y0 - 24 - sag * 1.6} {xs[q]} {y0 - 24}" fill="none" stroke="{ORANGE}" stroke-width="{wd:.1f}" '
              f'stroke-linecap="round" opacity="0.75"/>\n')
        s += text(x, y0 + 62, f"weight {weights[i]:.2f}", 12, INK2)
    s += text(xs[q], y0 + 62, f"weight {weights[q]:.2f}", 12, INK2)
    for i, x in enumerate(xs):
        col = ORANGE if i == q else BLUE
        s += f'<circle cx="{x}" cy="{y0}" r="22" fill="{col}" opacity="{1.0 if i == q else 0.85}"/>\n'
        s += text(x, y0 + 5, str(i + 1), 15, "#ffffff", weight="bold")
        s += text(x, y0 + 44, "block", 12, INK2)
    s += text(w / 2, 328, "The weights add up to 1; a thick arc means a large weight. The numbers are illustrative, not taken from the model.", 12.5, INK2)
    s += "</svg>\n"
    return s


def jitter_points(rng, n, box):
    x0, y0, x1, y1 = box
    return [(rng.uniform(x0, x1), rng.uniform(y0, y1)) for _ in range(n)]


def chain_points(n, box):
    """An arrangement that looks like a small folded chain: a wavy curve in the box."""
    x0, y0, x1, y1 = box
    pts = []
    for i in range(n):
        u = i / (n - 1)
        pts.append((x0 + (x1 - x0) * (0.1 + 0.8 * u), (y0 + y1) / 2 + (y1 - y0) * 0.32 * math.sin(u * 2 * math.pi * 1.5) * (1 - 0.2 * u)))
    return pts


def denoising():
    _scale[0] = TEXT_SCALE["denoising"]
    w, h = 900, 560
    s = head(w, h, "How everything is encoded in a shared space, and how the design is made there",
             "Top: an autoencoder turns each building block into an anchor point and 32 numbers and back. Bottom: starting from noise, the anchor points of the binder move step by step into an arrangement, then the frozen decoder gives atoms and sequence.")
    s += text(20, 28, "Stage 1, beforehand and once: the autoencoder", 15, weight="bold", anchor="start")
    # boxes of stage 1
    def box(x, y, bw, bh, label, fill="#ffffff", stroke=INK2, lines=()):
        r = f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>\n'
        r += text(x + bw / 2, y + 24, label, 13.5, weight="bold")
        for k, ln in enumerate(lines):
            r += text(x + bw / 2, y + 44 + 17 * k, ln, 12.5, INK2)
        return r
    def arrow(x1, y1, x2, y2, label="", above=8):
        ang = math.atan2(y2 - y1, x2 - x1)
        hx, hy = x2 - 9 * math.cos(ang), y2 - 9 * math.sin(ang)
        px_, py_ = -math.sin(ang) * 4.5, math.cos(ang) * 4.5
        r = f'<line x1="{x1}" y1="{y1}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="{INK2}" stroke-width="1.6"/>\n'
        r += f'<polygon points="{x2},{y2} {hx + px_:.1f},{hy + py_:.1f} {hx - px_:.1f},{hy - py_:.1f}" fill="{INK2}"/>\n'
        if label:
            r += text((x1 + x2) / 2, y1 - above, label, 12.5, INK2)
        return r
    s += box(20, 50, 190, 78, "Building block", lines=("amino acid, nucleotide,", "sugar: all its atoms"))
    s += arrow(212, 89, 290, 89, "encoder")
    s += box(292, 50, 300, 78, "A point and 32 numbers", fill="#e8f1fc", stroke=BLUE,
             lines=("anchor point: where the block is", "32 numbers: what it is, how it is shaped"))
    s += arrow(594, 89, 672, 89, "decoder")
    s += box(674, 50, 206, 78, "Atoms and identity", lines=("rebuilt from the point", "and the 32 numbers"))
    s += text(450, 152, "Trained until the output matches the input. After that it is frozen: it no longer changes.", 13, INK2)
    s += f'<line x1="20" y1="170" x2="880" y2="170" stroke="{GRID}" stroke-width="1"/>\n'
    s += text(20, 198, "Stage 2: the design network generates points and numbers (the blue box), not atoms", 15, weight="bold", anchor="start")
    # panels
    px = [20, 190, 360, 530]
    labels = ["step 0: noise", "step 20", "step 40", "step 60: done"]
    ts = [0.0, 1 / 3, 2 / 3, 1.0]
    rng = random.Random(7)
    n = 11
    start = jitter_points(rng, n, (60, 262, 150, 350))
    end = chain_points(n, (62, 262, 150, 350))
    py, ph, pw = 215, 170, 150
    for k, x in enumerate(px):
        s += f'<rect x="{x}" y="{py}" width="{pw}" height="{ph}" rx="8" fill="#e8f1fc" stroke="{BLUE}" stroke-width="1.5"/>\n'
        # the target: given and fixed
        s += f'<path d="M{x + 14} {py + 14} q16 -6 30 4 q10 20 -2 36 q-20 14 -34 -6 q-6 -18 6 -34z" fill="#9a9a9a" opacity="0.9"/>\n'
        s += text(x + 100, py + 36, "target (fixed)", 11.5, INK2)
        t = ts[k]
        pts = [((1 - t) * (a[0] - 60) + t * (b[0] - 60) + x + 12, (1 - t) * (a[1] - 262) + t * (b[1] - 262) + py + 62 + 8) for a, b in zip(start, end)]
        if t == 1.0:
            d = "M" + " L".join(f"{p[0]:.1f} {p[1]:.1f}" for p in pts)
            s += f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-width="2" opacity="0.55"/>\n'
        for p in pts:
            s += f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="5" fill="{BLUE}"/>\n'
        s += text(x + pw / 2, py + ph + 20, labels[k], 13)
        if k < 3:
            s += arrow(x + pw + 3, py + ph / 2, px[k + 1] - 4, py + ph / 2)
    s += arrow(684, py + ph / 2, 760, py + ph / 2, "decoder", above=10)
    s += text(722, py + ph / 2 + 22, "(frozen)", 12.5, INK2)
    s += box(764, py + 40, 116, 90, "Atoms and", lines=("sequence",))
    s += f'<path d="M780 {py + 112} q10 -16 20 0 t20 0 t20 0 t20 0" fill="none" stroke="{ORANGE}" stroke-width="3" stroke-linecap="round"/>\n'
    s += text(450, 462, "Each dot is the anchor point of one building block of the binder. Each also carries 32 numbers (not drawn). The target stays fixed.", 13, INK2)
    s += text(450, 482, "At every step the network is told how far along the process is and moves the points and changes the numbers a little.", 13, INK2)
    s += text(450, 514, "Schematic. The positions of the dots are illustrative; the real paths and the real number of dots are those of a run.", 12.5, INK2)
    s += "</svg>\n"
    return s


# ---------------------------------------------------------------- ribbon cartoon of a real chain (standard library only)
def vsub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def vadd(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def vmul(a, s): return (a[0]*s, a[1]*s, a[2]*s)
def dot(a, b): return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def norm(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0]/n, a[1]/n, a[2]/n)

def read_backbone(path, chain):
    """[(residue name, CA, O)] of the first model of one chain of a PDB file."""
    res, cur = [], None
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    for line in lines:
        if line.startswith("ENDMDL"): break
        if not line.startswith("ATOM") or line[21] != chain: continue
        key = (line[22:27])
        if cur is None or cur[0] != key:
            cur = [key, line[17:20], None, None]; res.append(cur)
        at = line[12:16].strip()
        xyz = (float(line[30:38]), float(line[38:46]), float(line[46:54]))
        if at == "CA": cur[2] = xyz
        elif at == "O": cur[3] = xyz
    return [(r[1], r[2], r[3]) for r in res]

def dihedral(p0, p1, p2, p3):
    b0, b1, b2 = vsub(p0, p1), vsub(p2, p1), vsub(p3, p2)
    b1 = norm(b1)
    v, w = vsub(b0, vmul(b1, dot(b0, b1))), vsub(b2, vmul(b1, dot(b2, b1)))
    return math.degrees(math.atan2(dot(cross(b1, v), w), dot(v, w)))


def angle(p0, p1, p2):
    a, b = norm(vsub(p0, p1)), norm(vsub(p2, p1))
    return math.degrees(math.acos(max(-1.0, min(1.0, dot(a, b)))))


def secondary(ca):
    """'H' (helix), 'E' (strand) or 'C' (loop) for each C-alpha atom, from the virtual bond angle and the virtual torsion angle of the C-alpha trace: helix about 91 degrees and
    +50 degrees, strand about 120 degrees and -170 or +190 degrees. A rule for drawing only; it is not DSSP."""
    n = len(ca)
    kind = ["C"] * n
    for r in range(1, n - 1):
        ang = angle(ca[r - 1], ca[r], ca[r + 1])
        tors = []
        if r >= 2:
            tors.append(dihedral(ca[r - 2], ca[r - 1], ca[r], ca[r + 1]))
        if r <= n - 3:
            tors.append(dihedral(ca[r - 1], ca[r], ca[r + 1], ca[r + 2]))
        if tors and 80 <= ang <= 102 and all(35 <= x <= 70 for x in tors):
            kind[r] = "H"
        elif tors and 105 <= ang <= 140 and all(abs(x) >= 100 for x in tors):
            kind[r] = "E"
    return kind


def runs(ss):
    out, i = [], 0
    while i < len(ss):
        j = i
        while j + 1 < len(ss) and ss[j + 1] == ss[i]: j += 1
        out.append((ss[i], i, j)); i = j + 1
    return out

def clean(ss):
    ss = list(ss)
    for k in range(1, len(ss) - 1):                  # a single odd residue inside a helix or a strand takes the type of its neighbours
        if ss[k - 1] == ss[k + 1] != "C" and ss[k] != ss[k - 1]:
            ss[k] = ss[k - 1]
    for t, i, j in runs(ss):
        if (t == "H" and j - i + 1 < 5) or (t == "E" and j - i + 1 < 3):
            for k in range(i, j + 1): ss[k] = "C"
    return ss

def catmull(p0, p1, p2, p3, t):
    t2, t3 = t*t, t*t*t
    return tuple(0.5 * ((2*b) + (-a + c) * t + (2*a - 5*b + 4*c - d) * t2 + (-a + 3*b - 3*c + d) * t3) for a, b, c, d in zip(p0, p1, p2, p3))

def smooth(points, ss, which="E", times=2):
    pts = list(points)
    for _ in range(times):
        new = list(pts)
        for i in range(1, len(pts) - 1):
            if ss[i] == which or ss[i-1] == which or ss[i+1] == which:
                new[i] = tuple((a + 2*b + c) / 4 for a, b, c in zip(pts[i-1], pts[i], pts[i+1]))
        pts = new
    return pts

def build(path, chain, sub=6):
    bb = [r for r in read_backbone(path, chain) if r[1] and r[2]]
    names = [r[0] for r in bb]; ca = [r[1] for r in bb]; ox = [r[2] for r in bb]
    ss = clean(secondary(ca))
    ca_s = smooth(ca, ss, "E", 2)
    # guide vectors: from CA to O, made perpendicular to the chain direction and given one sign along the chain
    n = len(ca_s); guides = []
    for i in range(n):
        t = norm(vsub(ca_s[min(i+1, n-1)], ca_s[max(i-1, 0)]))
        g = vsub(ox[i], ca[i]); g = norm(vsub(g, vmul(t, dot(g, t))))
        if guides and dot(g, guides[-1]) < 0: g = vmul(g, -1)
        guides.append(g)
    # spline points
    P, W, S, I = [], [], [], []
    for i in range(n - 1):
        p0, p1, p2, p3 = ca_s[max(i-1, 0)], ca_s[i], ca_s[i+1], ca_s[min(i+2, n-1)]
        for k in range(sub):
            t = k / sub
            P.append(catmull(p0, p1, p2, p3, t))
            W.append(norm(vadd(vmul(guides[i], 1 - t), vmul(guides[i+1], t))))
            S.append(ss[i] if t < 0.5 else ss[i+1]); I.append(i + t)
    P.append(ca_s[-1]); W.append(guides[-1]); S.append(ss[-1]); I.append(n - 1)
    return dict(P=P, W=W, S=S, I=I, ss=ss, names=names, n=n)

def pca_axes(pts):
    n = len(pts); c = tuple(sum(p[i] for p in pts) / n for i in range(3))
    q = [vsub(p, c) for p in pts]
    cov = [[sum(v[i] * v[j] for v in q) / n for j in range(3)] for i in range(3)]
    axes = []
    for k in range(3):
        v = (0.3, 0.5, 0.8) if k == 0 else (0.8, -0.3, 0.2)
        for _ in range(200):
            w = tuple(sum(cov[i][j] * v[j] for j in range(3)) for i in range(3))
            for a in axes: w = vsub(w, vmul(a, dot(w, a)))
            v = norm(w)
        axes.append(v)
        lam = dot(v, tuple(sum(cov[i][j] * v[j] for j in range(3)) for i in range(3)))
        cov = [[cov[i][j] - lam * v[i] * v[j] for j in range(3)] for i in range(3)]
    axes[2] = cross(axes[0], axes[1])
    return c, axes

def rot(v, ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    x, y, z = v
    if ax == "x": return (x, c*y - s*z, s*y + c*z)
    if ax == "y": return (c*x + s*z, y, -s*x + c*z)
    return (c*x - s*y, s*x + c*y, z)

def mix(c1, c2, t):
    return tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))

def hexcol(c): return "#%02x%02x%02x" % c

def render(m, box, tilt=(20, -25, 0), base=(244, 114, 48), half=dict(H=1.5, E=1.25), head=2.7, tube=2.5, persp=140.0, fog=0.3):
    x0, y0, w, h = box
    c, axes = pca_axes(m["P"])
    def view(p):
        q = vsub(p, c); q = (dot(q, axes[0]), dot(q, axes[1]), dot(q, axes[2]))
        for ax, deg in zip("xyz", tilt): q = rot(q, ax, deg)
        return q
    def vdir(d):
        q = (dot(d, axes[0]), dot(d, axes[1]), dot(d, axes[2]))
        for ax, deg in zip("xyz", tilt): q = rot(q, ax, deg)
        return q
    P3 = [view(p) for p in m["P"]]; W3 = [vdir(v) for v in m["W"]]
    n = len(P3)
    # tangents and ribbon edges
    T3 = [norm(vsub(P3[min(k+1, n-1)], P3[max(k-1, 0)])) for k in range(n)]
    W3 = [norm(vsub(W3[k], vmul(T3[k], dot(W3[k], T3[k])))) for k in range(n)]
    # strand arrow heads: widen at the last 1.6 residues of each strand and end in a point
    hw = [half.get(m["S"][k], 0.0) for k in range(n)]
    for t, i, j in runs([m["S"][k] for k in range(n)]):
        if t != "E": continue
        end_i = m["I"][j]; start_i = end_i - 1.6
        for k in range(i, j + 1):
            if m["I"][k] >= start_i:
                u = min(1.0, (m["I"][k] - start_i) / 1.6)
                hw[k] = head * (1 - u) + 0.05
    # project: perspective, then fit into the box
    def proj(q):
        f = persp / (persp - q[2]); return (q[0] * f, -q[1] * f, q[2])
    items = []
    L = norm((-0.45, 0.65, 0.75))
    zs = [q[2] for q in P3]; zmin, zmax = min(zs), max(zs)
    def shade(nrm, z, col):
        d = abs(dot(nrm, L)); t = 0.30 + 0.70 * d
        col = mix((70, 28, 8), col, t) if t < 1 else col
        return mix(col, (255, 255, 255), fog * (1 - (z - zmin) / ((zmax - zmin) or 1)))
    for k in range(n - 1):
        a, b = k, k + 1
        sa, sb = m["S"][a], m["S"][b]
        if sa == "C" or sb == "C":
            pa, pb = proj(P3[a]), proj(P3[b]); z = (P3[a][2] + P3[b][2]) / 2
            items.append(("t", z, pa, pb, shade(norm((0.3, 0.4, 1.0)), z, mix(base, (255, 255, 255), 0.15))))
            continue
        pts3 = [vadd(P3[a], vmul(W3[a], hw[a])), vadd(P3[b], vmul(W3[b], hw[b])), vadd(P3[b], vmul(W3[b], -hw[b])), vadd(P3[a], vmul(W3[a], -hw[a]))]
        e1 = vsub(P3[b], P3[a]); e2 = vmul(W3[a], 1.0)
        nrm = norm(cross(e1, e2)) if dot(e1, e1) > 1e-9 else (0, 0, 1)
        z = sum(q[2] for q in pts3) / 4
        items.append(("q", z, [proj(q) for q in pts3], None, shade(nrm, z, base)))
    xs = [p[0] for it in items for p in ([it[2], it[3]] if it[0] == "t" else it[2])]
    ys = [p[1] for it in items for p in ([it[2], it[3]] if it[0] == "t" else it[2])]
    s = min(w / ((max(xs) - min(xs)) or 1), h / ((max(ys) - min(ys)) or 1))
    ox = x0 + (w - s * (max(xs) - min(xs))) / 2 - s * min(xs); oy = y0 + (h - s * (max(ys) - min(ys))) / 2 - s * min(ys)
    f = lambda p: f"{ox + s * p[0]:.1f} {oy + s * p[1]:.1f}"
    out = []
    for it in sorted(items, key=lambda it: it[1]):
        col = hexcol(it[4])
        if it[0] == "t":
            out.append(f'<path d="M{f(it[2])}L{f(it[3])}" stroke="{col}" stroke-width="{tube * s / 4.5:.1f}" stroke-linecap="round" fill="none"/>')
        else:   # the stroke has the colour of the fill, so that no seam shows between neighbouring polygons; its width and joins are set on the group
            out.append(f'<path d="M{"L".join(f(p) for p in it[2])}Z" fill="{col}" stroke="{col}"/>')
    return out, s


def folding_and_design():
    """Two directions between a sequence and a structure. The letters are the start of the sequence of one design of the app's examples and the ribbon is the
    structure of the same design (EXAMPLE); the arrows and the layout are our own drawing."""
    _scale[0] = 1.0
    seq = json.loads((EXAMPLE / "sequence.json").read_text())["binder"]
    m = build(str(EXAMPLE / "design.pdb"), "A")
    assert m["n"] == len(seq), "the structure and the sequence of the example do not have the same length"
    w, h = 792, 372
    helices = [j - i + 1 for kind, i, j in runs(m["ss"]) if kind == "H"]
    number = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}.get(len(helices), str(len(helices)))
    lengths = ", ".join(str(n) for n in helices[:-1]) + (" and " if len(helices) > 1 else "") + str(helices[-1])
    helices_text = f"{number} helices ({lengths} amino acids long, found from the C-alpha angles), drawn as spirals and joined by short loops"
    s = head(w, h, "Folding and design are opposite directions between a sequence and a structure",
             f"On the left the first 24 letters of the amino acid sequence of a designed protein of {len(seq)} amino acids, written one letter per amino acid. On the right the folded three-dimensional "
             f"structure of the same protein drawn as an orange ribbon: {helices_text}. A blue arrow from the sequence to the structure is labelled folding, "
             "structure prediction; an orange arrow from the structure back to the sequence is labelled design.")
    s += text(w / 2, 30, "Two directions between a sequence and a structure", 17, weight="bold")
    top, bh = 58, 212                                          # top and height of the two boxes
    mid = top + bh / 2
    # left: the start of the sequence, as letters in small boxes (3 rows of 8)
    s += f'<rect x="20" y="{top}" width="220" height="{bh}" rx="12" fill="#ffffff" stroke="{GRID}" stroke-width="2"/>\n'
    y0 = top + 52
    for i, ch in enumerate(seq[:24]):
        r, c = divmod(i, 8)
        x, y = 36 + 24 * c, y0 + 30 * r
        s += f'<rect x="{x}" y="{y}" width="21" height="23" rx="4" fill="{BLUE}" opacity="0.14"/>\n'
        s += text(x + 10.5, y + 16.5, ch, 13, INK, weight="bold", font='font-family="ui-monospace, SFMono-Regular, Menlo, monospace"')
    s += text(130, y0 + 30 * 3 + 12, f"… {len(seq)} letters in all", 12.5, INK2)
    s += text(130, top + bh + 24, "Amino acid sequence", 15, weight="bold")
    s += text(130, top + bh + 44, "a text of letters, one per amino acid", 12.5, INK2)
    # right: the same protein as a ribbon
    s += f'<rect x="502" y="{top}" width="270" height="{bh}" rx="12" fill="#ffffff" stroke="{GRID}" stroke-width="2"/>\n'
    els, _ = render(m, (514, top + 12, 246, bh - 24))
    s += '<g stroke-width="0.7" stroke-linejoin="round">\n' + "\n".join(els) + "\n</g>\n"
    s += text(637, top + bh + 24, "Three-dimensional structure", 15, weight="bold")
    s += text(637, top + bh + 44, "where every atom sits in space", 12.5, INK2)
    # the two arrows
    y1, y2 = mid - 30, mid + 22
    s += f'<path d="M256 {y1} L486 {y1}" stroke="{BLUE}" stroke-width="5" stroke-linecap="round"/>\n<path d="M486 {y1} l-14 -9 m14 9 l-14 9" fill="none" stroke="{BLUE}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>\n'
    s += text(371, y1 - 20, "Folding", 16, BLUE, weight="bold")
    s += text(371, y1 + 26, "structure prediction", 12.5, INK2)
    s += f'<path d="M486 {y2 + 14} L256 {y2 + 14}" stroke="{ORANGE}" stroke-width="5" stroke-linecap="round"/>\n<path d="M256 {y2 + 14} l14 -9 m-14 9 l14 9" fill="none" stroke="{ORANGE}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>\n'
    s += text(371, y2 + 40, "Design", 16, ORANGE, weight="bold")
    s += text(371, y2 + 60, "from a structure, or a wanted function,", 12.5, INK2)
    s += text(371, y2 + 77, "to a sequence that gives it", 12.5, INK2)
    s += text(w / 2, 338, f"Both sides show the same design of the app's examples (PD-L1, seed 103; {len(seq)} amino acids).", 12.5, INK2)
    s += text(w / 2, 356, "The ribbon is drawn from the coordinates of the design (helices found from C-alpha angles).", 12.5, INK2)
    s += "</svg>\n"
    return s


FIGURES = {"attention.svg": attention, "denoising.svg": denoising, "folding-and-design.svg": folding_and_design}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    bad = 0
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in FIGURES.items():
        want = fn()
        p = OUT / name
        if a.check:
            if not p.is_file() or p.read_text(encoding="utf-8") != want:
                print(f"DIFFERS: {p}")
                bad += 1
        else:
            p.write_text(want, encoding="utf-8")
            print(f"wrote {p}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
