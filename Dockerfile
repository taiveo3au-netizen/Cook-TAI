# ===== Bep Nha - Cloud Dockerfile =====
# Dung cho Railway / Render / Fly.io. Local mode KHONG can Docker.
FROM python:3.12-slim

WORKDIR /app

# psycopg2-binary co wheel san, khong can libpq-dev. Chi can openssl runtime.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Cai deps cho cloud (= local + psycopg2)
COPY requirements.txt requirements-cloud.txt ./
RUN python -m pip install --upgrade pip \
    && python -m pip install --no-cache-dir -r requirements-cloud.txt

# Copy source
COPY backend ./backend
COPY frontend ./frontend

ENV PORT=8000
ENV HOST=0.0.0.0
EXPOSE 8000

CMD ["sh", "-c", "uvicorn backend.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
