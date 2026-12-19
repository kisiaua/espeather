from __future__ import annotations

import time

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    generate_latest,
)


class MetricsRecorder:
    def __init__(
        self,
        registry: CollectorRegistry | None = None,
        stale_after_seconds: float = 180.0,
    ) -> None:
        self.registry = registry or CollectorRegistry()
        self._stale_after_seconds = stale_after_seconds
        self._last_seen: dict[str, float] = {}

        self.temperature = Gauge(
            "temperature_readings",
            "Current temperature reading in Celsius.",
            labelnames=["sensor"],
            registry=self.registry,
        )
        self.humidity = Gauge(
            "humidity_readings",
            "Current relative humidity reading in percent.",
            labelnames=["sensor"],
            registry=self.registry,
        )
        self.ingested_total = Counter(
            "readings_ingested_total",
            "Total number of sensor readings ingested.",
            labelnames=["sensor"],
            registry=self.registry,
        )

    def record(self, sensor_name: str, temperature: float, humidity: float) -> None:
        self.temperature.labels(sensor=sensor_name).set(temperature)
        self.humidity.labels(sensor=sensor_name).set(humidity)
        self.ingested_total.labels(sensor=sensor_name).inc()
        self._last_seen[sensor_name] = time.monotonic()

    def _expire_stale(self) -> None:
        if self._stale_after_seconds <= 0:
            return
        now = time.monotonic()
        stale = [
            name
            for name, last_seen in self._last_seen.items()
            if (now - last_seen) > self._stale_after_seconds
        ]
        for name in stale:
            self.temperature.remove(name)
            self.humidity.remove(name)
            del self._last_seen[name]

    def render(self) -> tuple[bytes, str]:
        self._expire_stale()
        return generate_latest(self.registry), CONTENT_TYPE_LATEST
