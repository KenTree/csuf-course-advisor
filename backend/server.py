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
from .model import parse, rank
from .sample import sample

LOCK = threading.BoundedSemaphore(1)
AUDIT_STREAM = "application/x-ndjson"


def next_semester():
    today = datetime.now(ZoneInfo("America/Los_Angeles"))
    if today.month < 8:
        return f"{today.year}-fall"
    return f"{today.year + 1}-spring"


class Handler(SimpleHTTPRequestHandler):
    def send_event(self, **event):
        self.wfile.write((json.dumps(event) + "\n").encode())
        self.wfile.flush()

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
        streaming = False
        try:
            term = next_semester()
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16 * 1024 * 1024:
                return self.send_json(413, {"error": "Choose a PDF up to 16 MB."})
            pdf = self.rfile.read(length)
            streaming = self.headers.get("Accept") == AUDIT_STREAM
            if streaming:
                self.send_response(200)
                self.send_header("Content-Type", AUDIT_STREAM)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.send_event(status="Extracting text from your TDA PDF…")
            text = extract_pdf(pdf)
            if streaming:
                self.send_event(status="Parsing your degree audit…")
                audit = parse(text, term, on_model=partial(
                    self.send_event, status="Interpreting your audit with local Ollama…"
                ))
                self.send_event(status="Checking degree requirements and ranking course options…")
                result = plan(audit, term, ranking=partial(rank, on_model=partial(
                    self.send_event, status="Checking course prerequisites with local Ollama…"
                )))
                self.send_event(plan=result)
            else:
                self.send_json(200, plan(parse(text, term), term))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (KeyError, TypeError, IndexError, json.JSONDecodeError):
            self.send_audit_error(
                streaming,
                "Ollama returned incomplete audit data. Retry with an expanded audit.",
            )
        except ValueError as exc:
            self.send_audit_error(streaming, str(exc))
        finally:
            LOCK.release()

    def send_audit_error(self, streaming, message):
        if streaming:
            self.send_event(error=message)
        else:
            self.send_json(422, {"error": message})


if __name__ == "__main__":
    print("CSUF Course Advisor running at http://127.0.0.1:8787", flush=True)
    ThreadingHTTPServer(
        ("127.0.0.1", 8787), partial(Handler, directory=str(ROOT / "frontend/dist"))
    ).serve_forever()
