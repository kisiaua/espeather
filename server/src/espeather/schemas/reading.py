from __future__ import annotations

import math
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ReadingPayload(BaseModel):
    temperature: float = Field(ge=-100.0, le=100.0)
    humidity: float = Field(ge=0.0, le=100.0)

    @field_validator("temperature", "humidity")
    @classmethod
    def must_be_finite(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("Value must be finite")
        return round(value, 2)


class SensorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    topic: str
    created_at: datetime
    last_seen_at: datetime


class ReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    temperature: float
    humidity: float
    recorded_at: datetime


class LatestReadingOut(BaseModel):
    sensor: str
    topic: str
    temperature: float
    humidity: float
    recorded_at: datetime


class HealthOut(BaseModel):
    status: str
    database: str
    mqtt: str
