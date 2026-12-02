import unittest
from unittest.mock import patch

from backend import model


def fragment(**values):
    base = dict(
        program="unknown",
        catalog="",
        ge="unknown",
        groups=[],
        rows=[],
        lab_complete=False,
        warnings=[],
        ending_section="CPSC-ELECT",
    )
    return {**base, **values}


class ModelBudgetTests(unittest.TestCase):
    def test_semantic_headings_recover_groups_omitted_by_model(self):
        text = (
            "Program: Computer Science, B.S.\nCatalog Year: Fall 2022\n"
            "Lower-Level Core (18 credits)\n6 credits earned\n"
            "Upper Division Core (30 units)\nEarned: 0\n"
            "Mathematics Required\nRequired credits: 18\nCompleted credits: 11\n"
            "Science & Math Options (12 credits)\n4 credits completed\n"
            "NO Computer Science Electives (15 units)\n"
            "- CPSC Electives [CPSC-ELECT]\n0 units earned\n"
            "G.P.A. OF ALL COURSES ATTEMPTED IN COMPUTER SCIENCE\n"
            "54 units earned\n"
        )
        with patch.object(model, "extract_parts", return_value=[fragment()]):
            audit = model.parse(text, "2027-spring")
        self.assertTrue(audit["recognized"])
        self.assertEqual(audit["catalog"], "Fall 2022")
        self.assertEqual([g["required"] for g in audit["groups"]], [18, 30, 18, 12, 15])
        self.assertEqual([g["earned"] for g in audit["groups"]], [6, 0, 11, 4, 0])

    def test_default_split_requirements_and_pending_ge_need_no_model(self):
        codes = [
            ("CPSCLD-A1", 3), ("CPSCLD-A2", 3), ("CPSCLDB", 3), ("CPSCLDCC", 9),
            ("CPSCUD-A", 15), ("CPSCUD-B", 15), ("CPSCLDMATH-A", 6),
            ("CPSCLDMATH-B", 8), ("CPSCMATHUD", 4), ("CPSCSCIENCE", 12),
            ("CPSC-ELECT", 15),
        ]
        bodies = {
            "CPSCLDCC": "SP24 TRSFR9501 5.0 C DATA STRUCTURES\n",
            "CPSCUD-B": "SP26 CPSC 471 3.0 A\nNO SCIENCE AND MATHEMATICS\nEARNED: 28.0 UNITS\n",
        }
        text = (
            "PROGRAM CODE: BS CPSC  CATALOG YEAR: FA2024\n"
            "BACHELOR OF SCIENCE\nCOMPUTER SCIENCE\n"
            "***GENERAL EDUCATION PROGRAM***\nNO D. SOCIAL SCIENCES\n"
            "- GE D.2 AMERICAN HISTORY\nFA26 AFAM 190 0.0 IP\nOK GE UNITS\n"
            + "".join(
                f"Section\n({units} UNITS) [{code}]\nTerm Course Credits Grade\n"
                + bodies.get(code, "")
                for code, units in codes
            )
            + "GRADE POINT AVERAGE REQUIREMENTS FOR COMPUTER SCIENCE\n"
        )
        with patch.object(model, "chat", side_effect=AssertionError("Unexpected model call")):
            audit = model.parse(text, "2027-spring")
        self.assertEqual([g["required"] for g in audit["groups"]], [18, 30, 18, 12, 15])
        self.assertEqual([g["earned"] for g in audit["groups"]], [5, 3, 0, 0, 0])
        self.assertEqual(audit["ge"], "complete")
        self.assertEqual(model.printed_ge(text, "2026-spring"), "remaining")

    def test_default_download_heading_and_catalog_format(self):
        headings = [
            "+   1) CPSC LOWER DIVISION CORE COURSES (18 UNITS)\n    [CPSCLD]",
            "-   2) CPSC UPPER DIVISION CORE COURSES (30 UNITS)\n    [CPSCUD]",
            "+   3) CPSC MATHEMATICS REQUIREMENTS (18 UNITS)\n    [CPSCMATH]",
            "-   4) CPSC SCIENCE AND MATH ELECTIVES (12 UNITS)\n    [CPSCSCIENCE]",
            "-      CPSC ELECTIVES (15 UNITS)\n    [CPSC-ELECT]",
        ]
        text = (
            "PROGRAM CODE: BS CPSC              CATALOG YEAR: FA2022\n"
            "        BACHELOR OF SCIENCE\n"
            "         COMPUTER SCIENCE\n"
            "****GENERAL EDUCATION PROGRAM****\n"
            "OK          A. CORE COMPETENCIES\n"
            "OK          GENERAL EDUCATION UNITS\n"
            + "\n".join("    " + heading for heading in headings)
            + "\n    SP26 CPSC 464  3.0  A   Software Architecture\n"
            "    SP27 CPSC 254  0.0       IP Applied AI\n"
            "    GRADE POINT AVERAGE REQUIREMENTS FOR COMPUTER SCIENCE\n"
            "    GENERAL ELECTIVES--THE CREDITS FROM THESE COURSES COUNT\n"
            "    SP26 CPSC 476  3.0 A  Edge AI\n"
            "****SUMMARY OF UNITS****\n"
        )
        with patch.object(model, "extract_parts", return_value=[fragment(ge="remaining")]):
            audit = model.parse(text, "2027-spring")
        self.assertTrue(audit["recognized"])
        self.assertEqual(audit["catalog"], "Fall 2022")
        self.assertEqual([group["required"] for group in audit["groups"]], [18, 30, 18, 12, 15])
        self.assertEqual(audit["groups"][-1]["earned"], 3)
        self.assertEqual(audit["rows"][-2]["grade"], "IP")
        self.assertEqual(audit["rows"][-1]["group"], "general_electives")
        self.assertEqual(audit["ge"], "complete")

    def test_normalizes_course_terms_and_flags_unreadable_rows(self):
        row = dict(id="CPSC 464", term="SP26", grade="A", units=3, group="cs_electives")
        unreadable = {**row, "id": "CPSC 481", "term": "unknown"}
        audit = model.merge_parts([
            fragment(rows=[row, unreadable]),
            fragment(rows=[{**row, "term": "Spring 2026"}]),
        ])
        self.assertEqual(audit["rows"], [{**row, "term": "2026-spring"}])
        self.assertIn("Verify CPSC 481: a course term could not be read.", audit["warnings"])

    def test_print_layout_recovers_major_credit_from_ocr_rows(self):
        sections = [
            ("CPSC LOWER DIVISION CORE COURSES", "CPSCLD", 18, "SP25 CPSC 240 30 A"),
            ("CPSC UPPER DIVISION CORE COURSES", "CPSCUD", 30, "SP27 CPSC 491 0.0 IP"),
            ("CPSC MATHEMATICS REQUIREMENTS", "CPSCMATH", 18, "FA23 MATH 150A 40 A"),
            ("CPSC SCIENCE AND MATH ELECTIVES", "CPSCSCIENCE", 12, "SP24 BIOL 101L 10 A"),
            ("CPSC ELECTIVES", "CPSC-ELECT", 15,
             "TAKE==> CPSC 352(FA23 or after) OR\n\nCPSC 452(through SS23),454"),
        ]
        text = (
            "BACHELOR OF SCIENCE - COMPUTER SCIENCE\n"
            "BS CPSC Fall 2022\n"
            + "\n".join(f"{h} ({n} UNITS)\n[{c}]\n{body}" for h, c, n, body in sections)
            + "\nGRADE POINT AVERAGE REQUIREMENTS FOR COMPUTER SCIENCE\n"
        )
        with patch.object(model, "extract_parts", return_value=[fragment(program="unsupported")]):
            audit = model.parse(text, "2027-spring")
        self.assertTrue(audit["recognized"])
        self.assertEqual(audit["catalog"], "Fall 2022")
        self.assertTrue(audit["lab_complete"])
        self.assertEqual([g["required"] for g in audit["groups"]], [18, 30, 18, 12, 15])
        self.assertEqual([g["earned"] for g in audit["groups"]], [3, 0, 4, 1, 0])
        self.assertEqual(audit["groups"][-1]["take"], ["CPSC 352", "CPSC 454"])

    def test_printed_program_survives_misclassified_requirement_fragment(self):
        text = (
            "BACHELOR OF SCIENCE - COMPUTER SCIENCE\n"
            + "Requirement details\n" * 200
            + "[CPSCLD]\n[CPSCUD]\n[CPSCMATH]\n[CPSCSCIENCE]\n[CPSC-ELECT]\n"
        )
        parts = [fragment(program="general_cs"), fragment(program="unsupported")]
        with patch.object(model, "extract_parts", return_value=parts):
            self.assertTrue(model.parse(text, "2027-spring")["recognized"])
            self.assertFalse(
                model.parse(text + "\nConcentration: Example\n", "2027-spring")[
                    "recognized"
                ]
            )

    def test_length_stop_enters_recovery(self):
        from io import BytesIO

        with patch(
            "backend.model.urlopen", return_value=BytesIO(b'{"done_reason":"length"}')
        ):
            with self.assertRaises(model.OutputLimit):
                model.chat("extract", {}, model.PART)

    def test_splits_a_truncated_result_and_merges_repeated_attempts(self):
        chunks_seen = []
        row = dict(
            id="CPSC 464", term="2026-spring", grade="A", units=3, group="cs_electives"
        )
        group = dict(
            id="cs_electives", required=15, printed_earned=None, take=["CPSC 464"]
        )

        def respond(instruction, data, schema):
            if schema == model.AUDIT or len(data["fragment"]) > 600:
                raise model.OutputLimit()
            chunks_seen.append(data["fragment"])
            if len(chunks_seen) == 1:
                return fragment(
                    program="general_cs",
                    ge="complete",
                    catalog="Fall 2022",
                    rows=[row],
                    groups=[group],
                )
            return fragment(rows=[{**row, "group": "other"}], groups=[group])

        original = "abc\n" * 400
        with patch.object(model, "chat", side_effect=respond):
            audit = model.parse(original, "2027-spring")
        self.assertEqual("".join(chunks_seen), original)
        self.assertTrue(audit["recognized"])
        self.assertEqual(audit["rows"], [row])
        self.assertEqual(audit["groups"][0]["earned"], 3)
        self.assertEqual(audit["groups"][0]["take"], ["CPSC 464"])

    def test_long_audit_above_old_input_limit(self):
        text = "Course history line\n" * 2500
        received = []

        def respond(_, data, schema):
            self.assertEqual(schema, model.PART)
            self.assertLessEqual(len(data["fragment"]), 3500)
            received.append(data["fragment"])
            return fragment()

        with patch.object(model, "chat", side_effect=respond):
            model.parse(text, "2027-spring")
        self.assertEqual("".join(received), text)

    def test_rank_recovers_and_keeps_bundle_together(self):
        ids = ["BIOL 101", "BIOL 101L", "CPSC 335"]
        candidates = {
            cid: {
                "requirement_id": (
                    "upper_division_core"
                    if cid == "CPSC 335"
                    else "math_science_electives"
                )
            }
            for cid in ids
        }

        def respond(_, data, schema):
            batch = list(data["candidates"])
            if len(batch) > 2:
                raise model.OutputLimit()
            return {"options": [{"ids": batch, "conditional": False}]}

        with patch.object(model, "chat", side_effect=respond):
            result = model.rank(
                dict(rows=[], catalog="Fall 2026", lab_complete=False),
                candidates,
                "2027-spring",
            )
        self.assertEqual(
            [o["ids"] for o in result], [["CPSC 335"], ["BIOL 101", "BIOL 101L"]]
        )

    def test_unrecoverable_fragment_fails_without_partial_output(self):
        with patch.object(model, "chat", side_effect=model.OutputLimit):
            with self.assertRaisesRegex(ValueError, "single audit entry"):
                model.parse("one course", "2027-spring")
