#!/usr/bin/env python3
"""Draw the schematic figures of the Learn page (web/learn/figures/*.svg).

    python3 server/tools/make_learn_figures.py            write the files
    python3 server/tools/make_learn_figures.py --check    fail if the files on disk differ from what this script draws

All figures are our own drawings of ideas (sources R2, R15, R16, R17 of docs/references.md for the first two; the third, folding and design, shows the plain definition of the two directions); they are schematics, not data.
The numbers in them (attention weights, positions of the dots) are illustrative and are marked as such in the figures
and in the captions. Only the standard library is used; a fixed seed makes the drawing repeatable.
"""
import argparse
import math
import random
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "web" / "learn" / "figures"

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


def folding_and_design():
    """Two directions between a sequence and a structure. Own drawing; the letters and the shape of the fold are illustrations."""
    _scale[0] = 1.0
    w, h = 760, 330
    s = head(w, h, "Folding and design are opposite directions between a sequence and a structure",
             "On the left an amino acid sequence written as letters, on the right a folded three-dimensional structure drawn as a ribbon. A blue arrow from the sequence to the structure is labelled folding, structure prediction. An orange arrow from the structure back to the sequence is labelled design.")
    s += text(w / 2, 30, "Two directions between a sequence and a structure", 17, weight="bold")
    # left: the sequence, as a row of letters in small boxes (an illustrative sequence, two rows)
    letters = "MKTAYIAKQRLEHDSGVNFWPC"
    s += f'<rect x="30" y="85" width="220" height="130" rx="12" fill="#ffffff" stroke="{GRID}" stroke-width="2"/>\n'
    for i, ch in enumerate(letters):
        r, c = divmod(i, 8)
        x, y = 46 + 24 * c, 104 + 26 * r
        s += f'<rect x="{x}" y="{y}" width="21" height="21" rx="4" fill="{BLUE}" opacity="0.14"/>\n'
        s += text(x + 10.5, y + 15.5, ch, 13, INK, weight="bold", font='font-family="ui-monospace, SFMono-Regular, Menlo, monospace"')
    s += text(140, 236, "Amino acid sequence", 15, weight="bold")
    s += text(140, 256, "a text of letters, one per amino acid", 12.5, INK2)
    # right: a folded chain drawn as a thick ribbon with a helix and a loop (illustrative)
    s += f'<rect x="510" y="85" width="220" height="130" rx="12" fill="#ffffff" stroke="{GRID}" stroke-width="2"/>\n'
    helix = "M528 190 c10 -34 22 -34 30 -6 c8 -34 20 -34 28 -6 c8 -34 20 -34 28 -6"
    s += f'<path d="{helix}" fill="none" stroke="{ORANGE}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>\n'
    s += f'<path d="M614 170 C640 160 650 120 676 112 C700 106 712 128 700 150 C690 168 664 160 668 138" fill="none" stroke="{AQUA}" stroke-width="7" stroke-linecap="round"/>\n'
    s += f'<path d="M541 118 L600 118" fill="none" stroke="{BLUE}" stroke-width="7" stroke-linecap="round"/>\n'
    s += f'<path d="M600 118 l-10 -9 m10 9 l-10 9" fill="none" stroke="{BLUE}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>\n'
    s += text(620, 236, "Three-dimensional structure", 15, weight="bold")
    s += text(620, 256, "where every atom sits in space", 12.5, INK2)
    # the two arrows
    s += f'<path d="M270 128 L490 128" stroke="{BLUE}" stroke-width="5" stroke-linecap="round"/>\n<path d="M490 128 l-14 -9 m14 9 l-14 9" fill="none" stroke="{BLUE}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>\n'
    s += text(380, 108, "Folding", 16, BLUE, weight="bold")
    s += text(380, 152, "structure prediction", 12.5, INK2)
    s += f'<path d="M490 172 L270 172" stroke="{ORANGE}" stroke-width="5" stroke-linecap="round"/>\n<path d="M270 172 l14 -9 m-14 9 l14 9" fill="none" stroke="{ORANGE}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>\n'
    s += text(380, 198, "Design", 16, ORANGE, weight="bold")
    s += text(380, 217, "from a structure, or a wanted function,", 12.5, INK2)
    s += text(380, 234, "to a sequence that gives it", 12.5, INK2)
    s += text(w / 2, 304, "Schematic. The letters and the shape of the fold are illustrations, not a real protein.", 12.5, INK2)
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
