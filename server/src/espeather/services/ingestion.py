from __future__ import annotations

import logging
import re
from datetime import UTC, datetime

from espeather.db.models import Reading
from espeather.db.repository import ReadingRepository
from espeather.db.session import Database
from espeather.metrics.prometheus import MetricsRecorder
from espeather.schemas.reading import ReadingPayload

logger = logging.getLogger(__name__)

_SLUG_INVALID_RE = re.compile(r"[^a-z0-9_-]+")
_MULTI_DASH_RE = re.compile(r"-{2,}")


def extract_sensor_name(topic: str, topic_prefix: str = "") -> str:
    cleaned = topic.strip().strip("/")
    prefix = topic_prefix.strip().strip("/")

    if prefix and cleaned.startswith(f"{prefix}/"):
        cleaned = cleaned.removeprefix(f"{prefix}/")

    slug = cleaned.lower().replace("/", "-")
    slug = _SLUG_INVALID_RE.sub("-", slug)
    slug = _MULTI_DASH_RE.sub("-", slug).strip("-_")

    if not slug:
        raise ValueError(f"Cannot derive sensor name from topic {topic!r}")
    return slug[:128]


class IngestionService:
    def __init__(
        self,
        db: Database,
        metrics: MetricsRecorder,
        topic_prefix: str = "",
    ) -> None:
        self._db = db
        self._metrics = metrics
        self._topic_prefix = topic_prefix

    async def ingest_raw(self, topic: str, payload: bytes | str) -> Reading:
        parsed = ReadingPayload.model_validate_json(payload)
        return await self.ingest(topic=topic, payload=parsed)

    async def ingest(self, topic: str, payload: ReadingPayload) -> Reading:
        sensor_name = extract_sensor_name(topic, self._topic_prefix)
        now = datetime.now(UTC)

        async with self._db.session() as session:
            repo = ReadingRepository(session)
            sensor = await repo.get_or_create_sensor(name=sensor_name, topic=topic, seen_at=now)
            reading = await repo.create_reading(
                sensor=sensor,
                temperature=payload.temperature,
                humidity=payload.humidity,
                recorded_at=now,
            )
            await session.commit()

        self._metrics.record(
            sensor_name=sensor.name,
            temperature=reading.temperature,
            humidity=reading.humidity,
        )
        logger.info(
            "Ingested reading sensor=%s temp=%.2f humidity=%.2f",
            sensor.name,
            reading.temperature,
            reading.humidity,
        )
        return reading
