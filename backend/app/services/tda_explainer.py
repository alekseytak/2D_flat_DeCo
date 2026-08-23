from __future__ import annotations

import math
from typing import Any, Callable, Optional

from pydantic import BaseModel, Field

# Standard limitations: this is an engineering/measurement layer, NOT proof
# of any physical theory (no chronons, no consciousness claims, etc.).
_STANDARD_LIMITATIONS = [
    "TDA features are topological summaries (persistence / Betti), not a "
    "physical theory of the material.",
    "The flatness KPI in this build is a deterministic stub, NOT a physically "
    "exact Stotal computation.",
    "NEMS is a placeholder composite score, not a measured material property.",
    "No model (local or remote) invents measurements, materials, persistence "
    "pairs, or predictions beyond the fact packet.",
]


class TdaFactPacket(BaseModel):
    """Validated, measured/derived facts for a single material.

    This is the ONLY data handed to the explanation layer. It deliberately
    excludes raw persistence caches, CSV dumps, and model file paths.
    """

    material_id: str
    source_backend: str
    spec_version: str
    s_flat: float | None = None
    nems: list[dict[str, Any]] = Field(default_factory=list)
    flatness_kpi: list[dict[str, Any]] = Field(default_factory=list)
    betti_summary: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


def _safe(v: Any, default: float | None = None) -> float | None:
    try:
        if v is None:
            return default
        f = float(v)
        return f if math.isfinite(f) else default
    except (TypeError, ValueError):
        return default


def build_fact_packet(result: dict, *, profile: str = "tda") -> TdaFactPacket:
    """Build a fact packet from a ``run_full_pipeline`` result.

    Only structured, measured/derived fields are copied. Raw persistence
    pairs, the full CSV, and model paths are intentionally excluded.
    """
    nems = list(result.get("nems") or [])
    flatness_kpi = list(result.get("flatness_kpi") or [])
    tda_features = result.get("tda_features") or []
    betti: dict[str, Any] = {}
    if tda_features and isinstance(tda_features[0], dict):
        f0 = tda_features[0]
        betti = {
            "H0_count": f0.get("H0_count"),
            "H1_count": f0.get("H1_count"),
            "H2_count": f0.get("H2_count"),
        }
    s_flat = None
    if nems and isinstance(nems[0], dict):
        s_flat = _safe(nems[0].get("s_flat"))

    warnings: list[str] = []
    if result.get("errors"):
        warnings.append("pipeline reported errors; facts may be partial")

    return TdaFactPacket(
        material_id=str(result.get("material_id", "")),
        source_backend=str(result.get("backend", "")),
        spec_version=str(result.get("specVersion", "")),
        s_flat=s_flat,
        nems=nems,
        flatness_kpi=flatness_kpi,
        betti_summary=betti,
        warnings=warnings,
        limitations=list(_STANDARD_LIMITATIONS),
    )


def build_prompt(packet: TdaFactPacket, question: str | None) -> str:
    """Construct a strictly fact-bound prompt for the LLM.

    The LLM may only explain fields present in the packet. It must not
    invent measurements, materials, or predictions, and must mark any
    speculation explicitly as a HYPOTHESIS.
    """
    lines = [
        "You are a scientific explainer for 2D materials TDA results.",
        "Explain ONLY the measured/derived facts below. Do not invent "
        "materials, measurements, persistence pairs, or predictions.",
        "Mark any speculation explicitly as a HYPOTHESIS.",
        "",
        f"Material ID: {packet.material_id}",
        f"TDA backend: {packet.source_backend}",
        f"Spec version: {packet.spec_version}",
    ]
    if packet.s_flat is not None:
        lines.append(f"S_flat (flatness score, measured): {packet.s_flat:.5f}")
    for n in packet.nems:
        lines.append(f"NEMS score: {n.get('nems')}")
    for k in packet.flatness_kpi:
        lines.append(f"Flatness KPI approx: {k.get('flatnessScoreApprox')}")
    b = packet.betti_summary
    if any(b.values()):
        lines.append(
            f"Betti summary: H0={b.get('H0_count')}, "
            f"H1={b.get('H1_count')}, H2={b.get('H2_count')}"
        )
    if packet.warnings:
        lines.append("Warnings: " + "; ".join(packet.warnings))
    lines.append("Limitations: " + " ".join(packet.limitations))
    if question:
        lines.append(f"User question: {question}")
    return "\n".join(lines)


def render_fallback_explanation(
    packet: TdaFactPacket, question: str | None = None, profile: str = "tda"
) -> dict:
    """Deterministic, fact-based explanation used when no LLM is available.

    Separates Measured / Derived / Interpretation / Limitations and always
    includes the real numeric values from the packet.
    """
    measured: dict[str, Any] = {}
    if packet.s_flat is not None:
        measured["s_flat"] = packet.s_flat
    b = packet.betti_summary
    if any(b.values()):
        measured["betti"] = {k: v for k, v in b.items() if v is not None}

    derived: dict[str, Any] = {}
    if packet.nems:
        derived["nems"] = [n.get("nems") for n in packet.nems]
    if packet.flatness_kpi:
        derived["flatness_kpi_approx"] = [
            k.get("flatnessScoreApprox") for k in packet.flatness_kpi
        ]

    interpretation = (
        f"Material {packet.material_id} was analyzed with the "
        f"{packet.source_backend} TDA backend. "
    )
    if packet.s_flat is not None:
        interpretation += (
            f"Its measured S_flat (flatness score) is {packet.s_flat:.5f}. "
        )
    if packet.nems:
        interpretation += f"Computed NEMS score: {packet.nems[0].get('nems')}. "
    if packet.flatness_kpi:
        interpretation += (
            f"Approximate flatness KPI: "
            f"{packet.flatness_kpi[0].get('flatnessScoreApprox')} "
            f"(deterministic stub, not a physical measurement). "
        )
    interpretation += (
        "A local language model is currently unavailable, so this is a "
        "deterministic summary of measured results, not a free-form "
        "interpretation."
    )
    if question:
        interpretation += f" (Question: {question})"

    return {
        "material_id": packet.material_id,
        "model_profile": profile,
        "source": "fact_packet_fallback",
        "measured": measured,
        "derived": derived,
        "interpretation": interpretation,
        "limitations": packet.limitations,
    }


def explain(
    result: dict,
    *,
    material_id: str,
    profile: str = "tda",
    question: str | None = None,
    llm_fn: Optional[Callable[[str], str]] = None,
) -> dict:
    """Two-layer explainability: facts first, LLM second.

    ``llm_fn(prompt) -> str`` is optional. When provided, the LLM receives
    ONLY the fact-bound prompt and its output is returned as
    ``interpretation``. When omitted (or the model is unavailable), a
    deterministic, fact-based explanation is returned instead of an empty
    response.
    """
    packet = build_fact_packet(result, profile=profile)
    if llm_fn is not None:
        prompt = build_prompt(packet, question)
        text = llm_fn(prompt)
        measured: dict[str, Any] = {}
        if packet.s_flat is not None:
            measured["s_flat"] = packet.s_flat
        b = packet.betti_summary
        if any(b.values()):
            measured["betti"] = {k: v for k, v in b.items() if v is not None}
        return {
            "material_id": packet.material_id,
            "model_profile": profile,
            "source": "llm",
            "measured": measured,
            "derived": {
                "nems": [n.get("nems") for n in packet.nems],
                "flatness_kpi_approx": [
                    k.get("flatnessScoreApprox") for k in packet.flatness_kpi
                ],
            },
            "interpretation": text,
            "limitations": packet.limitations,
        }
    return render_fallback_explanation(packet, question, profile=profile)
