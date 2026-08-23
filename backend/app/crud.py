from __future__ import annotations

import logging
import re
from pathlib import Path

import pandas as pd

try:
    from pymatgen.core import Composition

    _PYMATGEN_AVAILABLE = True
except ImportError:
    _PYMATGEN_AVAILABLE = False

logger = logging.getLogger(__name__)

_DATA_PATH = (
    Path(__file__).resolve().parent.parent.parent
    / "data"
    / "stable"
    / "tda_6500_materials_with_hidden_sc.csv"
)

_DF_CACHE: pd.DataFrame | None = None


def _load_dataframe() -> pd.DataFrame | None:
    global _DF_CACHE
    if _DF_CACHE is not None:
        return _DF_CACHE
    if not _DATA_PATH.exists():
        logger.warning("TDA materials CSV not found at %s", _DATA_PATH)
        return None
    try:
        _DF_CACHE = pd.read_csv(_DATA_PATH)
        logger.info("Loaded %d rows from %s", len(_DF_CACHE), _DATA_PATH)
        return _DF_CACHE
    except Exception as exc:
        logger.error("Failed to load TDA materials CSV: %s", exc)
        return None


# Selection rule for the "sublattice" label exposed by the API.
# This is a DETERMINISTIC COMPOSITION LABEL (the first element in pymatgen's
# canonical ordering), NOT a proven physical sublattice assignment. A real
# crystallographic sublattice requires the structure, not just the formula.
SUBLATTICE_SELECTION_METHOD = "composition_first_element"


def _extract_sublattice_element(formula: str) -> str | None:
    """Return a deterministic composition label for the given formula.

    IMPORTANT: this is NOT a physical sublattice assignment. It returns the
    first element in pymatgen's canonical composition ordering (when pymatgen
    is available) or the first element symbol via a regex fallback. A genuine
    sublattice requires structural data, which a chemical formula alone cannot
    provide.

    See `SUBLATTICE_SELECTION_METHOD` and `extract_sublattice_info`.
    """
    if _PYMATGEN_AVAILABLE:
        try:
            comp = Composition(formula)
            return str(comp.elements[0])
        except Exception:
            logger.debug("pymatgen failed for %r; using regex fallback", formula)
    match = re.match(r"([A-Z][a-z]?)", formula)
    if match:
        if not _PYMATGEN_AVAILABLE:
            logger.warning(
                "sublattice for %r resolved via regex fallback (pymatgen absent); "
                "this is a composition label, not a physical sublattice",
                formula,
            )
        return match.group(1)
    return None


def extract_sublattice_info(formula: str) -> dict:
    """Return sublattice label plus the method used to derive it.

    Backward-compatible with `_extract_sublattice_element`; adds metadata
    (selection_method / source) without changing the public JSON field shape.
    """
    if _PYMATGEN_AVAILABLE:
        try:
            comp = Composition(formula)
            return {
                "element": str(comp.elements[0]),
                "selection_method": SUBLATTICE_SELECTION_METHOD,
                "source": "pymatgen",
            }
        except Exception:
            pass
    match = re.match(r"([A-Z][a-z]?)", formula)
    if match:
        return {
            "element": match.group(1),
            "selection_method": SUBLATTICE_SELECTION_METHOD,
            "source": "regex",
        }
    return {
        "element": None,
        "selection_method": SUBLATTICE_SELECTION_METHOD,
        "source": "none",
    }


def get_material_meta(material_id: str) -> dict | None:
    """Return metadata for a material by its ID, or None if not found.

    Reads from the TDA materials CSV and returns a dict with the
    material_id, space_group, sublattice_element, flatness_score,
    binary_flat, hidden_sc_candidate, and hidden_sc_note fields.

    Args:
        material_id: The material identifier to look up.

    Returns:
        A dict with the material's metadata, or None if the material
        is not found or the data source is unavailable.
    """
    df = _load_dataframe()
    if df is None:
        return None
    row = df[df["material_id"] == material_id]
    if row.empty:
        return None
    r = row.iloc[0]
    return {
        "material_id": str(r["material_id"]),
        "space_group": str(r["space_group"]),
        "sublattice_element": _extract_sublattice_element(str(r["formula"])),
        "flatness_score": float(r["flatness_score"]),
        "binary_flat": bool(int(r["binary_flat"])),
        "hidden_sc_candidate": int(r["hidden_sc_candidate"]),
        "hidden_sc_note": str(r["hidden_sc_note"])
        if pd.notna(r["hidden_sc_note"]) and str(r["hidden_sc_note"]).strip()
        else None,
    }


def get_all_material_ids() -> list[str]:
    """Return all material_ids from the TDA materials CSV.

    Returns:
        A list of material_id strings, or an empty list if the data
        source is unavailable.
    """
    df = _load_dataframe()
    if df is None:
        return []
    return df["material_id"].tolist()
