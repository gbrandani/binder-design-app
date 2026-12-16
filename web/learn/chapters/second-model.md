---
id: second-model
title: Why a second model checks the design
order: 8
summary: Why a design is checked by a model that did not make it, what ESMFold2-Fast is and what its authors report about it, and why agreement with the design is information and not proof.
status: draft
tutorial: second-opinion
---
A design model has no independent view of the structure it generates, and for a new design no experiment exists. A prediction can nevertheless be judged by something that was not involved in making it. This is the principle of CASP, a community experiment held since 1994 in which groups predict protein structures that are not yet public, so that the predictions can be scored against the answer [[ref:moult1995]]. For a new design there is no solved structure to hold back, and the closest available substitute is a different model.

## The check

The second predictor receives only the **sequences** of the target and of the binder, with nothing from the design, and predicts the complex. If the prediction resembles the design, the design is consistent with what the second model knows. This procedure is called **refolding** or self-consistency. Agreement is information about consistency and is not evidence that the binder binds. A predictor can be wrong in both directions: it can miss a real complex, and it can accept a design that would not bind.

## ESMFold2-Fast

The predictor of the app is ESMFold2-Fast of Biohub [[ref:candido2026]].

- It builds on a protein language model, ESMC. The representations of all layers of that language model, kept frozen, are gathered into a pair representation. This is refined by 24 folding layers (48 in the full ESMFold2) and handed to a diffusion network that produces the atomic coordinates.
- The Fast model is trained to fold from a single sequence, without an alignment of related sequences. The app gives it the sequences only: no alignment, no template and no starting pose.
- For the benchmarks of the paper, the model was trained on PDB structures released before 2021-09-30, and the validation sets contain entries released between 2021-09-30 and 2023-01-13.

The service returns a structure and the predictor's own estimates of its confidence. The app compares the predicted structure with the design ([[learn:metrics]]). The data sent to the service are the sequences of the target and of the binder, the model name and the settings; nothing else is sent.

### Reported performance

- On a benchmark of known complexes, ESMFold2-Fast reached a DockQ score [[ref:basu2016]] of at least 0.23, the usual limit for an acceptable prediction of a complex, for 50% of antibody–antigen complexes and 68% of protein–protein complexes. It therefore missed the correct complex in a third to a half of the cases.
- For pairs of natural proteins, its ipTM score, a confidence measure for the interface, separated pairs known to interact from random pairs with an AUROC of 0.828, where 0.5 corresponds to chance and 1 to perfect separation. These were natural proteins and not designed binders.
- In the design experiments of the paper, about 15,000 and 67,000 minibinder candidates per target (for two levels of computation) were scored by ESMFold2 replicas and ranked by their average ipTM. Eighty-four designs per target were tested in the laboratory, with hit rates of 36% to 88% for minibinders at the higher level. These are the authors' results, reported in a preprint that has not been peer reviewed, with an ensemble of up to 19 models used for the ranking. The app makes a single call per design and ranks nothing, so these hit rates do not describe designs made with the app.

## The backup check: AlphaFold 2 with the target as a template

The app keeps a second check as a backup. It is AlphaFold 2 [[ref:jumper2021]] run as in the published method of the Baker laboratory [[ref:bennett2023]]: the target is given as a template and the design as a starting pose. The two checks therefore receive different information and are not directly comparable. On 24 pilot designs, ESMFold2-Fast and AlphaFold 2 agreed only partly; the rank correlation between them was 0.60 for the interface error, 0.55 for ipTM and 0.32 for the binder confidence.

## Output

Every design is shown with two structures: the one that was designed and the one that the second model predicted from the sequences alone. The numbers compare them. A design that the second model does not recover is not marked as failed, and a design that it recovers is not marked as good.
