from __future__ import annotations

import pytest

import app.crud as crud


class TestSublatticeRule:
    def test_selection_method_constant(self):
        assert crud.SUBLATTICE_SELECTION_METHOD == "composition_first_element"

    def test_deterministic(self):
        assert _r("MoS2") == _r("MoS2")
        assert _r("FeSe") == _r("FeSe")

    def test_regex_fallback(self):
        # regex fallback is always available (no pymatgen needed)
        assert _r("MoS2") == "Mo"
        assert _r("FeSe") == "Fe"
        assert _r("C") == "C"

    def test_invalid_formula(self):
        assert _r("123") is None
        assert _r("!!!") is None
        assert _r("") is None

    def test_extract_sublattice_info_shape(self):
        info = crud.extract_sublattice_info("MoS2")
        assert set(info) == {"element", "selection_method", "source"}
        assert info["selection_method"] == "composition_first_element"
        assert info["element"] == "Mo"

    def test_extract_sublattice_info_invalid(self):
        info = crud.extract_sublattice_info("123")
        assert info["element"] is None
        assert info["source"] == "none"
        assert info["selection_method"] == "composition_first_element"

    @pytest.mark.skipif(crud._PYMATGEN_AVAILABLE, reason="pymatgen available")
    def test_pymatgen_absent_uses_regex(self):
        assert _r("WS2") == "W"

    def test_docstring_disclaims_physical_sublattice(self):
        doc = crud._extract_sublattice_element.__doc__ or ""
        assert "not a physical sublattice" in doc.lower() or "not a proven" in doc.lower()


def _r(formula: str):
    return crud._extract_sublattice_element(formula)
