# ============================================================
# 2D_flat_DeCo — KEM/TDA Materials Lab Backend
# Multi-stage build: builder -> runtime
# ============================================================

# ---- Builder stage ----
FROM python:3.12-slim AS builder

# Install system deps for building wheels (ripser, pymatgen, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ make cmake \
    libopenblas-dev liblapack-dev \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment for clean installs
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python deps (cached layer)
WORKDIR /build
COPY backend/pyproject.toml backend/README.md* ./
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -e .[dev,runtime]

# ---- Runtime stage ----
FROM python:3.12-slim AS runtime

# Runtime system deps (minimal)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libopenblas0 libgomp1 curl ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash appuser

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Copy application code (not venv, not .git, not models, not large data)
COPY --chown=appuser:appuser backend/app ./app
COPY --chown=appuser:appuser unda_kem_materials_lab ./unda_kem_materials_lab
COPY --chown=appuser:appuser data/stable ./data/stable

# LiteRT-LM model file (optional, large — can be mounted at runtime)
# COPY --chown=appuser:appuser qwen3-0.6b-kem-tda.litertlm ./models/

# GGUF fallback model (optional, large — can be mounted at runtime)
# COPY --chown=appuser:appuser gemma3_tda_model_q4_k_m.gguf ./models/

USER appuser

EXPOSE 8000

# Health check uses the /v1/health endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -fsS http://localhost:8000/v1/health || exit 1

# Default command: run FastAPI with uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
