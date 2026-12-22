"""Local web server for Lab 06 — FET Bias & Q-Point Analyzer.

Uses only the Python standard library. Run from the repository root:

    python -m src.server --port 8000

Then open http://127.0.0.1:8000 in a browser. The browser UI is in web/ and
all physics is computed server-side in src/fet_solver.py through JSON APIs:

    GET  /api/cases     -> EE01-EE09 metadata + default parameters
    POST /api/analyze   -> solve one case / parameter set
    GET  /api/health    -> {"ok": true}
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .cases import CASE_BY_ID, all_cases_payload, get_case
from .fet_solver import solve_case

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"


def analyze_payload(data: dict) -> dict:
    if not isinstance(data, dict):
        return {
            "status": "INPUT_INVALID",
            "errors": ["Request body must be a JSON object."],
            "message": "Invalid request.",
        }
    params_in = data.get("params") or {}
    if not isinstance(params_in, dict):
        return {
            "status": "INPUT_INVALID",
            "errors": ["'params' must be an object."],
            "message": "Invalid request.",
        }

    case_id = data.get("case_id")
    if case_id:
        case = get_case(case_id)
        if case is None:
            return {
                "status": "INPUT_INVALID",
                "errors": [f"Unknown case '{case_id}'."],
                "message": "Invalid request.",
            }
        device = case["device"]
        bias = case["bias"]
        params = dict(case["defaults"])
        for key, value in params_in.items():
            if key in params:
                params[key] = value
        result = solve_case(device, bias, params, case_id=case_id)
        result["device_label"] = case["device_label"]
        result["bias_label"] = case["bias_label"]
        result["case_note"] = case.get("note", "")
        return result

    device = data.get("device")
    bias = data.get("bias")
    result = solve_case(device, bias, params_in, case_id=None)
    for case in CASE_BY_ID.values():
        if case["device"] == device and case["bias"] == bias:
            result["device_label"] = case["device_label"]
            result["bias_label"] = case["bias_label"]
            break
    return result


class Lab06Handler(BaseHTTPRequestHandler):
    server_version = "JFETLab06/1.0"

    def log_message(self, fmt: str, *args) -> None:  # keep console quiet
        return

    def _send(self, body: bytes, status: int = 200, content_type: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(body, status, "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802 (stdlib API name)
        path = urlparse(self.path).path
        if path == "/api/health":
            self._send_json({"ok": True})
            return
        if path == "/api/cases":
            self._send_json({"cases": all_cases_payload()})
            return
        if path == "/favicon.ico":
            self._send(b"", 204, "image/x-icon")
            return

        rel = path.lstrip("/") or "index.html"
        candidate = (WEB_DIR / rel).resolve()
        try:
            candidate.relative_to(WEB_DIR.resolve())
        except ValueError:
            self._send_json({"error": "Forbidden"}, 403)
            return
        if not candidate.is_file():
            self._send_json({"error": "Not found"}, 404)
            return
        content_type = mimetypes.guess_type(str(candidate))[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in (
            "application/javascript",
            "application/json",
        ):
            content_type += "; charset=utf-8"
        self._send(candidate.read_bytes(), 200, content_type)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path != "/api/analyze":
            self._send_json({"error": "Not found"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(
                {
                    "status": "INPUT_INVALID",
                    "errors": ["Request body is not valid JSON."],
                    "message": "Invalid request.",
                },
                400,
            )
            return
        try:
            result = analyze_payload(data)
        except Exception as error:  # pragma: no cover - defensive
            self._send_json(
                {"status": "ERROR", "errors": [str(error)], "message": "Internal error."},
                500,
            )
            return
        self._send_json(result)


def serve(port: int, host: str = "127.0.0.1", open_browser: bool = True) -> None:
    server = ThreadingHTTPServer((host, port), Lab06Handler)
    actual_port = server.server_address[1]
    url = f"http://{host}:{actual_port}/"
    print(f"Lab 06 web UI: {url}")
    print("Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server.")
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Lab 06 FET Bias & Q-Point web UI server")
    parser.add_argument("--port", type=int, default=8000, help="port (default: 8000)")
    parser.add_argument("--host", default="127.0.0.1", help="bind host (default: 127.0.0.1)")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser")
    args = parser.parse_args(argv)
    serve(args.port, args.host, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
