# Image: slim Python 3.12 base; uv installs deps, uvicorn serves the FastAPI app on port 8001
FROM python:3.12-slim

# Pull in the Debian security fixes for zlib1g (CVE-2026-76844, CVE-2026-85091) and libzstd1
# (CVE-2026-124851), and for openssl, libssl3t64 and openssl-provider-legacy (CVE-2026-107494,
# CVE-2026-124709; fixed in 3.5.10-1~deb13u1) that the base image does not have yet. Remove this
# layer once the python:3.12-slim tag ships the fixed packages.
RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade zlib1g libzstd1 openssl libssl3t64 openssl-provider-legacy \
    && rm -rf /var/lib/apt/lists/*

# Install uv (fast Python package manager) — see
# https://docs.astral.sh/uv/guides/integration/docker/
COPY --from=ghcr.io/astral-sh/uv:0.12.10 /uv /uvx /bin/

WORKDIR /app

# Install dependencies first (cached layer, unchanged unless deps change)
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project --no-dev

# Then copy the actual app code
COPY app ./app
# Database migrations, run by the `migrate` service in docker-compose.yml
COPY alembic.ini ./
COPY migrations ./migrations
# Free-model catalogue read by app/config.py
COPY models.yaml ./

RUN uv sync --locked --no-dev

# Run as an unprivileged user (Trivy DS-0002); .venv and app code are only read at runtime
RUN useradd --system --no-create-home --uid 10001 appuser
USER appuser

EXPOSE 8001
CMD ["/app/.venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001", "--no-access-log"]
