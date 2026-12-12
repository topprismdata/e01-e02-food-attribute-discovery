"""Validate REF-N expert review; set COMPLETE only on full ACCEPT by named expert."""
import csv
import datetime
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE = os.path.dirname(os.path.abspath(__file__))
REVIEW_PATH = os.path.join(BASE, "reference_normative_expert_review.csv")
FREEZE_PATH = os.path.join(BASE, "reference_normative_freeze.json")
DECISIONS = ("ACCEPT", "REVISE")


def validate_expert_rows(rows):
    bad = []
    accept = 0
    revise = 0
    for r in rows:
        decision = str(r.get("expert_decision") or "").strip().upper()
        if decision == "ACCEPT":
            accept += 1
        elif decision == "REVISE":
            revise += 1
        else:
            bad.append(r.get("attribute_id") or "?")
    if bad:
        raise ValueError(
            "incomplete expert review: %d rows missing/invalid decision (first: %s)"
            % (len(bad), ",".join(bad[:5])))
    return {"total": accept + revise, "accept": accept, "revise": revise}


def main():
    with open(REVIEW_PATH, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    try:
        stats = validate_expert_rows(rows)
    except ValueError as exc:
        print("expert review refused:", exc)
        return 1
    print("expert review stats:", stats)
    if stats["revise"] > 0:
        print("REVISE decisions present: REF-N v3 cycle required; freeze unchanged")
        return 2
    expert_name = str(os.environ.get("REFN_EXPERT_NAME") or "").strip()
    if not expert_name:
        print("named expert required: set REFN_EXPERT_NAME; freeze unchanged")
        return 3
    with open(FREEZE_PATH, encoding="utf-8") as fh:
        freeze = json.load(fh)
    freeze["sha256"] = hashlib.sha256(open(
        os.path.join(BASE, "reference_normative.jsonl"), "rb").read()).hexdigest()
    freeze["expert_review"] = "COMPLETE"
    freeze["expert_confirmation"] = {
        "expert": expert_name,
        "date": datetime.date.today().isoformat(),
        "accept": stats["accept"],
        "revise": stats["revise"],
    }
    with open(FREEZE_PATH, "w", encoding="utf-8") as fh:
        json.dump(freeze, fh, ensure_ascii=False, indent=1)
    print("expert_review=COMPLETE by", expert_name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
