# Sources of the figures of the Learn page

Every file of this folder (`*.svg`, `*.png`) has a row here; `tests/test_learn_reference.py` checks it. The figures are our own drawings, written as text (SVG) by
`server/tools/make_learn_figures.py`, so that they are small in the repository, can be compared line by line, and carry no third-party artwork.

| File | What it is | Source | Licence status |
| --- | --- | --- | --- |
| `attention.svg` | one building block takes a weighted mix of the others | own drawing, `server/tools/make_learn_figures.py`; idea after Vaswani et al. 2017 (R15) | own work, Apache-2.0 like the repository |
| `denoising.svg` | the two stages: autoencoder, design network, decoder | own drawing, same script; content from R2 | own work, Apache-2.0 like the repository |
| `folding-and-design.svg` | folding (sequence to structure) and design (the other way round); the letters and the ribbon are the sequence and the backbone of one design of the app's examples (`data/demo/jobs/pdl1__absolute/designs/seed103`, binder chain A) | own drawing, same script, which draws the ribbon from the coordinates (a small renderer in the script, standard library only); the plain definition of the two directions; no third-party figure was copied or traced | own work, Apache-2.0 like the repository |
