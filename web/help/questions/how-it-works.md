---
id: how-it-works
question: How does RFD4-Proteina work, in a few sentences?
topic: Designing with RFD4-Proteina
also: what kind of model is RFD4; flow matching; is it a diffusion model; autoencoder and latent; what is recycling; how many steps does generation take
keywords: flow matching; diffusion; noise; latent; autoencoder; recycling; steps; generation
source: RFD4 note, sections 1 and 8
status: draft
see: needs-proteinmpnn
---
It is a generative flow-matching model (a relative of diffusion models). From a problem sheet saying what is given and what is to be designed, it starts from random noise and removes the noise in about 60 steps until a structure and its sequence appear together.

- It does not work on atoms directly. A separately trained autoencoder, frozen while the main model is trained, describes every building block by one anchor point (the alpha carbon for an amino acid) and a vector of 32 numbers, the latent. A decoder turns anchors and latents back into all atoms and the residue identity.
- In each step the network re-reads its own state several times (recycling).
- The preprint (Baker lab and NVIDIA, bioRxiv, posted 2026-11-15) is not peer reviewed.
