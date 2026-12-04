# ---- Stage 1: build the React + TypeScript dashboard ----------------------
FROM node:26-alpine AS frontend
WORKDIR /app
RUN apk upgrade --no-cache
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: FastAPI serves the API and the compiled dashboard -----------
# Pin the minor version: pydantic-core ships musllinux wheels for 3.13, while a
# floating 3-alpine tag can resolve to a newer Python with no wheel and no linker.
FROM python:3.13-alpine
# The date keys the build cache so this layer installs today's OS fixes; AppJet keeps it current on deploy.
RUN echo "os-refresh 2026-12-04" && apk upgrade --no-cache

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend \
    PORT=8000

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/ ./backend/
# config.py resolves BASE_DIR as parents[2] of backend/app/config.py, so the
# dashboard must live at /app/frontend/dist and the SQLite file at /app/data.
COPY --from=frontend /app/dist ./frontend/dist

RUN addgroup -g 10001 app \
 && adduser -u 10001 -G app -D -h /home/appjet app \
 && mkdir -p /app/data \
 && chown -R 10001:10001 /app /home/appjet

USER 10001:10001
ENV HOME=/home/appjet

EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --app-dir /app/backend --host 0.0.0.0 --port ${PORT:-8000}"]
