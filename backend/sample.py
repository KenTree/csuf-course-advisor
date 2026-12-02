"""Synthetic student plus reviewed candidate ordering for the no-model demo."""

from .advising import CAT, model, plan, units


def sample(term):
    lower = CAT["requirements"]["lower_division_core"]["all_of"] + ["CPSC 223P"]
    finished = lower + ["MATH 150A", "MATH 150B", "MATH 170A", "MATH 170B", "MATH 338"]
    rows = [
        {
            "id": cid,
            "grade": "A",
            "units": units(cid),
            "term": f"{int(term[:4])-1}-spring",
            "group": CAT["courses"][cid]["requirement_id"],
        }
        for cid in finished
    ]
    groups = [
        {
            "id": g,
            "required": CAT["requirements"][g]["required_units"],
            "earned": sum(r["units"] for r in rows if r["group"] == g),
            "take": [],
        }
        for g in model.GROUPS
    ]
    audit = {
        "recognized": True,
        "catalog": "Fall 2026",
        "ge": "remaining",
        "ge_units": {"required": 35, "earned": 32, "remaining": 3},
        "groups": groups,
        "rows": rows,
        "lab_complete": False,
        "warnings": [],
    }

    def reviewed(_audit, candidates, _term):
        return [
            {"ids": ids, "conditional": False}
            for ids in [["CPSC 335"], ["CPSC 362"], ["GEOL 101", "GEOL 101L"]]
            if all(cid in candidates for cid in ids)
        ]

    return plan(audit, term, reviewed)
