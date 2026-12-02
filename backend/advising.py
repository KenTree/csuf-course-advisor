"""Apply catalog membership, credit allocation, and course bundle rules."""

import json
import re
from pathlib import Path

from . import model

ROOT = Path(__file__).resolve().parents[1]
CAT = json.loads((ROOT / "data/catalog.json").read_text())
COURSES = CAT["courses"]
LABELS = dict(
    zip(
        model.GROUPS,
        ["CPSC Core", "CPSC Core", "Required Math", "Math & Science", "CPSC Electives"],
    )
)


def units(cid):
    c = COURSES.get(cid, {})
    options = c.get("unit_options", [])
    return c.get("cs_major_units", options[0] if len(options) == 1 else None)


def course(cid, n):
    record = COURSES.get(cid, {})
    result = {"id": cid, "name": record.get("name", cid), "units": n}
    if record.get("description"):
        result["description"] = record["description"]
    return result


def paired(ids, registered_or_completed):
    """Enforce required lecture/lab pairs captured in the course pages."""
    pairs = [
        ("CPSC 120A", "CPSC 120L"),
        ("CPSC 121A", "CPSC 121L"),
        ("PHYS 225", "PHYS 225L"),
        ("PHYS 226", "PHYS 226L"),
        ("PHYS 227", "PHYS 227L"),
    ]
    science_pairs = [
        ("GEOL 101", "GEOL 101L"),
        ("GEOL 201", "GEOL 201L"),
        ("BIOL 101", "BIOL 101L"),
    ]
    if len(ids) > 1 and not any(
        set(ids) == set(pair) for pair in pairs + science_pairs
    ):
        return False
    covered = set(ids) | registered_or_completed
    for lecture, lab in pairs:
        if (lecture in ids or lab in ids) and not {lecture, lab} <= covered:
            return False
    return "GEOL 201L" not in ids or "GEOL 201" in covered


