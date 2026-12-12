"""Validate REF-O human review completeness; freeze only on full ACCEPT."""
import csv
import datetime
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE = os.path.dirname(os.path.abspath(__file__))
REVIEW_PATH = os.path.join(BASE, "reference_observable_human_review.csv")
FREEZE_PATH = os.path.join(BASE, "reference_observable_freeze.json")
DECISIONS = ("ACCEPT", "REJECT")


def validate_review(rows):
    bad = []
    accept = 0
    reject = 0
    for r in rows:
        decision = str(r.get("human_decision") or "").strip().upper()
        if decision == "ACCEPT":
            accept += 1
        elif decision == "REJECT":
            reject += 1
        else:
            bad.append(r.get("product_id") or "?")
    if bad:
        raise ValueError(
            "incomplete review: %d rows missing/invalid decision (first: %s)"
            % (len(bad), ",".join(bad[:5])))
    return {"total": accept + reject, "accept": accept, "reject": reject}


def main():
    with open(REVIEW_PATH, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    try:
        stats = validate_review(rows)
    except ValueError as exc:
        print("REF confirmation refused:", exc)
        return 1
    print("review stats:", stats)
    if stats["reject"] > 0:
        print("rejects present: evidence regeneration required; freeze unchanged")
        return 2
    with open(FREEZE_PATH, encoding="utf-8") as fh:
        freeze = json.load(fh)
    freeze["output_sha256"] = hashlib.sha256(open(
        os.path.join(BASE, "reference_observable.jsonl"), "rb").read()).hexdigest()
    freeze["human_review"] = "COMPLETE"
    freeze["frozen_denominator"] = freeze.get("eval_units_denom")
    freeze["human_validation_status"] = "CLOSED_OWNER_CONFIRMED"
    freeze["human_confirmation"] = {
        "authority": "owner",
        "date": datetime.date.today().isoformat(),
        "accept": stats["accept"],
        "reject": stats["reject"],
    }
    with open(FREEZE_PATH, "w", encoding="utf-8") as fh:
        json.dump(freeze, fh, ensure_ascii=False, indent=1)
    print("human_review=COMPLETE, frozen_denominator:", freeze["frozen_denominator"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
