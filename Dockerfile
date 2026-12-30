FROM python:3.15-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 COMMERCEFLOW_DB=/data/commerceflow.db
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY commerceflow ./commerceflow
RUN pip install --no-cache-dir . && adduser --disabled-password --gecos "" --uid 10001 appuser && mkdir -p /data && chown appuser:appuser /data
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health',timeout=3)"]
CMD ["uvicorn", "commerceflow.main:app", "--host", "0.0.0.0", "--port", "8000"]
