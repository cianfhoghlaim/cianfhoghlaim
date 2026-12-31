# Google ADK 2.16+ Stream-Driven Runtime (`agents/api/adk_runtime`)
FROM python:3.13-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./
COPY packages ./packages
COPY agents ./agents
COPY __init__.py ./

RUN uv sync --frozen --no-dev

EXPOSE 7774
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:7774/health', timeout=3)"

CMD ["uv", "run", "uvicorn", "agents.api.adk_runtime.main:app", "--host", "0.0.0.0", "--port", "7774"]
