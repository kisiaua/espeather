import time

import network


def ensure_connected(ssid, password, timeout_s=20):
    ap = network.WLAN(network.AP_IF)
    if ap.active():
        ap.active(False)

    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    if wlan.isconnected():
        return wlan

    print("Connecting to WiFi:", ssid)
    wlan.connect(ssid, password)

    deadline = time.ticks_add(time.ticks_ms(), timeout_s * 1000)
    while not wlan.isconnected():
        if time.ticks_diff(deadline, time.ticks_ms()) <= 0:
            raise OSError("WiFi connection timed out")
        time.sleep_ms(250)

    print("WiFi connected:", wlan.ifconfig()[0])
    return wlan
