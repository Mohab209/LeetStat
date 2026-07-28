# ---- Stage 1: build Python deps (needs gcc/build tools) ----
FROM python:3.12-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# ---- Stage 2: slim runtime image (no build tools) ----
FROM python:3.12-slim

WORKDIR /app

# Prevent OpenBLAS/MKL/OMP from spawning one thread per CPU core, which
# blows past the sandbox's process/thread limits on hosts with many cores
# (e.g. Railway) and crashes with "pthread_create failed ... Resource
# temporarily unavailable" the moment numpy/pandas gets imported.
ENV OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    OMP_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 \
    PATH=/home/appuser/.local/bin:$PATH \
    PYTHONUNBUFFERED=1

# Runtime-only system deps:
# - libpq5: needed by asyncpg/psycopg at runtime (not the -dev headers)
# - libgomp1, libquadmath0: scipy's compiled extensions need these at import
# - curl: used by the healthcheck
# - r-base-core: minimal R runtime for R submissions (no docs/recommended pkgs)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 libgomp1 libquadmath0 curl r-base-core \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 appuser
USER appuser

COPY --from=builder --chown=appuser:appuser /root/.local /home/appuser/.local
COPY --chown=appuser:appuser . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
