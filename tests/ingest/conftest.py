import copy
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

FIXTURE = Path(__file__).parents[1] / "fixtures" / "ckan_precios_consumidor.json"
CSV_BYTES = b"semana,producto,precio\n2026-01-05,Tomate,1500\n2026-01-12,Tomate,1450\n"


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        state = self.server.state
        if self.path.startswith("/api/3/action/package_show"):
            self._send(200, json.dumps(state["package"]).encode(), "application/json")
        elif self.path == "/resource/ok.csv":
            self._send(200, CSV_BYTES, "text/csv")
        elif self.path == "/resource/broken.csv":
            self._send(500, b"boom", "text/plain")
        elif self.path == "/resource/truncated.csv":
            # Declara 1000 bytes pero corta la conexión a los 10: falla a mitad del stream.
            self.send_response(200)
            self.send_header("Content-Length", "1000")
            self.end_headers()
            self.wfile.write(b"semana,pro")
            self.wfile.flush()
            self.close_connection = True
        else:
            self._send(404, b"not found", "text/plain")

    def _send(self, status: int, body: bytes, content_type: str):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture
def real_package() -> dict:
    return json.loads(FIXTURE.read_text())


@pytest.fixture
def ckan_server(real_package):
    """Servidor HTTP local real: package_show y dos recursos (uno sano y uno que responde 500)."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    base = f"http://127.0.0.1:{server.server_address[1]}"
    package = copy.deepcopy(real_package)
    server.state = {"package": package}
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield base, server.state
    server.shutdown()
    server.server_close()
