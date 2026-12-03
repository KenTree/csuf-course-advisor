import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch

from backend import model
from backend.server import Handler


class UploadFlow(unittest.TestCase):
    def test_model_extraction_and_ranking_contract(self):
        audit = {
            "recognized": True,
            "catalog": "Fall 2026",
            "ge": "remaining",
            "rows": [
                {"id": course, "term": "2026-fall", "grade": grade, "units": 3, "group": "other"}
                for course, grade in [("CPSC 131", "D"), ("MATH 170A", "A"), ("MATH 150A", "A")]
            ],
            "groups": [
                {
                    "id": group,
                    "required": 18,
                    "earned": 15 if group == "upper_division_core" else 18,
                    "take": ["CPSC 335"],
                }
                for group in model.GROUPS
            ],
            "lab_complete": True,
            "warnings": [],
        }

        def responses(instruction, data, schema):
            if schema == model.AUDIT:
                self.assertEqual(data["target_term"], "2027-spring")
                return audit
            self.assertEqual(set(data["candidates"]), {"CPSC 335"})
            return {
                "options": [
                    {"ids": ["CPSC 999"], "conditional": False},
                    {"ids": ["CPSC 335"], "conditional": True},
                ]
            }

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with patch("backend.model.chat", side_effect=responses), patch(
                "backend.server.extract_pdf", return_value="Test TDA"
            ), patch("backend.server.next_semester", return_value="2027-spring"):
                client = http.client.HTTPConnection(*server.server_address, timeout=5)
                client.request(
                    "POST",
                    "/api/audit",
                    b"%PDF-test",
                    {"Content-Type": "application/pdf"},
                )
                res = client.getresponse()
                data = json.load(res)
                self.assertEqual(res.status, 200)
                self.assertEqual(
                    [c["id"] for o in data["recommendations"] for c in o["courses"]],
                    ["CPSC 335"],
                )
                self.assertTrue(data["recommendations"][0]["conditional"])
                client.close()

                client.request(
                    "POST", "/api/audit", b"%PDF-test",
                    {"Content-Type": "application/pdf", "Accept": "application/x-ndjson"},
                )
                res = client.getresponse()
                self.assertEqual(res.getheader("Content-Type"), "application/x-ndjson")
                events = [json.loads(line) for line in res]
                self.assertEqual(
                    [event["status"] for event in events[:-1]],
                    [
                        "Extracting text from your TDA PDF…",
                        "Parsing your degree audit…",
                        "Interpreting your audit with local Ollama…",
                        "Checking degree requirements and ranking course options…",
                        "Checking course prerequisites with local Ollama…",
                    ],
                )
                self.assertEqual(events[-1], {"plan": data})
                client.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
