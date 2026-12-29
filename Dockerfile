FROM node:24-bookworm-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv/backend
COPY backend/requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY backend/ ./
COPY --from=web /web/dist /srv/public
USER 10001
CMD ["sh","-c","python -m alembic upgrade head && exec python -m uvicorn serve:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
