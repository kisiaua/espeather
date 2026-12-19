import time

_CMD_MEASURE_HIGH = b"\x24\x00"


def _crc8(data):
    crc = 0xFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x80:
                crc = ((crc << 1) ^ 0x31) & 0xFF
            else:
                crc = (crc << 1) & 0xFF
    return crc


class SHT31:
    """Minimal I2C driver for Sensirion SHT31 with CRC-8 verification."""

    def __init__(self, i2c, address=0x44):
        self._i2c = i2c
        self._addr = address

    def read(self):
        self._i2c.writeto(self._addr, _CMD_MEASURE_HIGH)
        time.sleep_ms(20)
        raw = self._i2c.readfrom(self._addr, 6)

        if _crc8(raw[0:2]) != raw[2]:
            raise ValueError("SHT31 temperature CRC mismatch")
        if _crc8(raw[3:5]) != raw[5]:
            raise ValueError("SHT31 humidity CRC mismatch")

        raw_temp = (raw[0] << 8) | raw[1]
        raw_hum = (raw[3] << 8) | raw[4]

        temperature = -45.0 + (175.0 * raw_temp / 65535.0)
        humidity = 100.0 * raw_hum / 65535.0
        return round(temperature, 2), round(humidity, 2)
