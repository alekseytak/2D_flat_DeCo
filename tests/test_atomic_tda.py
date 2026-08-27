from __future__ import annotations

import numpy as np

from unda_kem_materials_lab.structures import (
    atomic_structure_from_record,
    periodic_distance_matrix,
)
from unda_kem_materials_lab.tda.backend import run_atomic_tda_backend


def _record(coords: list[list[float]]) -> dict:
    return {
        "material_id": "graphene-test",
        "formula_pretty": "C",
        "sg_number": 191,
        "structure": {
            "lattice": {
                "matrix": [[2.46, 0.0, 0.0], [-1.23, 2.1304, 0.0], [0.0, 0.0, 20.0]]
            },
            "sites": [
                {"abc": coords[0], "species": [{"element": "C"}]},
                {"abc": coords[1], "species": [{"element": "C"}]},
            ],
        },
    }


def test_periodic_distance_is_invariant_under_integer_translation() -> None:
    first = atomic_structure_from_record(
        _record([[0.0, 0.0, 0.0], [1 / 3, 2 / 3, 0.0]])
    )
    translated = atomic_structure_from_record(
        _record(
            [[1.0, -1.0, 2.0], [1 / 3 - 2.0, 2 / 3 + 1.0, -3.0]]
        )
    )
    np.testing.assert_allclose(
        periodic_distance_matrix(first), periodic_distance_matrix(translated)
    )


def test_atomic_tda_returns_atomic_contract() -> None:
    structure = atomic_structure_from_record(
        _record([[0.0, 0.0, 0.0], [1 / 3, 2 / 3, 0.0]])
    )
    result = run_atomic_tda_backend(structure, max_radius=5.0, max_dimension=2)
    assert result.specVersion == "materials_lab.tda.atomic.v0"
    assert result.backend == "ripser_cpu_atomic"
    assert result.pointsCount == 2
    assert result.betti0 >= 1
    assert result.betti1 >= 0
    assert all(pair["dim"] >= 0 for pair in result.persistencePairs)


def test_atomic_structure_rejects_singular_lattice() -> None:
    record = _record([[0.0, 0.0, 0.0], [0.5, 0.5, 0.0]])
    record["structure"]["lattice"]["matrix"] = [[1, 0, 0], [2, 0, 0], [0, 0, 1]]
    try:
        atomic_structure_from_record(record)
    except ValueError as exc:
        assert "singular" in str(exc)
    else:
        raise AssertionError("singular lattice must be rejected")
