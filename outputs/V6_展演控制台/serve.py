from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import build_opener, ProxyHandler
import argparse
import subprocess

HOST = "127.0.0.1"
PORT = 8769
ROOT = Path(__file__).resolve().parent / "dist"
INSTANCE = b"air-elsewhere-v6"
ASSETS = {"/", "/index.html", "/style.css", "/app.js", "/recording.json"}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(INSTANCE)))
            self.end_headers()
            self.wfile.write(INSTANCE)
        elif self.path in ASSETS:
            super().do_GET()
        else:
            self.send_error(404)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, _format, *_args):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    address = f"http://{HOST}:{args.port}"
    try:
        server = ThreadingHTTPServer((HOST, args.port), Handler)
    except OSError as error:
        try:
            opener = build_opener(ProxyHandler({}))
            with opener.open(f"{address}/health", timeout=2) as response:
                already_running = response.read(100) == INSTANCE
        except OSError:
            already_running = False
        if not already_running:
            raise SystemExit(f"Could not start Exhibit Controls ({error})")
        if not args.no_open:
            subprocess.run(["/usr/bin/open", "-a", "Google Chrome", address], check=True)
        return

    with server:
        if not args.no_open:
            subprocess.run(["/usr/bin/open", "-a", "Google Chrome", address], check=True)
        print(f"Exhibit Controls · {address}\nYou can minimize this window during the exhibit.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
