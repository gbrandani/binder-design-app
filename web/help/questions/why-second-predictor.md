---
id: why-second-predictor
question: Why are the designs checked with ESMFold2, and what does it get as input?
topic: Checking designs
also: what is the validator; what is refolding or self-consistency; does the validator see the designed structure; why not trust the design model itself; which program predicts the complex
keywords: ESMFold2; validator; refolding; self-consistency; predictor; AlphaFold2; Biohub; template
refs: R5; R13
status: draft
see: design-vs-prediction, score-is-not-proof
---
ESMFold2-Fast is a structure predictor that is independent of the design model. It receives only the sequences of the target and of the binder, as one complex: no template, no alignment and no designed structure. It predicts the complex and its own error estimates, and the page compares the prediction with the design.

- If the prediction resembles the design, the design is consistent with what a second model knows. This is called refolding, or self-consistency. It is information about consistency and not evidence of binding.
- ESMFold2 runs as a web service of Biohub: when a design is checked, the sequences of the target and of the binder leave the computer that runs the app ([[data-sent]]). The demo jobs were checked earlier, and nothing runs when they are viewed.
- AlphaFold 2, given the target as a template and the design as a starting pose, is kept as a backup check.

See [[learn:second-model]].
