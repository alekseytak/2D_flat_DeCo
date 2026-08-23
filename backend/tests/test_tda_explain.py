from __future__ import annotations

from app.services import tda_explainer


def _fixture_result() -> dict:
    return {
        "specVersion": "materials_lab.tda.v0",
        "material_id": "2dm-3",
        "geometry_mode": "montecarlo",
        "n_points": 256,
        "backend": "ripser_cpu",
        "tda_features": [{"H0_count": 12, "H1_count": 3, "H2_count": 0}],
        "nems": [{
            "material_id": "2dm-3", "source_db": "2dmatpedia",
            "s_flat": 0.84646, "s_betti": 0.5, "s_t2": 0.4,
            "s_kem_decogerenc": 0.3, "nems": 0.62,
        }],
        "flatness_kpi": [{
            "specVersion": "materials_lab.flatness-kpi.v0", "structureId": "2dm-3",
            "kagomeFlag": False, "flatnessScoreApprox": 0.71, "notes": "stub",
        }],
        "quantum_bundle": {"bundleId": "bundle_1_1_1"},
        "errors": None,
    }


class TestFactPacket:
    def test_serializes_to_json(self):
        pkt = tda_explainer.build_fact_packet(_fixture_result())
        d = pkt.model_dump()
        assert d["material_id"] == "2dm-3"
        assert d["s_flat"] == 0.84646
        assert d["betti_summary"]["H1_count"] == 3
        assert "limitations" in d and len(d["limitations"]) > 0

    def test_excludes_raw_model_paths(self):
        # The packet must not carry model paths / raw cache.
        pkt = tda_explainer.build_fact_packet(_fixture_result())
        blob = pkt.model_dump_json()
        assert "litertlm" not in blob.lower()
        assert ".gguf" not in blob.lower()


class TestLlmBoundPrompt:
    def test_llm_receives_only_fact_packet(self):
        captured = {}

        def fake_llm(prompt: str) -> str:
            captured["prompt"] = prompt
            return "interpretation text"

        tda_explainer.explain(
            _fixture_result(), material_id="2dm-3", profile="tda",
            question="Is it flat?", llm_fn=fake_llm,
        )
        p = captured["prompt"]
        assert "2dm-3" in p
        assert "0.84646" in p  # real measured value is present
        assert "HYPOTHESIS" in p  # instruction to mark speculation
        # The LLM must NOT receive model file paths or raw cache dumps.
        assert "litertlm" not in p.lower()
        assert ".gguf" not in p.lower()
        # It may only explain the structured fact packet, not raw persistence data.
        assert "persistence pairs" in p.lower()  # instruction, not leaked data


class TestFallbackExplanation:
    def test_contains_real_numeric_values(self):
        out = tda_explainer.explain(
            _fixture_result(), material_id="2dm-3", profile="tda"
        )
        assert out["source"] == "fact_packet_fallback"
        assert out["measured"]["s_flat"] == 0.84646
        assert "0.84646" in out["interpretation"]

    def test_separates_sections(self):
        out = tda_explainer.explain(
            _fixture_result(), material_id="2dm-3", profile="tda"
        )
        for key in ("measured", "derived", "interpretation", "limitations"):
            assert key in out
        assert out["limitations"]  # non-empty limitations

    def test_model_profile_reflected(self):
        out = tda_explainer.explain(
            _fixture_result(), material_id="2dm-3", profile="chrono"
        )
        assert out["model_profile"] == "chrono"


class TestExplainEndpoint:
    def test_endpoint_returns_structured_explanation(self, client, monkeypatch):
        monkeypatch.setattr(
            "unda_kem_materials_lab.pipeline.run_full_pipeline",
            lambda **kwargs: _fixture_result(),
        )
        resp = client.post(
            "/v1/tda/explain",
            json={"material_id": "2dm-3", "question": "Is it flat?"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["material_id"] == "2dm-3"
        assert data["model_profile"] == "tda"
        for key in ("measured", "derived", "interpretation", "limitations"):
            assert key in data
        assert data["measured"]["s_flat"] == 0.84646

    def test_endpoint_invalid_profile_422(self, client, monkeypatch):
        monkeypatch.setattr(
            "unda_kem_materials_lab.pipeline.run_full_pipeline",
            lambda **kwargs: _fixture_result(),
        )
        resp = client.post(
            "/v1/tda/explain",
            json={"material_id": "2dm-3", "profile": "bogus"},
        )
        assert resp.status_code == 422
        assert resp.json()["detail"]["error"] == "invalid_profile"
