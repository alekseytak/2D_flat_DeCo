from __future__ import annotations

import pytest

from app.crud import _PYMATGEN_AVAILABLE, _extract_sublattice_element


class TestExtractSublatticeElement:
    """Tests for _extract_sublattice_element formula parsing."""

    def test_mos2_pymatgen(self):
        """MoS2 should return 'Mo' via pymatgen when available."""
        result = _extract_sublattice_element("MoS2")
        assert result == "Mo", f"Expected 'Mo', got {result!r}"

    def test_ws2_pymatgen(self):
        """WS2 should return 'W' via pymatgen when available."""
        result = _extract_sublattice_element("WS2")
        assert result == "W", f"Expected 'W', got {result!r}"

    def test_fe2o3_pymatgen(self):
        """Fe2O3 should return 'Fe' via pymatgen when available."""
        result = _extract_sublattice_element("Fe2O3")
        assert result == "Fe", f"Expected 'Fe', got {result!r}"

    def test_invalid_formula_fallback(self):
        """Invalid formula that pymatgen can't parse should fall back to regex."""
        # pymatgen fails on 'NotAFormula', regex matches first uppercase block
        result = _extract_sublattice_element("NotAFormula")
        assert result == "No", f"Expected 'No' from regex fallback, got {result!r}"

    def test_simple_element_fallback(self):
        """Single element symbol should work via regex fallback."""
        result = _extract_sublattice_element("Au")
        assert result == "Au", f"Expected 'Au', got {result!r}"

    def test_empty_string(self):
        """Empty string should return None."""
        result = _extract_sublattice_element("")
        assert result is None, f"Expected None, got {result!r}"

    def test_lowercase_no_match(self):
        """Formula starting with lowercase letter returns None (regex can't match)."""
        result = _extract_sublattice_element("notaformula")
        assert result is None, f"Expected None for lowercase-starting string, got {result!r}"

    def test_pymatgen_parses_dummy_species(self):
        """When pymatgen parses a formula with dummy species, return its result."""
        if not _PYMATGEN_AVAILABLE:
            pytest.skip("pymatgen is optional and is not installed in this environment")
        # pymatgen parses 'XyZ123' as Xy0+ and Z0+; first element is 'Xy0+'
        result = _extract_sublattice_element("XyZ123")
        assert result == "Xy0+", f"Expected 'Xy0+' from pymatgen dummy species, got {result!r}"
