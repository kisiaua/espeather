import gc
import json
import time

import machine
from machine import Pin, SoftI2C, Timer

import config
import wifi
from mqtt_client import MqttPublisher
from sensors.sht31 import SHT31


class SoftWatchdog:
    """Resets the board if the main loop stalls (e.g. hung network socket)."""

    def __init__(self, timeout_ms=120_000):
        self._timeout_ms = timeout_ms
        self._timer = Timer(-1)
        self.feed()

    def _on_timeout(self, _timer):
        print("Watchdog timeout! Resetting board...")
        machine.reset()

    def feed(self):
        self._timer.init(
            period=self._timeout_ms,
            mode=Timer.ONE_SHOT,
            callback=self._on_timeout,
        )

    def deinit(self):
        self._timer.deinit()


def create_sensor():
    i2c = SoftI2C(
        scl=Pin(config.I2C_SCL_PIN),
        sda=Pin(config.I2C_SDA_PIN),
        freq=100_000,
    )
    return SHT31(i2c, address=config.SHT31_ADDR)


def start_webrepl():
    password = getattr(config, "WEBREPL_PASSWORD", None)
    if not password:
        return False
    try:
        import webrepl

        webrepl.start(password=password)
        return True
    except Exception as exc:
        print("WebREPL start failed:", exc)
        return False


def main():
    sensor = create_sensor()
    mqtt = MqttPublisher(
        client_id=config.MQTT_CLIENT_ID,
        host=config.MQTT_HOST,
        port=config.MQTT_PORT,
        user=config.MQTT_USER,
        password=config.MQTT_PASSWORD,
        keepalive=max(60, config.PUBLISH_INTERVAL_S * 2),
    )
    watchdog = SoftWatchdog(timeout_ms=max(120_000, config.PUBLISH_INTERVAL_S * 4 * 1000))
    consecutive_errors = 0
    webrepl_started = False

    try:
        while True:
            watchdog.feed()
            try:
                wifi.ensure_connected(
                    config.WIFI_SSID,
                    config.WIFI_PASSWORD,
                    timeout_s=config.WIFI_TIMEOUT_S,
                )
                if not webrepl_started:
                    webrepl_started = start_webrepl()
                temperature, humidity = sensor.read()
                payload = json.dumps({"temperature": temperature, "humidity": humidity})
                mqtt.publish(config.MQTT_TOPIC, payload)
                print("Published", config.MQTT_TOPIC, payload)
                consecutive_errors = 0
            except Exception as exc:
                consecutive_errors += 1
                print(
                    "Error ({}/{}): {}".format(
                        consecutive_errors,
                        config.MAX_CONSECUTIVE_ERRORS,
                        exc,
                    )
                )
                mqtt.disconnect()
                if consecutive_errors >= config.MAX_CONSECUTIVE_ERRORS:
                    print("Too many consecutive errors, resetting board...")
                    time.sleep(2)
                    machine.reset()

            gc.collect()
            time.sleep(config.PUBLISH_INTERVAL_S)
    finally:
        watchdog.deinit()


main()