def plan(audit, term, ranking=model.rank):
    if not audit["recognized"]:
        raise ValueError("A complete Computer Science B.S. degree audit is required.")
    groups = {g["id"]: g for g in audit["groups"]}
    missing = [
        model.GROUP_LABELS[group] for group in model.GROUPS
        if group not in groups or groups[group]["required"] <= 0
    ]
    if missing:
        raise ValueError(
            f"Required units could not be verified for {', '.join(missing)}. "
            "The audit needs to show those requirement headings and unit totals."
        )
    warnings = list(audit["warnings"])
    completed = {k: g["earned"] for k, g in groups.items()}
    in_progress = dict.fromkeys(groups, 0)
    enrolled, blocked, seen = [], set(), set()
    target = model.term_order(term)
    rows = [row for row in audit["rows"] if model.term_order(row["term"]) <= target]
    lower_elective = 0
    pending_lab = False
    for row in rows:
        cid, grade, semester = row["id"], row["grade"].upper().strip(), row["term"]
        key = (cid, semester)
        if key in seen:
            continue
        seen.add(key)
        if grade in ("W", "F", "NC", "WU", "I", "PL"):
            continue
        group = row["group"]
        if grade == "IP":
            blocked.add(cid)
            n = units(cid) or row["units"]
            if not n:
                warnings.append(f"Verify registered units for {cid}.")
            if semester == term:
                enrolled.append(course(cid, n))
            if group in in_progress:
                in_progress[group] += n
            if group == "math_science_electives" and COURSES.get(cid, {}).get(
                "science_lab_format"
            ):
                pending_lab = True
        elif row["units"] > 0:
            blocked.add(cid)
            n = row["units"]
            if (
                group == "general_electives"
                and COURSES.get(cid, {}).get("requirement_id") == "cs_electives"
            ):
                group = "cs_electives"
                warnings.append(
                    f"{cid} counts toward CS electives in this catalog-based projection."
                )
                completed[group] += n
        else:
            continue
        if group == "cs_electives" and int(re.search(r"\d+", cid)[0]) < 300:
            lower_elective += n

    remaining = {
        group: max(0, item["required"] - completed[group] - in_progress[group])
        for group, item in groups.items()
    }
    lab_due = not (audit["lab_complete"] or pending_lab)
    requirements_covered = (
        audit["ge"] == "complete"
        and not lab_due
        and all(n <= 0 for n in remaining.values())
    )
    target_season = term.split("-")[1].capitalize()
    candidates = {}
    for cid, c in COURSES.items():
        g = c["requirement_id"]
        lab_candidate = (
            g == "math_science_electives" and lab_due and c.get("science_lab_format")
        )
        if (
            g not in remaining
            or (remaining[g] <= 0 and not lab_candidate)
            or cid in blocked
            or units(cid) is None
        ):
            continue
        if (
            g == "cs_electives"
            and int(cid.split()[1][:3]) < 300
            and lower_elective + units(cid) > 3
        ):
            continue
        if (
            g == "lower_division_core"
            and cid in CAT["requirements"][g]["choose_one"]
            and blocked.intersection(CAT["requirements"][g]["choose_one"])
        ):
            continue
        take = groups[g]["take"]
        if take and cid not in take:
            continue
        if "2026" not in audit["catalog"] and not take:
            warnings.append(
                "For requirements without a course list, options use the bundled "
                "catalog. Verify that they apply to your catalog year."
            )
        season = c["typical_offering_text"]
        if (
            season
            and season != "Periodically"
            and target_season not in season.split("/")
        ):
            continue
        candidates[cid] = c
    options = (
        ranking({**audit, "rows": rows}, candidates, term)
        if candidates
        else []
    )
    listed = set()
    recommendations = []
    for option in options:
        ids = option["ids"]
        if (
            not ids
            or len(set(ids)) != len(ids)
            or any(i not in candidates for i in ids)
        ):
            continue
        g = candidates[ids[0]]["requirement_id"]
        if any(candidates[i]["requirement_id"] != g for i in ids):
            continue
        completes_lab = (
            g == "math_science_electives"
            and lab_due
            and any(candidates[i].get("science_lab_format") for i in ids)
        )
        if remaining[g] <= 0 and not completes_lab:
            continue
        if not paired(ids, blocked):
            continue
        if g == "cs_electives":
            ld = sum(units(i) for i in ids if int(i.split()[1][:3]) < 300)
            if lower_elective + ld > 3:
                continue
        key = frozenset(ids)
        if key in listed:
            continue
        listed.add(key)
        recommendations.append(
            {
                "courses": [
                    {
                        **course(i, units(i)),
                        "lower_division_elective": g == "cs_electives" and int(i.split()[1][:3]) < 300,
                        "language_choice": i in CAT["requirements"]["lower_division_core"]["choose_one"],
                        "satisfies_lab": g == "math_science_electives" and bool(candidates[i].get("science_lab_format")),
                    }
                    for i in ids
                ],
                "category": LABELS[g],
                "requirement_id": g,
                "priority": (
                    "Highly Suggested" if g in model.GROUPS[:3] else "Suggested"
                ),
                "conditional": option["conditional"],
            }
        )
    if (
        not recommendations
        and (lab_due or any(n > 0 for n in remaining.values()))
    ):
        warnings.append(
            "Some major requirements remain open. Check eligibility and available sections with your advisor."
        )
    if recommendations:
        warnings.append("Term offerings are unverified.")
    return {
        "term": term,
        "recommendations": recommendations,
        "enrolled": enrolled,
        "ge": audit["ge"] == "remaining",
        "ge_units": audit.get("ge_units"),
        "requirements_covered": requirements_covered,
        "requirements": [
            {
                "id": group,
                "label": model.GROUP_LABELS[group],
                "required": groups[group]["required"],
                "completed": completed[group],
                "in_progress": in_progress[group],
                "remaining": remaining[group],
                "lower_division_allowance": max(0, 3 - lower_elective) if group == "cs_electives" else 0,
                "lab_due": group == "math_science_electives" and lab_due,
                "lab_in_progress": group == "math_science_electives" and pending_lab and not audit["lab_complete"],
            }
            for group in model.GROUPS
        ],
        "warnings": list(dict.fromkeys(warnings)),
    }
