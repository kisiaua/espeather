from __future__ import annotations

import hashlib
from datetime import datetime

from sqlalchemy import desc, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from espeather.db.models import Reading, Sensor


class ReadingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_or_create_sensor(self, name: str, topic: str, seen_at: datetime) -> Sensor:
        sensor = await self._session.scalar(select(Sensor).where(Sensor.topic == topic))
        if sensor is not None:
            sensor.last_seen_at = seen_at
            return sensor

        try:
            async with self._session.begin_nested():
                sensor = Sensor(
                    name=name,
                    topic=topic,
                    created_at=seen_at,
                    last_seen_at=seen_at,
                )
                self._session.add(sensor)
                await self._session.flush()
            return sensor
        except IntegrityError:
            existing = await self._session.scalar(select(Sensor).where(Sensor.topic == topic))
            if existing is not None:
                existing.last_seen_at = seen_at
                return existing

            suffix = hashlib.sha256(topic.encode("utf-8")).hexdigest()[:6]
            sensor = Sensor(
                name=f"{name[:121]}-{suffix}",
                topic=topic,
                created_at=seen_at,
                last_seen_at=seen_at,
            )
            self._session.add(sensor)
            await self._session.flush()
            return sensor

    async def create_reading(
        self,
        sensor: Sensor,
        temperature: float,
        humidity: float,
        recorded_at: datetime,
    ) -> Reading:
        reading = Reading(
            sensor_id=sensor.id,
            temperature=temperature,
            humidity=humidity,
            recorded_at=recorded_at,
        )
        self._session.add(reading)
        await self._session.flush()
        return reading

    async def list_sensors(self) -> list[Sensor]:
        result = await self._session.scalars(select(Sensor).order_by(Sensor.name))
        return list(result.all())

    async def get_sensor_by_name(self, name: str) -> Sensor | None:
        return await self._session.scalar(select(Sensor).where(Sensor.name == name))

    async def list_readings(self, sensor_id: int, limit: int = 20) -> list[Reading]:
        stmt = (
            select(Reading)
            .where(Reading.sensor_id == sensor_id)
            .order_by(desc(Reading.recorded_at), desc(Reading.id))
            .limit(limit)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def list_latest_readings(self) -> list[tuple[Sensor, Reading]]:
        latest_ids = (
            select(func.max(Reading.id).label("max_id"))
            .group_by(Reading.sensor_id)
            .subquery()
        )
        stmt = (
            select(Sensor, Reading)
            .join(Reading, Reading.sensor_id == Sensor.id)
            .join(latest_ids, Reading.id == latest_ids.c.max_id)
            .order_by(Sensor.name)
        )
        rows = (await self._session.execute(stmt)).all()
        return [(row[0], row[1]) for row in rows]
