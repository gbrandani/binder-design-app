---
id: opening-the-box
title: Opening the box
order: 3
summary: What the model was asked to do while it learned, how an autoencoder gives every building block one shared description, how the design network works in that space, and how all this compares with ESM3.
status: draft
refs: R2; R15
tutorial: before-generate
---
You have chosen a target, hotspots and a length. Before you press Generate, a question: what is the thing that will produce your binder? Not a recipe of rules about binders, and not a search through a library of known proteins. It is a model that learned, from a very large number of examples, to fill in what was left out. This chapter opens the box.

> **Principle.** The model learned through fill-in-the-blank exercises. Training showed it a structure with some parts revealed and some hidden, and asked it to restore the hidden parts. Designing a binder is one such exercise: the target is revealed, the binder is hidden.

## In short

- **The task.** In training, some parts of an example are shown to the model and the rest is hidden. The model learns to restore the hidden part.
- **Two stages.** An autoencoder, trained first and then frozen, turns every building block into a compact description (a point and 32 numbers). A second network, trained on those descriptions, generates new ones, starting from noise.
- **Attention.** Inside the second network, every building block weighs all the others and takes a weighted mix of what they hold.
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

## Two stages: first a shared language, then the design

Two networks are trained one after the other, and the figure shows how they fit together. In the first stage an **autoencoder** learns to describe every building block in the same compact way. In the second stage a **design network** learns to make new descriptions, step by step, starting from noise. When the design network has finished, the first one is used again, in reverse, to turn the descriptions back into atoms.

![The two stages: an autoencoder that describes each building block as a point and 32 numbers, and a design network that starts from noise and moves the points step by step. A frozen decoder turns the result into atoms and a sequence.](learn/figures/denoising.svg "The two stages of the model. Stage 1 is trained first and then frozen. In stage 2 the design network works on points and numbers; the decoder of stage 1 turns the result into atoms and a sequence. Our schematic of what the preprint describes (R2); the positions of the dots and the steps 0, 20, 40 and 60 are illustrative.")

### Stage 1: the autoencoder, trained first, then frozen

Proteins are built from amino acids that differ in size and shape, and the model also handles nucleotides and sugars. A network is easier to build if every building block is described in the same way, whatever it is. We read this as the reason for the autoencoder (the paper's reasons are in the supplement; we have not checked that it states this one).

An **autoencoder** is a pair of networks, an encoder and a decoder, trained so that the decoder can rebuild what the encoder compressed. The encoder turns every building block (an amino acid, a nucleotide, a sugar) into two things:

- one **anchor point**, whose position says where the block is (the alpha carbon for an amino acid);
- a list of **32 numbers**, called the **latent vector**, which describes the identity of the block and how its atoms are arranged locally.

The decoder takes anchors and latent vectors and gives back all the atoms and the identity of each residue. Together, the anchors and latent vectors are a **latent space**: a space of compact descriptions in which every building block, of any kind, is one point with 32 numbers attached.

The autoencoder was trained from scratch, first and alone (about 4,000 graphics-card hours on the type of card the authors used). It was then kept **frozen**: it does not change while the second network is trained. A further training step made the decoder favour physically plausible structures, using an energy term from the Rosetta software; the authors report that this reduced severe bond-angle deviations by 62%, compared with fine-tuning on reconstruction alone.

What do the 32 numbers mean? They are a description the autoencoder learned, not a table of properties. We found no statement in the paper of what any single number stands for. There is evidence that distances in this space follow chemistry: for 44% of modified amino acids the nearest neighbour in the space is the unmodified amino acid they come from, and for 99% of RNA nucleotides it is the DNA nucleotide of the same kind.

### Stage 2: the design network works in that space

The second network does not draw atoms. It generates **anchor points and latent vectors**, and the frozen decoder turns them into atoms and sequence at the end. This is what "the denoising lives in the latent space" means: the part that is designed starts as random points with random 32-number vectors, and the design network moves the points and changes the numbers, step by step, until they describe a protein. The target is given and stays fixed. How the steps add up to a design is in [[learn:generation]]; here it is enough to know that the structure and the sequence are made together, because both are carried by the same points and numbers.

### Inside the design network: attention

The second network is a **transformer**, the type of network behind modern language models (R15). Its central operation is **attention**, shown in the next figure.

![Seven building blocks in a row. Block 4 is highlighted; arcs of different widths lead to it from all the others, with weights that add up to 1.](learn/figures/attention.svg "Attention. One building block (4) asks which of the others matter for it. It gets one weight for each block, the weights add up to 1, and it updates what it holds with a weighted mix of what the others hold. Every block does this at the same time. Our schematic of the idea; the numbers are illustrative.")

Every building block holds a vector of numbers. In one attention operation, every block gets a weight for each of the other blocks, and updates its own vector with a mix of theirs, weighted accordingly. This happens for all blocks at once and is repeated layer after layer: the network has 14 layers. We read this as how information from the target reaches the blocks of the binder and the other way round, since the target's blocks are among the others; the paper does not describe it in these words.

Inside, the network keeps two sets of numbers. A **single** representation holds one vector for every building block. A **pair** representation holds one for every pair of blocks, with distances, bonds and chain membership. The pair information steers the attention in each layer, and the pair track is updated every other layer with triangle multiplicative updates, an operation the supplement takes from AlphaFold 2. The conditions of your problem (the coordinates that are given, the sequence, the hotspots) enter as inputs to these representations.

At each step the network outputs how to move the anchors and change the latent vectors, a guess of the residue identity, and the correspondence of motif residues.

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

The next chapter, [[learn:describing-structures]], starts with what you give the model: the target. The Tutorial pauses at this point as the step [[tutorial:before-generate]]. The short answers are in [[how-it-works]] and [[needs-proteinmpnn]].
