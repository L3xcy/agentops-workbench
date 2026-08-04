FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN addgroup --system agentops && adduser --system --ingroup agentops agentops

COPY pyproject.toml README.md LICENSE ./
COPY app ./app
COPY sample-data ./sample-data

RUN python -m pip install --upgrade pip && \
    python -m pip install . && \
    mkdir -p /app/runtime-data && \
    chown -R agentops:agentops /app/runtime-data

USER agentops

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=3)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
