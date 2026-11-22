from __future__ import annotations

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    generate_latest,
)


class MetricsRecorder:
    def __init__(self, registry: CollectorRegistry | None = None) -> None:
        self.registry = registry or CollectorRegistry()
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

    def render(self) -> tuple[bytes, str]:
        return generate_latest(self.registry), CONTENT_TYPE_LATEST
