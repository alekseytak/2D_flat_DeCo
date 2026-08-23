from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class TdaPipelineRequest(BaseModel):
    material_id: str = Field(..., description="Material identifier")
    geometry_mode: str = Field("montecarlo", description="Geometry generation mode")
    n_points: int = Field(256, description="Number of sample points")
    backend: Literal["ripser_cpu", "ripser_gpu", "placeholder"] = Field(
        "ripser_cpu", description="TDA backend"
    )
    max_radius: float = Field(1.0, description="Maximum radius for persistence diagram")
    max_dimension: int = Field(2, description="Maximum homology dimension")


class TdaFeatureItem(BaseModel):
    """Single TDA feature dict as returned by the pipeline (one per material)."""

    specVersion: str
    backend: str
    max_radius: float
    max_dimension: int
    pointsCount: int
    betti0: int
    betti1: int
    betti2: int
    persistencePairs: list[dict[str, Any]]
    bettiProfile: dict[int, list[int]]
    stableHoleFeatures: dict[str, float]
    material_id: str | None = None  # added by pipeline wrapper


class NemsScoreItem(BaseModel):
    """Single NEMS score entry (matches NEMSScores dataclass)."""

    material_id: str
    source_db: str
    s_flat: float
    s_betti: float
    s_t2: float
    s_kem_decogerenc: float
    nems: float


class FlatnessKpiItem(BaseModel):
    """Single Flatness KPI entry (matches FlatnessKPI dataclass)."""

    structureId: str
    kagomeFlag: bool
    flatnessScoreApprox: float
    specVersion: str
    notes: str


class TdaPipelineResponse(BaseModel):
    specVersion: str = Field(..., description="Schema version")
    material_id: str = Field(..., description="Material identifier")
    geometry_mode: str = Field(..., description="Geometry generation mode used")
    n_points: int = Field(..., description="Number of sample points used")
    backend: str = Field(..., description="TDA backend used")
    # Always a LIST of TdaFeatureItem, even in single-material mode
    tda_features: list[TdaFeatureItem] | None = Field(
        None, description="Topological data analysis features (list of feature dicts)"
    )
    # Always a list of NemsScoreItem
    nems: list[NemsScoreItem] | None = Field(
        None, description="NEMS output (list of score dicts)"
    )
    # Always a list of FlatnessKpiItem
    flatness_kpi: list[FlatnessKpiItem] | None = Field(
        None, description="Flatness KPI metrics (list of KPI dicts)"
    )
    quantum_bundle: dict[str, Any] | None = Field(
        None, description="Quantum bundle data"
    )
    # Error shape (from pipeline.py failure path): {"message": str, "traceback": str}.
    # None on success.
    errors: dict[str, Any] | None = Field(None, description="Error details if any")


class TdaSearchRequest(BaseModel):
    material_id: str | None = Field(
        None, description="Material identifier to search for"
    )
    features: dict[str, float] | None = Field(
        None, description="Feature vector for similarity search"
    )
    k: int = Field(5, description="Number of nearest neighbors to return")

    @model_validator(mode="after")
    def require_query(self) -> "TdaSearchRequest":
        if self.material_id is None and self.features is None:
            raise ValueError("provide material_id or features")
        return self


class TdaSearchResponse(BaseModel):
    material_id: str | None = Field(None, description="Material identifier")
    binary_flat_prob: float | None = Field(
        None, description="Probability of being binary flat"
    )
    flatness_estimate: float | None = Field(
        None, description="Estimated flatness score"
    )
    space_group: str | None = Field(None, description="Space group identifier")
    sublattice: str | None = Field(None, description="Sublattice element")
    hidden_sc_candidate: int | None = Field(
        None, description="Hidden superconductor candidate flag"
    )
    hidden_sc_note: str | None = Field(
        None, description="Note about hidden superconductor candidate"
    )
    closest_materials: list[Any] | None = Field(
        None, description="Closest matching materials"
    )
    model_version: str | None = Field(
        None, description="Model version used for prediction"
    )


class MaterialMetaResponse(BaseModel):
    material_id: str = Field(..., description="Material identifier")
    space_group: str | None = Field(None, description="Space group identifier")
    sublattice_element: str | None = Field(None, description="Sublattice element")
    flatness_score: float | None = Field(None, description="Flatness score")
    binary_flat: bool | None = Field(
        None, description="Whether the material is binary flat"
    )
    hidden_sc_candidate: int | None = Field(
        None, description="Hidden superconductor candidate flag"
    )
    hidden_sc_note: str | None = Field(
        None, description="Note about hidden superconductor candidate"
    )


class HealthResponse(BaseModel):
    status: str = Field(..., description="Service health status")
    app_name: str = Field(..., description="Application name")
    app_version: str = Field(..., description="Application version")
    tda_pipeline: bool = Field(..., description="Whether the TDA pipeline is available")
    litert_lm: bool | None = Field(
        None, description="Whether LiteRT-LM runtime is available"
    )
    gguf: bool | None = Field(
        None, description="Whether a local GGUF (llama.cpp) model is available"
    )
