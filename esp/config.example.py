# Copy this file to esp/config.py and fill in your credentials.

WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"
WIFI_TIMEOUT_S = 20

MQTT_HOST = "192.168.0.200"
MQTT_PORT = 1883
MQTT_USER = None
MQTT_PASSWORD = None
MQTT_CLIENT_ID = "espeather-living-room"
MQTT_TOPIC = "espeather/living_room"

# NodeMCU V3 (ESP8266): D1 = GPIO5 (SCL), D2 = GPIO4 (SDA)
I2C_SCL_PIN = 5
I2C_SDA_PIN = 4
SHT31_ADDR = 0x44

PUBLISH_INTERVAL_S = 30
MAX_CONSECUTIVE_ERRORS = 5

# Optional WebREPL for wireless updates over Wi-Fi (4-9 chars, or None to disable)
WEBREPL_PASSWORD = None
