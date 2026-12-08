# =============================================================================
# ADK-WEB — Google DeepMind ADK Web Studio Container (google-adk >= 2.16.0)
# =============================================================================

FROM python:3.13-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.7.12 /uv /uvx /usr/local/bin/

RUN groupadd -g 65532 nonroot && useradd -u 65532 -g 65532 -m -s /usr/sbin/nologin nonroot \
    && mkdir -p /app/agents/adk /data \
    && chown -R 65532:65532 /app /data

RUN uv pip install --system --no-cache \
      "google-adk>=2.16.0" \
      "google-genai>=3.0.0" \
      "litellm>=1.70.0" \
      "logfire>=3.0.0" \
      "opentelemetry-exporter-otlp>=1.29.0"

USER 65532:65532
WORKDIR /app
EXPOSE 8020

CMD ["adk", "web", "/app/agents/adk", "--host", "0.0.0.0", "--port", "8020"]
