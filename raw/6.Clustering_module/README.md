# Clustering module

Density based hierarchical algorithm HDBSCAN is used as first layer of unsupervised clustering mechanism.

T-SNE is used to find global neighbourhood relation among HDBSCAN entries in reduced embedded space to further classify the clusters into isostructural groups.

This code does the following tasks:
1. Reads the fingerprints from three CSV files generated at the last step.
2. Removes duplicates present in the fingerprints by introducing miniscule random noise.
3. Uses HDBSCAN to classify the fingerprints.
4. Calculates validation/quality metrics (silhouette, CH, DB, plus placeholders for DBCV/S_Dbw when unavailable).
5. Uses t-SNE for 2D visualization.
6. Creates HDBSCAN condensed tree plot.

## How to run (Module 6)
Run from repo root, with arguments (paths are relative to repo root):

```bash
# activate your venv first
python 6.Clustering_module/clustering.py \
  --fingerprints-dir 5.Sublattice_extraction_and_vectorization \
  --flatness-csv 4.Compound_flatness_calculation/All_mat_new_test_score_with_horz_flat_index.csv \
  --ms 5 --ss 5 --min-p 0.2
```

## Notes
- The script is visualization-heavy (t-SNE + matplotlib plots). For fast smoke-tests you should prefer adding a “no-plots/no-tsne” mode (currently not implemented here).





![HDBSCAN_244_DOS_minsize_7_minsamp_7_cond_tree](https://user-images.githubusercontent.com/106304435/175698919-c512ab7b-032d-43df-a4ab-5fbc1a601215.png)

![HDBSCAN_244_DOS_minsize_7_minsamp_7_tsne](https://user-images.githubusercontent.com/106304435/175698941-1f2863ce-340b-40d7-9489-d5d7299f9b11.png)
