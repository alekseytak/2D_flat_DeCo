import argparse
import csv
import json
import os
from pathlib import Path

import numpy as np

# Heavy scientific deps are imported lazily inside main() after fast path checks.
# This makes the script fail-fast when input files are missing.



def repo_root() -> Path:
    # this file: <repo>/5.Sublattice_extraction_and_vectorization/get_reduced_fingerprint_from_DOS.py
    return Path(__file__).resolve().parents[1]


def load_flatness_csv(flatness_csv_path: Path) -> np.ndarray:
    inp: list[list[str]] = []
    with flatness_csv_path.open("r", newline="") as file:
        csvreader = csv.reader(file)
        for row in csvreader:
            inp.append(row)
    return np.array(inp)


def main():
    # Fast-fail before importing heavy optional scientific dependencies.
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--flatness-csv",
        type=str,
        required=True,
        help="Path to All_mat_new_test_score_with_horz_flat_index.csv",
    )
    parser.add_argument(
        "--db-json",
        type=str,
        required=True,
        help="Path to db.json (2Dmatpedia downloaded).",
    )
    parser.add_argument(
        "--dos-dir",
        type=str,
        required=True,
        help="Directory containing <material_id>.json DOS files.",
    )
    parser.add_argument(
        "--output-json",
        type=str,
        required=False,
        default="5.Sublattice_extraction_and_vectorization/244_fingerprint_reduced_lattice_DOS_only_flatmaterials.json",
        help="Output JSON with fingerprints.",
    )
    parser.add_argument(
        "--start-id",
        type=int,
        default=0,
        help="Lower bound for 2dm-<id> selection (exclusive).",
    )
    parser.add_argument(
        "--end-id",
        type=int,
        default=6500,
        help="Upper bound for 2dm-<id> selection (exclusive).",
    )
    parser.add_argument(
        "--horz-seg-col-index",
        type=int,
        default=9,
        help="Column index in flatness CSV for horizontal DOS segment selection.",
    )
    args = parser.parse_args()

    # Heavy scientific deps imported only after we validated CLI arguments.
    import chemparse
    from matminer.featurizers.site import CrystalNNFingerprint
    from matminer.featurizers.structure import SiteStatsFingerprint
    from pymatgen.core import Structure

    root = repo_root()


    flatness_csv_path = (root / args.flatness_csv).resolve()
    db_json_path = (root / args.db_json).resolve()
    dos_dir = (root / args.dos_dir).resolve()
    output_json_path = (root / args.output_json).resolve()

    if not flatness_csv_path.exists():
        raise FileNotFoundError(f"--flatness-csv not found: {flatness_csv_path}")
    if not db_json_path.exists():
        raise FileNotFoundError(f"--db-json not found: {db_json_path}")
    if not dos_dir.exists():
        raise FileNotFoundError(f"--dos-dir not found: {dos_dir}")

    Input = load_flatness_csv(flatness_csv_path)

    ssf = SiteStatsFingerprint(
        CrystalNNFingerprint.from_preset(
            "ops", distance_cutoffs=None, x_diff_weight=0
        ),
        stats=("mean", "std_dev", "maximum", "minimum"),
    )

    D: dict[str, dict] = {}

    count = 0
    with db_json_path.open("r", encoding="utf-8") as f:
        for jsonobj in f:
            count += 1
            strDict = json.loads(jsonobj)
            matid = strDict["material_id"]

            # matid exists as a row entry; original code did: np.where(Input==matid)[0][0]
            # Here we search row-wise.
            matches = np.argwhere(Input == matid)
            if matches.size == 0:
                continue
            indexx = matches[0][0]

            mid = matid.split("-")
            mmid = float(mid[1])

            if not (mmid > args.start_id and mmid < args.end_id):
                continue

            try:
                horz_seg = float(Input[indexx, args.horz_seg_col_index])
            except Exception:
                continue

            # condition: predicted flat materials within mmid bound and horizontal seg selector > 0
            if horz_seg <= 0:
                continue

            filename_dos = dos_dir / f"{matid}.json"
            if not filename_dos.is_file():
                print(f"No DOS file: {filename_dos}")
                formulae = strDict["formula_pretty"]
                list_comp = chemparse.parse_formula(formulae)
                bb = min(list_comp, key=list_comp.get)
            else:
                with filename_dos.open("r", encoding="utf-8") as fdos:
                    dos_dict = json.load(fdos)

                if "atom_dos" in dos_dict:
                    elems = strDict["elements"]
                    dos_max: dict[str, float] = {}
                    for elem in elems:
                        ef = dos_dict["atom_dos"][elem]["efermi"]
                        eng = np.array(dos_dict["atom_dos"][elem]["energies"])
                        denst = dos_dict["atom_dos"][elem]["densities"]

                        sum_density = None
                        for j in denst.keys():
                            if j == "1":
                                sum_density = np.array(denst[j])
                            else:
                                if sum_density is None:
                                    sum_density = np.array(denst[j])
                                else:
                                    sum_density = sum_density + np.array(denst[j])

                        dos_full = np.stack((eng - ef, sum_density), axis=1)

                        range_dos = [1.5 - (horz_seg * 0.5), 1 - (horz_seg * 0.5)]
                        b = dos_full[dos_full[:, 0] <= range_dos[0]]
                        b = b[b[:, 0] >= range_dos[1]]
                        dos_max[elem] = float(max(b[:, 1])) if len(b) else float("-inf")

                    bb = max(dos_max, key=dos_max.get)
                else:
                    formulae = strDict["formula_pretty"]
                    list_comp = chemparse.parse_formula(formulae)
                    bb = min(list_comp, key=list_comp.get)

            # Truncate structure to selected sublattice element
            aa = strDict["structure"]
            sites = [n for n in aa["sites"] if n["label"] == bb]
            aa["sites"] = sites

            structure = Structure.from_dict(aa)
            try:
                v = ssf.featurize(structure)
                D[matid] = {
                    "structure_fingerprint": v,
                    "sublattice_element": bb,
                }
            except Exception as e:
                print(f"Error: {matid} ({e})")

    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    with output_json_path.open("w", encoding="utf-8") as f:
        json.dump(D, f, ensure_ascii=False, indent=4)

    print(f"Done. Wrote {len(D)} fingerprints to {output_json_path}")


if __name__ == "__main__":
    main()
