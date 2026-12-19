#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ESP_DIR="$ROOT_DIR/esp"

if [ ! -f "$ESP_DIR/config.py" ]; then
  echo "Missing esp/config.py. Copy esp/config.example.py to esp/config.py and fill in credentials."
  exit 1
fi

if [ "$1" = "--wifi" ]; then
  if [ -z "$2" ]; then
    echo "Usage: $0 --wifi <ESP_IP>"
    exit 1
  fi
  uv run --with websockets python3 "$ROOT_DIR/scripts/esp-ota.py" "$2"
  exit 0
fi

PORT="${1:-auto}"

uvx mpremote connect "$PORT" fs mkdir :sensors 2>/dev/null || true

uvx mpremote connect "$PORT" \
  fs cp "$ESP_DIR/config.py" :config.py + \
  fs cp "$ESP_DIR/wifi.py" :wifi.py + \
  fs cp "$ESP_DIR/mqtt_client.py" :mqtt_client.py + \
  fs cp "$ESP_DIR/main.py" :main.py + \
  fs cp "$ESP_DIR/sensors/__init__.py" :sensors/__init__.py + \
  fs cp "$ESP_DIR/sensors/sht31.py" :sensors/sht31.py + \
  reset

echo "Deployed to ESP via USB. Run 'uvx mpremote connect $PORT repl' to view logs."
