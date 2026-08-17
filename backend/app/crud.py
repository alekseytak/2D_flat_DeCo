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

_DATA_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "stable" / "tda_6500_materials_with_hidden_sc.csv"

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


def _extract_sublattice_element(formula: str) -> str | None:
    if _PYMATGEN_AVAILABLE:
        try:
            comp = Composition(formula)
            return str(comp.elements[0])
        except Exception:
            pass
    match = re.match(r"([A-Z][a-z]?)", formula)
    return match.group(1) if match else None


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
        "hidden_sc_note": str(r["hidden_sc_note"]) if pd.notna(r["hidden_sc_note"]) and str(r["hidden_sc_note"]).strip() else None,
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