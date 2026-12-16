---
id: how-it-works
question: How does RFD4-Proteina work, in a few sentences?
topic: Designing with RFD4-Proteina
also: what kind of model is RFD4; flow matching; is it a diffusion model; autoencoder and latent; what is recycling; how many steps does generation take
keywords: flow matching; diffusion; noise; latent; autoencoder; recycling; steps; generation
refs: R2
status: draft
see: needs-proteinmpnn
---
RFD4-Proteina is a flow-matching model, a relative of diffusion models. From a description of what is given and what is to be designed, it starts from random noise and removes the noise in 60 steps until a structure and its sequence appear together.

- It does not work on atoms directly. An autoencoder, trained first and then kept frozen, describes every building block by one anchor point (the alpha carbon for an amino acid) and a vector of 32 numbers, the latent. A decoder turns anchors and latents back into all atoms and the identity of each residue.
- In each step the network reads its own result several times (recycling); the app uses 180 passes in all.
- The model is described in a preprint that has not been peer reviewed.

The chapters [[learn:opening-the-box]] and [[learn:generation]] describe the training and the generation.
