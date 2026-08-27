"""Validated atomic-structure contract for direct periodic TDA inputs."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class AtomicStructure:
    """Minimal validated representation of one periodic crystal structure."""

    material_id: str
    lattice: np.ndarray
    fractional_coords: np.ndarray
    species: tuple[str, ...]
    formula: str | None = None
    space_group: int | None = None

    @property
    def n_sites(self) -> int:
        return int(self.fractional_coords.shape[0])


def _array(value: Any, shape: tuple[int, ...], field: str) -> np.ndarray:
    arr = np.asarray(value, dtype=float)
    if arr.shape != shape:
        raise ValueError(f"{field} must have shape {shape}, got {arr.shape}")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{field} contains NaN or Inf")
    return arr


def _extract_species(site: Mapping[str, Any], index: int) -> str:
    raw = site.get("species")
    if isinstance(raw, Sequence) and not isinstance(raw, (str, bytes)) and raw:
        first = raw[0]
        if isinstance(first, Mapping):
            value = first.get("element") or first.get("label")
            if value:
                return str(value)
    label = site.get("label")
    if label:
        return str(label)
    raise ValueError(f"sites[{index}] is missing species/label")


def atomic_structure_from_record(record: Mapping[str, Any]) -> AtomicStructure:
    """Normalize a 2dmatpedia/pymatgen-style record with strict validation."""

    material_id = str(record.get("material_id", "")).strip()
    if not material_id:
        raise ValueError("material_id is required")
    structure = record.get("structure")
    if not isinstance(structure, Mapping):
        raise ValueError("structure object is required")
    lattice_obj = structure.get("lattice")
    if not isinstance(lattice_obj, Mapping):
        raise ValueError("structure.lattice object is required")
    lattice = _array(lattice_obj.get("matrix"), (3, 3), "structure.lattice.matrix")
    if abs(float(np.linalg.det(lattice))) <= 1e-12:
        raise ValueError("structure.lattice.matrix is singular")
    sites = structure.get("sites")
    if not isinstance(sites, Sequence) or isinstance(sites, (str, bytes)) or not sites:
        raise ValueError("structure.sites must be a non-empty list")
    coords = []
    species = []
    for i, site in enumerate(sites):
        if not isinstance(site, Mapping):
            raise ValueError(f"structure.sites[{i}] must be an object")
        coords.append(_array(site.get("abc"), (3,), f"structure.sites[{i}].abc"))
        species.append(_extract_species(site, i))
    frac = np.vstack(coords)
    sg = record.get("sg_number")
    return AtomicStructure(
        material_id=material_id,
        lattice=lattice,
        fractional_coords=frac,
        species=tuple(species),
        formula=str(record["formula_pretty"]) if record.get("formula_pretty") else None,
        space_group=int(sg) if sg is not None else None,
    )


def load_atomic_structure_jsonl(path: str, material_id: str) -> AtomicStructure:
    """Load one pymatgen-style record from newline-delimited JSON."""
    import json

    with open(path, encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSON at line {line_number}: {exc}") from exc
            if record.get("material_id") == material_id:
                return atomic_structure_from_record(record)
    raise KeyError(f"material_id {material_id!r} not found in atomic JSONL")


def periodic_distance_matrix(structure: AtomicStructure) -> np.ndarray:
    """Return pairwise minimum-image distances for fractional sites.

    The minimum-image convention is exact for orthogonal cells and is a
    deterministic, documented approximation for highly skewed cells. It is
    suitable as the first direct-atomic TDA representation.
    """
    delta = (
        structure.fractional_coords[:, None, :]
        - structure.fractional_coords[None, :, :]
    )
    wrapped = delta - np.rint(delta)
    cartesian = wrapped @ structure.lattice
    distances = np.linalg.norm(cartesian, axis=2)
    np.fill_diagonal(distances, 0.0)
    return distances
