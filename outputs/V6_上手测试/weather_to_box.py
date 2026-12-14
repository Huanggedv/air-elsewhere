"""Send Open-Meteo cloud cover to the Feather over its USB serial port."""

import argparse
import json
import math
import time
from urllib.parse import urlencode
from urllib.request import urlopen

API = "https://api.open-meteo.com/v1/forecast"


def read_cloud_cover(latitude, longitude):
    query = urlencode({
        "latitude": latitude,
        "longitude": longitude,
        "current": "cloud_cover",
    })
    with urlopen(f"{API}?{query}", timeout=12) as response:
        payload = json.load(response)

    current = payload["current"]
    value = current["cloud_cover"]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("API did not supply a numeric cloud_cover")
    if not math.isfinite(value) or not 0 <= value <= 100:
        raise ValueError("cloud_cover is outside 0–100")
    return round(value), current["time"]


def send_cloud_cover(board, value):
    command = f"cloud {value}"
    board.reset_input_buffer()
    board.write(f"{command}\n".encode("ascii"))
    board.flush()
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        line = board.readline().decode("ascii", errors="replace").strip()
        if line == f"OK {command}":
            return
        if line.startswith("ERR"):
            raise RuntimeError(line)
    raise RuntimeError("No reply from the Feather. Check the port and uploaded sketch.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="USB serial port, e.g. /dev/cu.usbserial-110")
    parser.add_argument("--lat", type=float, default=37.87)
    parser.add_argument("--lon", type=float, default=-122.27)
    parser.add_argument("--once", action="store_true", help="Fetch and send one live value.")
    args = parser.parse_args()

    try:
        import serial
    except ImportError:
        parser.exit(1, "Install pyserial with: python3 -m pip install pyserial\n")

    try:
        board = serial.Serial(baudrate=115200, timeout=0.25, write_timeout=2)
        board.port = args.port
        board.dtr = False
        board.rts = False
        with board:
            time.sleep(2)
            while True:
                try:
                    value, observed_at = read_cloud_cover(args.lat, args.lon)
                    send_cloud_cover(board, value)
                    print(f"{observed_at} UTC | cloud cover {value}% | Feather acknowledged", flush=True)
                except serial.SerialException:
                    raise
                except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
                    print(f"Update failed: {error}. Keeping the last display state.", flush=True)
                    if args.once:
                        return 1
                if args.once:
                    return 0
                time.sleep(600)
    except KeyboardInterrupt:
        return 0
    except serial.SerialException as error:
        parser.exit(1, f"Serial connection failed: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
