# ESPeather

Backend dla czujników temperatury i wilgotności opartych o ESP32/ESP8266 komunikujących się po MQTT.

## Architektura

- `esp/` — firmware w **MicroPythonie** dla ESP8266 (NodeMCU V3) + SHT31 po I2C (CRC-8, `SoftWatchdog`, aktualizacje po USB i po Wi-Fi przez WebREPL — szczegóły w `esp/README.md`).
- `grafana/` — eksport dashboardu Grafany (`grafana/dashboard.json`).
- `scripts/` — skrypty pomocnicze: `dev-db.sh` (lokalny PostgreSQL), `esp-deploy.sh` / `esp-ota.py` (deploy USB i Wi-Fi OTA).
- `server/` — backend w Pythonie (FastAPI + SQLAlchemy async + Alembic + aiomqtt + Prometheus):
  - `src/espeather/config.py` — konfiguracja przez zmienne środowiskowe / `.env`
  - `src/espeather/db/` — modele ORM (`Sensor`, `Reading`), sesje async, repozytorium
  - `src/espeather/schemas/` — walidacja payloadów MQTT i kontraktów HTTP (Pydantic)
  - `src/espeather/services/ingestion.py` — główny punkt przetwarzania odczytów (walidacja -> DB -> metryki)
  - `src/espeather/mqtt/consumer.py` — nasłuch MQTT z automatycznym reconnectem
  - `src/espeather/metrics/prometheus.py` — eksport metryk Prometheusa per sensor
  - `src/espeather/api/routes.py` — REST API i `/metrics`

Nowe czujniki rejestrują się automatycznie na podstawie topicu MQTT (np. `espeather/salon` -> sensor `salon`).

## Konfiguracja bazy PostgreSQL (homelab)

Backend korzysta ze wspólnej instancji PostgreSQL w sieci `homelab-net`.
W `/home/konrad/homelab/infra/postgres/terraform/terraform.tfvars` dodaj wpis w mapie `databases`:

```hcl
espeather = {
  password = "TWOJE_HASLO"
}
```

Następnie zastosuj konfigurację Terraforma (`terraform apply`), aby utworzyć rolę i bazę `espeather`.

## Uruchomienie lokalne (dev)

```bash
# 1. Lokalny kontener PostgreSQL + migracje (create | recreate | down)
bash scripts/dev-db.sh create

# 2. Konfiguracja i start backendu
cd server
cp .env.example .env
# uzupełnij ustawienia MQTT w server/.env

uv sync
uv run uvicorn espeather.main:app --reload --port 8080
```

## Uruchomienie przez Docker Compose

Upewnij się, że w `server/.env` ustawione są kontenery z sieci `homelab-net` (`postgres` oraz `mosquitto`):

```env
DATABASE_URL=postgresql://espeather:TWOJE_HASLO@postgres:5432/espeather
MQTT_HOST=mosquitto
MQTT_TOPICS=espeather/#
```

Uruchom:

```bash
docker compose up -d --build
```

Migracje Alembic uruchamiają się automatycznie przy starcie kontenera (`docker-entrypoint.sh`).

## Endpointy API

- `GET /health` — stan połączenia z bazą danych i brokerem MQTT
- `GET /sensors` — lista automatycznie wykrytych czujników
- `GET /sensors/{sensor_name}/readings?limit=20` — ostatnie odczyty wybranego czujnika (domyślnie 20, max 1000)
- `GET /readings/latest` — ostatni odczyt każdego czujnika
- `GET /metrics` — metryki Prometheusa (`temperature_readings{sensor="..."}`, `humidity_readings{sensor="..."}`, `readings_ingested_total{sensor="..."}`)
- `GET /docs` — interaktywna dokumentacja OpenAPI (Swagger)

## Linter

```bash
cd server
uv run ruff check .
```
