#!/usr/bin/env python3
"""Upload ESPeather MicroPython files over Wi-Fi using MicroPython WebREPL."""

from __future__ import annotations

import ast
import asyncio
import struct
import sys
from pathlib import Path

import websockets

WEBREPL_REQ_FMT = "<2sBBQLH64s"
WEBREPL_PUT_FILE = 1

FILES = [
    ("config.py", "config.py"),
    ("wifi.py", "wifi.py"),
    ("mqtt_client.py", "mqtt_client.py"),
    ("main.py", "main.py"),
    ("sensors/__init__.py", "sensors/__init__.py"),
    ("sensors/sht31.py", "sensors/sht31.py"),
]


def load_webrepl_password(config_path: Path) -> str:
    tree = ast.parse(config_path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "WEBREPL_PASSWORD":
                    value = ast.literal_eval(node.value)
                    if isinstance(value, str) and 4 <= len(value) <= 9:
                        return value
                    raise ValueError("WEBREPL_PASSWORD in esp/config.py must be a 4-9 char string")
    raise ValueError("WEBREPL_PASSWORD not found in esp/config.py")


async def recv_binary(ws: websockets.ClientConnection) -> bytes:
    while True:
        msg = await asyncio.wait_for(ws.recv(), timeout=10)
        if isinstance(msg, bytes):
            return msg


async def put_file(ws: websockets.ClientConnection, local: Path, remote: str) -> None:
    data = local.read_bytes()
    remote_b = remote.encode("utf-8")
    header = struct.pack(WEBREPL_REQ_FMT, b"WA", WEBREPL_PUT_FILE, 0, 0, len(data), len(remote_b), remote_b)
    await ws.send(header)

    sig, code = struct.unpack("<2sH", await recv_binary(ws))
    if sig != b"WB" or code != 0:
        raise RuntimeError(f"WebREPL rejected header for {remote} (sig={sig!r}, code={code})")

    for offset in range(0, len(data), 1024):
        await ws.send(data[offset : offset + 1024])

    sig, code = struct.unpack("<2sH", await recv_binary(ws))
    if sig != b"WB" or code != 0:
        raise RuntimeError(f"WebREPL failed writing {remote} (sig={sig!r}, code={code})")
    print(f"  uploaded {remote} ({len(data)} B)")


async def deploy(host: str, esp_dir: Path, password: str) -> None:
    url = f"ws://{host}:8266/"
    print(f"Connecting to {url}...")
    async with websockets.connect(url, open_timeout=10, close_timeout=1, ping_interval=None) as ws:
        # Authenticate
        buf = ""
        while "Password:" not in buf:
            chunk = await asyncio.wait_for(ws.recv(), timeout=10)
            if isinstance(chunk, str):
                buf += chunk

        await ws.send(f"{password}\r\n")

        auth_buf = ""
        while "WebREPL connected" not in auth_buf:
            chunk = await asyncio.wait_for(ws.recv(), timeout=10)
            if isinstance(chunk, str):
                auth_buf += chunk
                if "Access denied" in auth_buf:
                    raise RuntimeError("WebREPL authentication failed (Access denied)")

        print("Authenticated. Stopping main loop...")
        await ws.send("\x03\r\n")
        await asyncio.sleep(0.4)
        await ws.send("import os; 'sensors' in os.listdir() or os.mkdir('sensors')\r\n")
        await asyncio.sleep(0.3)

        for local_rel, remote_rel in FILES:
            await put_file(ws, esp_dir / local_rel, remote_rel)

        print("Resetting ESP...")
        await ws.send("\x03\r\n")
        await asyncio.sleep(0.2)
        await ws.send("import machine; machine.reset()\r\n")
        await asyncio.sleep(0.5)
    print("OTA deploy complete.")


def main() -> None:
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <ESP_IP>", file=sys.stderr)
        sys.exit(1)

    esp_dir = Path(__file__).resolve().parent.parent / "esp"
    config_path = esp_dir / "config.py"
    if not config_path.exists():
        print("Missing esp/config.py", file=sys.stderr)
        sys.exit(1)

    password = load_webrepl_password(config_path)
    asyncio.run(deploy(sys.argv[1], esp_dir, password))


if __name__ == "__main__":
    main()
