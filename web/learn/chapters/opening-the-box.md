---
id: opening-the-box
title: Opening the box
order: 5
summary: What the model was asked to do while it learned, the two networks inside it, what the shared latent space is, and how all this compares with ESM3.
status: draft
refs: R2
tutorial: before-generate
---
You have chosen a target, hotspots and a length. Before you press Generate, a question: what is the thing that will produce your binder? Not a recipe of rules about binders, and not a search through a library of known proteins. It is a model that learned, from a very large number of examples, to fill in what was left out. This chapter opens the box.

> **Principle.** The model learned through fill-in-the-blank exercises. Training showed it a structure with some parts revealed and some hidden, and asked it to restore the hidden parts. Designing a binder is one such exercise: the target is revealed, the binder is hidden.

## In short

- **The task.** In training, some parts of an example are shown to the model and the rest is hidden. The model learns to restore the hidden part.
- **Two networks.** An autoencoder, trained first and then frozen, turns every building block into a compact description. A second network, trained on those descriptions, generates new ones.
- **One space.** Amino acids, nucleotides and sugars are described by the same kind of object, so one network can work on all of them.
- **Compared with ESM3.** The idea of hidden and revealed parts is shared with ESM3. What is hidden, how structure is represented and how generation works differ (table at the end).

## The task: hide part of an example, ask for it back

Think of how you might practise a language: a sentence with a word blanked out, and you fill in the word. Which word is blanked decides which skill you practise. This comparison is ours, and only an aid.

The training of this model works in the same way. The supplement states: "Training tasks are constructed by selecting which parts of an example to reveal to the model as conditioning and which to ask the network to generate". The table of tasks (Table S4 of the supplement) includes:

| Revealed | Hidden: the model must generate |
| --- | --- |
| nothing | a whole new protein (structure and sequence) |
| the sequence | the structure |
| the backbone | the sequence (and the side chains) |
| the atoms of a motif | a protein built around it |
| the target's coordinates and sampled interface hotspots | a binder |

The rows are our shortening of the paper's table, which has more tasks. Two points matter for you.

- The hiding is chosen by the task, as the table shows. It is not random position by position. We read this as a difference from ESM3, which masks randomly.
- A hotspot, a secondary-structure label, a fold class and so on are further things that can be revealed. They enter the network as separate inputs, described in the supplement as "conditions".

When you ask for a binder, you pose the last row of the table. That is what [[learn:training-data]] said, and it is why the hotspots of [[learn:hotspots-in-training]] look the way they do.

## Two networks

The model is built of two separately trained networks.

### 1. The autoencoder, trained first, then frozen

Atoms are many, and their numbers are of little use to a network if given one by one. So the authors first trained an **autoencoder**: a pair of networks, an encoder and a decoder, trained so that the decoder can rebuild what the encoder compressed. The encoder turns every building block (an amino acid, a nucleotide, a sugar) into two things:

- one **anchor point**, whose position says where the block is (the alpha carbon for an amino acid);
- a list of **32 numbers**, called the **latent vector**, which describes the identity of the block and how its atoms are arranged locally.

The decoder takes anchors and latent vectors and gives back all the atoms and the identity of each residue.

The autoencoder was trained from scratch, first and alone (about 4,000 graphics-card hours on the type of card the authors used). It was then kept **frozen**: it does not change while the second network is trained. A further training step made the decoder favour physically plausible structures, using an energy term from the Rosetta software; the authors report that this reduced severe bond-angle deviations by 62%, compared with fine-tuning on reconstruction alone.

What do the 32 numbers mean? They are a description the autoencoder learned, not a table of properties. We found no statement in the paper of what any single number stands for. There is evidence that distances in this space follow chemistry: for 44% of modified amino acids the nearest neighbour in the space is the unmodified amino acid they come from, and for 99% of RNA nucleotides it is the DNA nucleotide of the same kind.

### 2. The flow network, which works in that space

The second network is a **transformer**, the type of network behind modern language models, and it is trained to generate in the autoencoder's space. It does not generate atoms. It generates anchor points and latent vectors, and the frozen decoder turns them into atoms and sequence at the end.

Inside, it keeps two sets of numbers. A **single** representation holds one vector for every building block. A **pair** representation holds one for every pair of blocks, with distances, bonds and chain membership. The network has 14 layers; the pair information steers the attention in each, and the pair track is updated every other layer with triangle multiplicative updates, an operation the supplement takes from AlphaFold 2. The conditions of your problem (the coordinates that are given, the sequence, the hotspots) enter as inputs to these representations.

At each step the network outputs how to move the anchors and change the latent vectors, a guess of the residue identity, and the correspondence of motif residues. The chapter [[learn:generation]] describes how these steps add up to a design.

Training of this second network took far more effort than the first: about 16,000 graphics-card hours of pretraining and about 2,000 of fine-tuning. For comparison, generating one design on the graphics card of this app took 60 to 98 seconds in our pilot with PD-L1 (binders of 71 to 113 residues).

## What "one shared space" means, and what it does not

It means that amino acids, modified amino acids, nucleotides and sugars are all described by an anchor and 32 numbers, so one network can design across them. It does not mean that hotspots, secondary-structure labels and the other conditions are mixed into that space. They are separate inputs to the transformer.

## Compared with ESM3

If you know the protein language model ESM3, the picture is partly familiar. Our comparison, with what the two papers say:

| | ESM3 | RFD4-Proteina |
| --- | --- | --- |
| What is hidden in training | positions in its tracks (sequence, structure, function and others), chosen at random, with a varying share hidden | parts of an example, chosen by the task |
| What the model outputs | tokens for each of its tracks | the structure (anchors and latent vectors, decoded to atoms and sequence); the conditions are inputs only |
| How structure is represented | discrete tokens from a discrete autoencoder, trained fully before ESM3 and frozen during its training | an anchor and 32 continuous numbers per block, from an autoencoder trained first and frozen |
| How it generates | masked positions are filled in over several rounds until none is left | noise is removed in about 60 steps, with repeated passes in each step |
| How coordinates enter | geometric attention in the first block of the transformer | as input features of the single representation (absolute or internal coordinates) |

So the core of the picture holds: parts are given or hidden, the hidden parts are recovered, a separate autoencoder is trained first, and everything is processed in one internal representation. The differences are in the details of the table. The ESM3 column is taken from the ESM3 paper and its supplement; we have not tried that model.

> **For your target.** When you press Generate, nothing in the model looks up a known binder. The input is your problem sheet: the target, the hotspots and the length. The output is a new structure and sequence that the model produced from what it learned. This is also why the design has to be checked afterwards by something else: a model that generates a structure has no independent way of saying that it is right. [[learn:second-model]] explains that check.

The Tutorial pauses at this point as the step [[tutorial:before-generate]]. The short answers are in [[how-it-works]] and [[needs-proteinmpnn]].
