# Sublattice extraction and vectorization

Inputs:
1. CSV file `All_mat_new_test.csv`.
2. Density of states data downloaded from 2Dmatpedia.

The code `get_reduced_fingerprint_from_DOS.py` does the following tasks:
1. Identifies energy band-width where a flatband lies.
2. Identifies the element responsible for the flatband from element-projected DOS.
3. Reads structure from `db.json` file from 2Dmatpedia.
4. Strips the lattice into its flatband elemental sublattice.
5. Calculates CrystalNNFingerprint from the `matminer` package to produce 244-dimensional vector fingerprints.
6. Saves fingerprints into `244_fingerprint_reduced_lattice_DOS_only_flatmaterials.json`.

`244_fingerprint_reduced_lattice_DOS_only_flatmaterials.json` must be parsed into 3 CSV files for the subsequent module using `create_input_for_scikit.m`:
- `input_flat_materials_244.csv`
- `input_indices_244.csv`
- `sublattice_element_244.csv`

