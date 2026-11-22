from __future__ import annotations

import asyncio
import contextlib
import logging

import aiomqtt
from pydantic import ValidationError

from espeather.config import Settings
from espeather.services.ingestion import IngestionService

logger = logging.getLogger(__name__)


class MqttConsumer:
    def __init__(self, settings: Settings, ingestion: IngestionService) -> None:
        self._settings = settings
        self._ingestion = ingestion
        self._task: asyncio.Task[None] | None = None
        self.is_connected: bool = False

    def start(self) -> None:
        if not self._settings.mqtt_enabled:
            logger.info("MQTT consumer disabled by configuration")
            return
        if self._task is not None and not self._task.done():
            return
        self._task = asyncio.create_task(self._run_loop(), name="mqtt-consumer")

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task
        self._task = None
        self.is_connected = False

    async def _run_loop(self) -> None:
        backoff = self._settings.mqtt_reconnect_base_seconds

        while True:
            try:
                async with aiomqtt.Client(
                    hostname=self._settings.mqtt_host,
                    port=self._settings.mqtt_port,
                    username=self._settings.mqtt_username,
                    password=self._settings.mqtt_password,
                    identifier=self._settings.mqtt_client_id,
                ) as client:
                    self.is_connected = True
                    backoff = self._settings.mqtt_reconnect_base_seconds

                    for topic in self._settings.mqtt_topics:
                        await client.subscribe(topic)
                        logger.info("Subscribed to MQTT topic: %s", topic)

                    async for message in client.messages:
                        await self._handle_message(str(message.topic), message.payload)
            except asyncio.CancelledError:
                self.is_connected = False
                raise
            except aiomqtt.MqttError as exc:
                self.is_connected = False
                logger.warning(
                    "MQTT connection error (%s). Reconnecting in %.1fs...",
                    exc,
                    backoff,
                )
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, self._settings.mqtt_reconnect_max_seconds)
            except Exception:
                self.is_connected = False
                logger.exception(
                    "Unexpected MQTT consumer error. Reconnecting in %.1fs...",
                    backoff,
                )
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, self._settings.mqtt_reconnect_max_seconds)

    async def _handle_message(self, topic: str, payload: object) -> None:
        if not isinstance(payload, (bytes, bytearray, str)):
            logger.warning("Ignoring non-text MQTT payload on topic=%s", topic)
            return

        raw = bytes(payload) if isinstance(payload, bytearray) else payload
        try:
            await self._ingestion.ingest_raw(topic=topic, payload=raw)
        except (ValidationError, ValueError) as exc:
            logger.warning("Invalid payload on topic=%s: %s", topic, exc)
        except Exception:
            logger.exception("Failed to persist reading from topic=%s", topic)
