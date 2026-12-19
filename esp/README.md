# ESP8266 (MicroPython)

Firmware dla **NodeMCU V3 (ESP8266, 4 MB flash, CH340G)** + czujnik **SHT31** (I2C: `D1/GPIO5 = SCL`, `D2/GPIO4 = SDA`, adres `0x44`).

## 1. Jednorazowe wgranie MicroPythona na płytkę

Podłącz NodeMCU po USB (na Linuxie pojawi się jako `/dev/ttyUSB0`).
*(Jeśli wyskoczy brak uprawnień do portu: `sudo usermod -aG uucp $USER` na Archu i przelogowanie.)*

Pobierz najnowszy firmware **ESP8266_GENERIC (2MiB+)** z https://micropython.org/download/ESP8266_GENERIC/ i wgraj:

```bash
uvx esptool --port /dev/ttyUSB0 erase-flash
uvx esptool --port /dev/ttyUSB0 --baud 460800 write-flash --flash-size=detect 0 esp/ESP8266_GENERIC-*.bin
```

## 2. Konfiguracja i pierwsze wgranie po USB

```bash
cp esp/config.example.py esp/config.py
# uzupełnij Wi-Fi, MQTT_HOST, MQTT_TOPIC i WEBREPL_PASSWORD (4-9 znaków) w esp/config.py

bash scripts/esp-deploy.sh
```

Podgląd logów na żywo z płytki po USB (wyjście: `Ctrl+]`):

```bash
uvx mpremote repl
```

## 3. Kolejne aktualizacje bezprzewodowo po Wi-Fi (WebREPL)

Jeśli masz ustawione `WEBREPL_PASSWORD` w `esp/config.py`, kolejne zmiany kodu wgrywasz już bez kabla USB:

```bash
bash scripts/esp-deploy.sh --wifi <IP_ESP>
```
