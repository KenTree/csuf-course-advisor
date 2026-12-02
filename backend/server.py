"""Local web server. Raw PDF requests keep student data out of URLs."""

import json
import threading
from datetime import datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from .advising import ROOT, plan
from .documents import extract_pdf
from .model import parse
from .sample import sample

LOCK = threading.BoundedSemaphore(1)


def next_semester():
    today = datetime.now(ZoneInfo("America/Los_Angeles"))
    if today.month < 8:
        return f"{today.year}-fall"
    return f"{today.year + 1}-spring"


class Handler(SimpleHTTPRequestHandler):
    def send_json(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if urlsplit(self.path).path != "/api/sample":
            return super().do_GET()
        try:
            self.send_json(200, sample(next_semester()))
        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})

    def do_POST(self):
        if urlsplit(self.path).path != "/api/audit":
            return self.send_json(404, {"error": "Unknown endpoint."})
        if self.headers.get_content_type() != "application/pdf":
            return self.send_json(415, {"error": "Upload a PDF."})
        if not LOCK.acquire(blocking=False):
            return self.send_json(
                429, {"error": "Another audit is processing. Please try again shortly."}
            )
        try:
            term = next_semester()
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16 * 1024 * 1024:
                return self.send_json(413, {"error": "Choose a PDF up to 16 MB."})
            text = extract_pdf(self.rfile.read(length))
            self.send_json(200, plan(parse(text, term), term))
        except (KeyError, TypeError, IndexError, json.JSONDecodeError):
            self.send_json(
                422,
                {
                    "error": "Ollama returned incomplete audit data. Retry with an expanded audit."
                },
            )
        except ValueError as exc:
            self.send_json(422, {"error": str(exc)})
        finally:
            LOCK.release()


if __name__ == "__main__":
    print("CSUF Course Advisor running at http://127.0.0.1:8787", flush=True)
    ThreadingHTTPServer(
        ("127.0.0.1", 8787), partial(Handler, directory=str(ROOT / "frontend/dist"))
    ).serve_forever()
