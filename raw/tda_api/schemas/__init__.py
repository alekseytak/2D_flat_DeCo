"""
TDA 2D Material Search API - Schemas
"""
from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum


class TaskType(str, Enum):
    FLAT = "flat"
    SPACE_GROUP = "space_group"
    SUBLATTICE = "sublattice"
    ALL = "all"


class FeatureSpace(str, Enum):
    GLOBAL = "global"
    LOCAL_TSNE = "local_tsne"
    COMBINED = "combined"


class DistanceMetric(str, Enum):
    EUCLIDEAN = "euclidean"
    COSINE = "cosine"
    MAHALANOBIS = "mahalanobis"


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class LocalTDAFeatures(BaseModel):
    """Local TDA features from t-SNE 30-NN neighborhoods"""
    H0_num: float = Field(..., description="Number of connected components (H₀)")
    H0_max_pers: float = Field(..., description="Max persistence H₀")
    H0_mean_pers: float = Field(..., description="Mean persistence H₀")
    H1_num: float = Field(..., description="Number of loops (H₁)")
    H1_max_pers: float = Field(..., description="Max persistence H₁")
    H1_mean_pers: float = Field(..., description="Mean persistence H₁")
    H2_num: float = Field(..., description="Number of voids (H₂)")
    H2_max_pers: float = Field(..., description="Max persistence H₂")
    H2_mean_pers: float = Field(..., description="Mean persistence H₂")

    model_config = ConfigDict(populate_by_name=True)


class GlobalTDAFeatures(BaseModel):
    """Global TDA features from synthetic geometries (H₁ only)"""
    montecarlo_H1_max_persistence: float = 0.0
    montecarlo_H1_num_intervals: float = 0.0
    montecarlo_H1_sum_persistence: float = 0.0
    ulam_H1_max_persistence: float = 0.0
    ulam_H1_num_intervals: float = 0.0
    ulam_H1_sum_persistence: float = 0.0
    simple_H1_max_persistence: float = 0.0
    simple_H1_num_intervals: float = 0.0
    simple_H1_sum_persistence: float = 0.0

    model_config = ConfigDict(populate_by_name=True)


class H2ComplexityKPI(BaseModel):
    """H₂ Complexity Index for a geometry"""
    sum_pers: float
    num_intervals: int
    H2CI: float


class H2ComplexityResponse(BaseModel):
    """H₂ Complexity KPI response"""
    montecarlo: H2ComplexityKPI
    ulam: H2ComplexityKPI
    simple: H2ComplexityKPI
    composite: float
    category: Literal["Very Low", "Low", "Moderate", "High", "Very High"]


class FlatPrediction(BaseModel):
    probability: float = Field(..., ge=0.0, le=1.0)
    label: Literal["flat", "non-flat"]
    flatness_estimate: float = Field(..., ge=0.0, le=1.0)
    confidence: ConfidenceLevel


class TopKPrediction(BaseModel):
    label: str
    probability: float = Field(..., ge=0.0, le=1.0)


class SpaceGroupPrediction(BaseModel):
    predicted: str
    top_k: List[TopKPrediction]
    confidence: ConfidenceLevel


class SublatticePrediction(BaseModel):
    predicted: str
    top_k: List[TopKPrediction]
    confidence: ConfidenceLevel


class MaterialClassification(BaseModel):
    material_id: str
    flat: Optional[FlatPrediction] = None
    space_group: Optional[SpaceGroupPrediction] = None
    sublattice: Optional[SublatticePrediction] = None
    h2_complexity: Optional[H2ComplexityResponse] = None
    features: Optional[Dict[str, float]] = None


class ClassifyRequest(BaseModel):
    material_ids: List[str] = Field(..., min_length=1, max_length=100)
    tasks: List[TaskType] = Field(default=[TaskType.ALL])
    include_features: bool = False
    include_h2_kpi: bool = True
    include_shap: bool = False


class ClassifyBatchRequest(BaseModel):
    material_ids: List[str] = Field(..., min_length=1, max_length=500)
    tasks: List[TaskType] = Field(default=[TaskType.FLAT])
    callback_url: Optional[str] = None


class ClassifyBatchResponse(BaseModel):
    batch_id: str
    status: Literal["accepted", "processing", "completed", "failed"]
    estimated_completion_seconds: int
    results_url: Optional[str] = None


class SimilarityQuery(BaseModel):
    type: Literal["material_id", "feature_vector"]
    value: str | Dict[str, float]


class SimilarityRequest(BaseModel):
    query: SimilarityQuery
    k: int = Field(default=10, ge=1, le=100)
    feature_space: FeatureSpace = FeatureSpace.COMBINED
    distance_metric: DistanceMetric = DistanceMetric.EUCLIDEAN
    filters: Optional[Dict[str, Any]] = None


class SimilarMaterial(BaseModel):
    material_id: str
    similarity: float = Field(..., ge=0.0, le=1.0)
    distance: float = Field(..., ge=0.0)
    formula: str
    space_group: int
    flatness_score: float
    shared_features: List[str] = []


class SimilarityResponse(BaseModel):
    query_id: str
    results: List[SimilarMaterial]
    feature_space: FeatureSpace
    k: int


class FlatCandidateFilter(BaseModel):
    flat_probability_min: float = Field(default=0.7, ge=0.0, le=1.0)
    flatness_estimate_min: float = Field(default=0.8, ge=0.0, le=1.0)
    exclude_known: bool = True
    elements: Optional[List[str]] = None
    space_groups: Optional[List[int]] = None


class FlatCandidateSearchRequest(BaseModel):
    filters: FlatCandidateFilter = Field(default_factory=FlatCandidateFilter)
    limit: int = Field(default=50, ge=1, le=200)
    sort_by: Literal["flat_probability", "flatness_estimate", "h2_complexity"] = "flat_probability"


class FlatCandidate(BaseModel):
    material_id: str
    formula: str
    flat_probability: float
    flatness_estimate: float
    space_group: int
    sublattice_element: str
    h2_complexity: float
    tsne_coords: Dict[str, float]


class FlatCandidateSearchResponse(BaseModel):
    candidates: List[FlatCandidate]
    total_matching: int
    returned: int


class ModelInfo(BaseModel):
    model_version: str
    training_date: str
    n_training_samples: int
    feature_sets: Dict[str, List[str]]
    performance: Dict[str, Dict[str, float]]
    top_features: Dict[str, List[str]]
    h2_complexity_kpi: Dict[str, Any]


class HealthResponse(BaseModel):
    status: Literal["healthy", "degraded", "unhealthy"]
    version: str
    model_version: str
    model_loaded: bool
    index_ready: bool
    uptime_seconds: float


class ErrorDetail(BaseModel):
    field: Optional[str] = None
    message: str
    code: str


class ErrorResponse(BaseModel):
    error: ErrorDetail
    request_id: str