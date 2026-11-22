#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONTAINER="espeather-dev-postgres"
PORT="${POSTGRES_PORT:-5434}"
URL="postgresql://espeather:espeather_dev_password@127.0.0.1:${PORT}/espeather"

up() {
  if ! docker start "$CONTAINER" 2>/dev/null; then
    docker run -d \
      --name "$CONTAINER" \
      -p "127.0.0.1:${PORT}:5432" \
      -e POSTGRES_USER=espeather \
      -e POSTGRES_PASSWORD=espeather_dev_password \
      -e POSTGRES_DB=espeather \
      postgres:18-alpine
  fi

  until docker exec "$CONTAINER" pg_isready -U espeather -d espeather >/dev/null 2>&1; do
    sleep 0.5
  done

  (cd "$ROOT_DIR/server" && DATABASE_URL="$URL" uv run alembic upgrade head)
}

case "$1" in
  create|up|"")
    up
    ;;
  recreate)
    docker rm -f "$CONTAINER" 2>/dev/null || true
    up
    ;;
  down)
    docker rm -f "$CONTAINER"
    ;;
  *)
    echo "Usage: $0 {create|recreate|down}"
    exit 1
    ;;
esac
