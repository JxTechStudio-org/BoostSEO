# ---------- Base: runtime dependencies ----------
FROM python:3.11-slim AS base

WORKDIR /app

# Install system deps
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install python deps
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---------- Test stage (CI only: docker build --target test) ----------
FROM base AS test

COPY backend/requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY backend/app ./app
COPY backend/tests ./tests
# test_data_map.py checks the stored columns against the data map (COMPLIANCE: DEV-02)
COPY docs/compliance /docs/compliance

CMD ["python", "-m", "pytest", "-q"]

# ---------- Production stage (default target, no tests or pytest) ----------
FROM base AS production

# Copy backend app
COPY backend/app ./app

# COMPLIANCE: SEC-03 - run as an unprivileged user with a fixed uid, not root.
# /app/data is the comments volume mount point; a new, empty volume takes this
# ownership. An existing volume must be changed once with chown (see
# docs/compliance/security.md).
RUN groupadd --system --gid 10001 boostseo \
    && useradd --system --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin boostseo \
    && mkdir -p /app/data \
    && chown 10001:10001 /app/data
USER 10001:10001

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
