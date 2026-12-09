---
id: design-vs-prediction
question: What is the difference between the designed structure and the predicted structure?
topic: Checking designs
also: why are there two binders in the viewer; how are the two structures overlaid; what is compared in placement RMSD; is the predicted complex placed on the designed target
keywords: designed; predicted; superposition; overlay; RMSD; placement; fold
source: this page; Learn page (metrics)
status: draft
see: metric-binder_placement_rmsd, metric-binder_fold_rmsd, metric-target_rmsd, why-second-predictor
---
The designed structure is what RFD4-Proteina produced. The predicted structure is what ESMFold2-Fast produces when it is given only the sequences of the design. The page shows both, and several metrics measure how far apart they are.

- To draw them in one picture the page lays the predicted target over the designed target (superposition on the C-alpha atoms) and shows the predicted binder in that frame.
- Placement RMSD is the binder's C-alpha distance between the two after that superposition: is the binder where it was designed? Fold RMSD compares the binder alone.
- Checked: the page recomputes these distances itself, and they match the stored values to within 0.0005 Å for all 28 designs of the demo.
