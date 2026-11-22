FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY alembic.ini ./
COPY alembic ./alembic
COPY src ./src
COPY docker-entrypoint.sh ./

RUN uv sync --frozen --no-dev && chmod +x /app/docker-entrypoint.sh

RUN useradd --create-home --shell /bin/sh appuser
USER appuser

EXPOSE 8080

ENTRYPOINT ["./docker-entrypoint.sh"]
