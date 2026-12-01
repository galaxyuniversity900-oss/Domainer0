FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_URL=sqlite:////data/domain_sentinel.db

WORKDIR /app
COPY pyproject.toml ./
COPY app ./app
COPY web ./web
COPY scripts ./scripts

RUN pip install --no-cache-dir . \
    && useradd --system --uid 10001 --create-home sentinel \
    && mkdir -p /data \
    && chown -R sentinel:sentinel /app /data

USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
