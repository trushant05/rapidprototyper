# syntax=docker/dockerfile:1.7
# Multi-target Pixi container for RapidPrototyper (runtime PWA/CLI + Sphinx docs)

FROM ghcr.io/prefix-dev/pixi:latest AS base

LABEL maintainer="Trushant Adeshara"
LABEL org.opencontainers.image.title="RapidPrototyper"
LABEL org.opencontainers.image.description="Air-gapped parametric CAD, DFM auto-repair, mobile 3D PWA studio, and LAN Bambu Lab P2S orchestration."

WORKDIR /app

COPY pixi.toml pyproject.toml README.md VERSION LICENSE ./
COPY src ./src
COPY scripts ./scripts
COPY skills ./skills
COPY tests ./tests
COPY docs ./docs

FROM base AS runtime
RUN pixi install --environment default
RUN mkdir -p /app/outputs
EXPOSE 8080
CMD ["pixi", "run", "serve"]

FROM base AS docs
RUN pixi install --environment docs
EXPOSE 8000
CMD ["pixi", "run", "-e", "docs", "docs-serve"]
