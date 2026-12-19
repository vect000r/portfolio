FROM node:24-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /usr/local/bin/uv
RUN useradd --system --uid 10001 --user-group app
ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PORTFOLIO_DATA_DIR=/data PORTFOLIO_WEB_DIST=/app/web/dist
WORKDIR /app/server
COPY server/pyproject.toml server/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY server/alembic.ini ./
COPY server/alembic ./alembic
COPY server/portfolio ./portfolio
RUN uv sync --frozen --no-dev
COPY --from=web /web/dist /app/web/dist
RUN mkdir /data && chown app:app /data
COPY docker/portfolio /usr/local/bin/portfolio
RUN chmod 755 /usr/local/bin/portfolio
ENV PATH=/app/server/.venv/bin:$PATH
EXPOSE 8080
ENTRYPOINT ["/bin/sh", "-c", "chown -R app:app \"$PORTFOLIO_DATA_DIR\" && exec setpriv --reuid=app --regid=app --init-groups \"$@\"", "--"]
CMD ["uvicorn", "portfolio.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers", "--forwarded-allow-ips=*", "--no-access-log"]
