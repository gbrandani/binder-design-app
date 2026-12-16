---
id: design-vs-prediction
question: What is the difference between the designed structure and the predicted structure?
topic: Checking designs
also: why are there two binders in the viewer; why are there two binders in the 3D picture; how are the two structures overlaid; what is compared in placement RMSD; is the predicted complex placed on the designed target
keywords: designed; predicted; superposition; overlay; RMSD; placement; fold
status: draft
see: metric-binder_placement_rmsd, metric-binder_fold_rmsd, metric-target_rmsd, why-second-predictor
---
The designed structure is what RFD4-Proteina produced. The predicted structure is what ESMFold2-Fast produces when it is given only the sequences of the design. The page shows both, and several metrics measure how far apart they are.

- To draw them together, the page lays the predicted target over the designed target (superposition on the C-alpha atoms) and shows the predicted binder in that frame.
- Placement RMSD is the C-alpha distance of the binder between the two after that superposition. Fold RMSD compares the binder alone.
- The page recomputes these distances from the files; they match the stored values to within 0.0005 Å for all 28 designs of the demo.
