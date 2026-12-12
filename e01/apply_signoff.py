"""Build g1_signoff.json from owner approver name and current protocol SHAs."""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE = os.path.dirname(os.path.abspath(__file__))
FROZEN_NUMBERS = {"pilot_total": 80, "dev": 24, "eval": 56,
                  "audit_total": 400, "precision_min": 0.95, "wilson_min": 0.90}


def _sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def build_signoff(approver, screening_sha, evaluation_sha):
    approver = str(approver or "").strip()
    if not approver:
        raise ValueError("approver empty")
    for label, value in (("screening", screening_sha), ("evaluation", evaluation_sha)):
        if len(str(value or "")) != 64:
            raise ValueError("%s sha must be 64 hex chars" % label)
    return {
        "decision": "APPROVED",
        "approver": approver,
        "frozen_numbers": dict(FROZEN_NUMBERS),
        "screening_protocol_sha256": screening_sha,
        "evaluation_protocol_sha256": evaluation_sha,
    }


def main():
    approver = str(os.environ.get("SIGNOFF_APPROVER") or "").strip()
    if not approver:
        print("signoff refused: set SIGNOFF_APPROVER to owner name; nothing written")
        return 1
    protocol_path = os.path.join(BASE, "evaluation_protocol.json")
    with open(protocol_path, encoding="utf-8") as fh:
        protocol = json.load(fh)
    protocol["status"] = "APPROVED"
    with open(protocol_path, "w", encoding="utf-8") as fh:
        json.dump(protocol, fh, ensure_ascii=False, indent=1)
    out = build_signoff(
        approver,
        _sha256(os.path.join(BASE, "screening_protocol.json")),
        _sha256(protocol_path))
    template_path = os.path.join(BASE, "g1_signoff_template.json")
    if os.path.exists(template_path):
        with open(template_path, encoding="utf-8") as fh:
            steps = json.load(fh).get("steps")
        if steps:
            out["steps"] = steps
    with open(os.path.join(BASE, "g1_signoff.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("g1_signoff.json written, approver:", approver)
    return 0


if __name__ == "__main__":
    sys.exit(main())
