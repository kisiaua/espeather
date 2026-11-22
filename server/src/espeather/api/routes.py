from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request, Response, status

from espeather.config import Settings
from espeather.db.repository import ReadingRepository
from espeather.db.session import Database
from espeather.metrics.prometheus import MetricsRecorder
from espeather.mqtt.consumer import MqttConsumer
from espeather.schemas.reading import HealthOut, LatestReadingOut, ReadingOut, SensorOut

router = APIRouter()


def _get_db(request: Request) -> Database:
    return request.app.state.db


def _get_metrics(request: Request) -> MetricsRecorder:
    return request.app.state.metrics


def _get_mqtt(request: Request) -> MqttConsumer:
    return request.app.state.mqtt


def _get_settings(request: Request) -> Settings:
    return request.app.state.settings


@router.get("/health", response_model=HealthOut)
async def health(request: Request, response: Response) -> HealthOut:
    db_ok = await _get_db(request).check_connection()
    settings = _get_settings(request)
    mqtt = _get_mqtt(request)

    if not settings.mqtt_enabled:
        mqtt_status = "disabled"
    elif mqtt.is_connected:
        mqtt_status = "connected"
    else:
        mqtt_status = "disconnected"

    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        overall = "unhealthy"
    elif mqtt_status == "disconnected":
        overall = "degraded"
    else:
        overall = "ok"

    return HealthOut(
        status=overall,
        database="ok" if db_ok else "error",
        mqtt=mqtt_status,
    )


@router.get("/sensors", response_model=list[SensorOut])
async def list_sensors(request: Request) -> list[SensorOut]:
    async with _get_db(request).session() as session:
        sensors = await ReadingRepository(session).list_sensors()
    return [SensorOut.model_validate(sensor) for sensor in sensors]


@router.get("/sensors/{sensor_name}/readings", response_model=list[ReadingOut])
async def list_sensor_readings(
    sensor_name: str,
    request: Request,
    limit: int = Query(default=20, ge=1, le=1000),
) -> list[ReadingOut]:
    async with _get_db(request).session() as session:
        repo = ReadingRepository(session)
        sensor = await repo.get_sensor_by_name(sensor_name)
        if sensor is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Sensor '{sensor_name}' not found",
            )
        readings = await repo.list_readings(sensor_id=sensor.id, limit=limit)
    return [ReadingOut.model_validate(reading) for reading in readings]


@router.get("/readings/latest", response_model=list[LatestReadingOut])
async def list_latest_readings(request: Request) -> list[LatestReadingOut]:
    async with _get_db(request).session() as session:
        rows = await ReadingRepository(session).list_latest_readings()
    return [
        LatestReadingOut(
            sensor=sensor.name,
            topic=sensor.topic,
            temperature=reading.temperature,
            humidity=reading.humidity,
            recorded_at=reading.recorded_at,
        )
        for sensor, reading in rows
    ]


@router.get("/metrics")
async def metrics(request: Request) -> Response:
    payload, content_type = _get_metrics(request).render()
    return Response(content=payload, media_type=content_type)
