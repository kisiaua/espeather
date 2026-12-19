from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from espeather.api.routes import router
from espeather.config import Settings
from espeather.db.session import Database
from espeather.metrics.prometheus import MetricsRecorder
from espeather.mqtt.consumer import MqttConsumer
from espeather.services.ingestion import IngestionService


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or Settings()
    _configure_logging(cfg.log_level)

    db = Database(cfg.database_url)
    metrics = MetricsRecorder(stale_after_seconds=cfg.metrics_stale_after_seconds)
    ingestion = IngestionService(db=db, metrics=metrics, topic_prefix=cfg.mqtt_topic_prefix)
    mqtt = MqttConsumer(settings=cfg, ingestion=ingestion)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        mqtt.start()
        try:
            yield
        finally:
            await mqtt.stop()
            await db.dispose()

    app = FastAPI(title="ESPeather API", version="0.1.0", lifespan=lifespan)
    app.state.settings = cfg
    app.state.db = db
    app.state.metrics = metrics
    app.state.ingestion = ingestion
    app.state.mqtt = mqtt

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()
