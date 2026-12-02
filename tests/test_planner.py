import unittest
from datetime import datetime
from unittest.mock import patch

from backend.sample import sample
from backend.advising import model, plan
from backend.documents import extract_pdf
from backend.server import next_semester


class AdvisorTests(unittest.TestCase):
    def test_lists_all_eligible_alternatives_for_the_same_open_credits(self):
        ids = ["CPSC 323", "CPSC 351", "CPSC 362", "CPSC 471"]
        audit = {
            "recognized": True,
            "groups": [
                {"id": group, "required": 30, "earned": 29 if i == 1 else 30,
                 "take": ids if i == 1 else []}
                for i, group in enumerate(model.GROUPS)
            ],
            "rows": [
                {"id": cid, "term": "2026-fall", "grade": "B", "units": 3,
                 "group": "lower_division_core"}
                for cid in ["CPSC 131", "CPSC 240"]
            ],
            "catalog": "Fall 2022",
            "ge": "remaining",
            "warnings": [],
            "lab_complete": True,
        }
        with patch.object(model, "chat", side_effect=AssertionError("Simple prerequisite")):
            result = plan(audit, "2027-spring")
        self.assertEqual(
            [option["courses"][0]["id"] for option in result["recommendations"]],
            ids[:3],
        )

    def test_next_semester_rolls_from_fall_to_spring(self):
        with patch("backend.server.datetime") as calendar:
            calendar.now.return_value = datetime(2026, 7, 31)
            self.assertEqual(next_semester(), "2026-fall")
            calendar.now.return_value = datetime(2026, 8, 1)
            self.assertEqual(next_semester(), "2027-spring")

    def test_later_registration_is_excluded_from_ranking(self):
        audit = {
            "recognized": True,
            "groups": [
                {"id": group, "required": 3, "earned": 3 if i else 0, "take": []}
                for i, group in enumerate(model.GROUPS)
            ],
            "rows": [
                {"id": "CPSC 131", "term": "2027-fall", "grade": "IP", "units": 0,
                 "group": "lower_division_core"},
            ],
            "catalog": "Fall 2026",
            "ge": "complete",
            "warnings": [],
            "lab_complete": True,
        }
        def rank(scoped_audit, candidates, term):
            self.assertEqual(scoped_audit["rows"], [])
            self.assertIn("CPSC 131", candidates)
            return [{"ids": ["CPSC 131"], "conditional": False}]

        result = plan(audit, "2027-spring", rank)
        self.assertEqual(result["enrolled"], [])
        self.assertEqual(result["recommendations"][0]["courses"][0]["id"], "CPSC 131")

    def test_sample_selection(self):
        result = sample("2027-spring")
        self.assertTrue(result["ge"])
        self.assertEqual(len(result["recommendations"]), 3)
        self.assertEqual(
            sum(c["units"] for o in result["recommendations"] for c in o["courses"]), 10
        )

    def test_edge_ai_credit_and_scheduled_courses(self):
        groups = [
            {"id": g, "required": 15, "earned": 15, "take": []} for g in model.GROUPS
        ]
        groups[-1]["earned"] = 3
        rows = [
            {"id": cid, "units": units, "grade": grade, "group": group, "term": term}
            for cid, units, grade, group, term in [
                ("CPSC 476", 3, "A", "general_electives", "2026-spring"),
                ("CPSC 386", 0, "IP", "cs_electives", "2026-fall"),
                ("CPSC 483", 0, "IP", "cs_electives", "2026-fall"),
                ("CPSC 254", 0, "IP", "cs_electives", "2027-spring"),
            ]
        ]
        audit = {
            "recognized": True,
            "groups": groups,
            "rows": rows,
            "catalog": "Fall 2022",
            "ge": "complete",
            "warnings": [],
            "lab_complete": True,
        }
        out = plan(audit, "2027-spring", lambda *_: self.fail("Unexpected candidate"))
        self.assertEqual(out["recommendations"], [])
        self.assertEqual(out["enrolled"][0]["units"], 3)
        self.assertTrue(out["requirements_covered"])

    def test_invalid_document(self):
        with self.assertRaises(ValueError):
            extract_pdf(b"not a pdf")
