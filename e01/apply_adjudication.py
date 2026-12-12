"""Apply owner-confirmed adjudication decisions to audit_labels.csv."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE = os.path.dirname(os.path.abspath(__file__))
LABELS_PATH = os.path.join(BASE, "audit_labels.csv")
RECOMMENDATION_PATH = os.path.join(BASE, "screening_adjudication_recommendation.csv")
STATES = ("INCLUDE", "EXCLUDE", "UNCERTAIN")
FIELDS = ["product_id", "stratum", "human_state", "second_state",
          "adjudicated_state", "annotator_id", "second_annotator_id",
          "minutes", "note"]


def apply_owner_decisions(rows, decisions):
    by_pid = {r["product_id"]: r for r in rows}
    unknown = sorted(set(decisions) - set(by_pid))
    if unknown:
        raise ValueError("unknown product_id in decisions: %s" % ",".join(unknown))
    bad = sorted(pid for pid, state in decisions.items() if state not in STATES)
    if bad:
        raise ValueError("invalid adjudication state for: %s" % ",".join(bad))
    out = [dict(r) for r in rows]
    out_by_pid = {r["product_id"]: r for r in out}
    for pid, state in decisions.items():
        out_by_pid[pid]["adjudicated_state"] = state
    return out, {"applied": len(decisions)}


def load_owner_decisions(path):
    decisions = {}
    with open(path, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            state = str(row.get("owner_decision") or "").strip().upper()
            if state:
                decisions[row["product_id"]] = state
    return decisions


def main():
    decisions = load_owner_decisions(RECOMMENDATION_PATH)
    if not decisions:
        print("no owner_decision filled in recommendation csv; nothing applied")
        return
    with open(LABELS_PATH, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    out, stats = apply_owner_decisions(rows, decisions)
    with open(LABELS_PATH, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for r in out:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    from collections import Counter
    print("applied owner decisions:", stats["applied"])
    print("by state:", dict(Counter(decisions.values())))


if __name__ == "__main__":
    main()
