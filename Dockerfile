FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/backend
RUN useradd --create-home --uid 10001 commerceflow && mkdir /app/data && chown 10001:10001 /app/data
COPY backend /app/backend
COPY frontend /app/frontend
USER 10001
EXPOSE 8000
CMD ["python", "-m", "commerceflow.server", "--host", "0.0.0.0", "--port", "8000", "--db", "/app/data/commerceflow.sqlite3"]
