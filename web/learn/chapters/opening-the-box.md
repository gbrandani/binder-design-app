---
id: opening-the-box
title: How the design model works
order: 3
summary: The training task, the autoencoder that gives every building block a shared description, and the transformer that generates designs in that description.
status: draft
tutorial: before-generate
---
The design model does not look up known binders and does not apply rules about binders. It generates a structure and a sequence from what it learned during training. This chapter describes the training task and the architecture of the model, at the level needed to see what the inputs of the app do.

## The training task

In training, some parts of an example are revealed to the model and the rest is hidden; the model learns to restore the hidden part. Which parts are revealed defines the task. The supplement of the RFD4-Proteina paper [[ref:corley2026]] states that "training tasks are constructed by selecting which parts of an example to reveal to the model as conditioning and which to ask the network to generate" (section S2.2). Its Table S4 lists, among others, the following tasks.

| Revealed | Hidden: the model must generate |
| --- | --- |
| nothing | a whole new protein (structure and sequence) |
| the sequence | the structure |
| the backbone | the sequence (and the side chains) |
| the atoms of a motif | a protein built around it |
| the target's coordinates and sampled interface hotspots | a binder |

The rows are abridged from the paper's table, which lists more tasks. Further information, such as hotspots, secondary-structure labels or a fold class, can be revealed in addition. Such information enters the network as separate inputs, called conditions in the supplement. A binder design in the app corresponds to the last row.

## Two networks trained one after the other

A model that handles amino acids, nucleotides and sugars needs one description that fits all of them. RFD4-Proteina obtains it with two networks trained in sequence (figure). An **autoencoder** learns to describe every building block in the same compact way. A **design network** then learns to generate such descriptions, step by step, starting from noise. When the design network has finished, the decoder of the autoencoder turns the descriptions back into atoms.

![The two stages: an autoencoder that describes each building block as a point and 32 numbers, and a design network that starts from noise and moves the points step by step. A frozen decoder turns the result into atoms and a sequence.](learn/figures/denoising.svg "The two stages of the model. Stage 1 is trained first and then frozen. In stage 2 the design network works on points and numbers; the decoder of stage 1 turns the result into atoms and a sequence. Schematic of the architecture described in the preprint [[ref:corley2026]]; the positions of the dots and the steps 0, 20, 40 and 60 are illustrative.")

### Stage 1: the autoencoder

An autoencoder is a pair of networks, an encoder and a decoder, trained so that the decoder rebuilds what the encoder compressed. The encoder turns every building block (an amino acid, a nucleotide, a sugar) into two things:

- one **anchor point**, whose position says where the block is (the alpha carbon for an amino acid);
- a list of **32 numbers**, the **latent vector**, which describes the identity of the block and how its atoms are arranged locally.

The decoder takes anchors and latent vectors and returns all atoms and the identity of each residue. Together the anchors and latent vectors form a **latent space**, in which every building block of any kind is one point with 32 numbers attached. The 32 numbers are a description learned by the network; the paper does not assign a meaning to a single number. After its training the autoencoder is kept frozen while the second network is trained.

### Stage 2: the design network

The design network does not generate atoms. It generates anchor points and latent vectors, and the frozen decoder turns them into atoms and a sequence at the end. The part to be designed starts as random points with random 32-number vectors. The network moves the points and changes the numbers, step by step, until they describe a protein, while the target stays fixed ([[learn:generation]]). Structure and sequence come out of the same process because both are carried by the same points and numbers.

The network is a **transformer** [[ref:vaswani2017]], with 14 layers. Its central operation is **attention** (figure): every building block receives a weight for each of the other blocks and updates its own vector with a mix of theirs, weighted accordingly. All blocks do this at the same time, layer after layer. The blocks of the target are among the other blocks, so the binder's blocks can take information from the target.

![Seven building blocks in a row. Block 4 is highlighted; arcs of different widths lead to it from all the others, with weights that add up to 1.](learn/figures/attention.svg "Attention. One building block (4) asks which of the others matter for it. It gets one weight for each block, the weights add up to 1, and it updates what it holds with a weighted mix of what the others hold. Every block does this at the same time. Schematic of the idea; the numbers are illustrative.")

Two sets of numbers are kept inside the network. The **single** representation holds one vector for every building block. The **pair** representation holds one for every pair of blocks, with distances, bonds and chain membership. The pair information steers the attention in each layer, and the pair representation is updated every other layer by triangle multiplicative updates, an operation the supplement takes from AlphaFold 2 [[ref:jumper2021]]. The conditions of a problem (the coordinates that are given, the sequence, the hotspots) enter as inputs to these two representations, and are not part of the latent space. At each step the network outputs how to move the anchors, how to change the latent vectors, a guess of the identity of each residue, and the correspondence of motif residues.
