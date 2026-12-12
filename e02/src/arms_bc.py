"""E02-F T08 Arm B/C model adapters (local-only, budget-fenced, retry policy)."""
import hashlib
import json
import re

try:
    from ontology import convert
except ImportError:
    from e02.src.ontology import convert

IMPORT_RECORDED_TIME = "2026-12-12T00:00:00Z"
_UNIT_NORM = {"g": "g", "kg": "kg", "mg": "mg", "ml": "mL", "l": "L",
              "kcal": "kcal", "kj": "kJ", "pcs": "items", "pieces": "items",
              "ct": "items", "bag": "items", "bags": "items"}
_NUM_RE = re.compile(r"(\d+(?:\.\d+)?)\s*([A-Za-z%]+)?")


class ArmConfig:
    def __init__(self, arm="B", model_id="LOCAL_DEMO_MODEL",
                 max_input_chars=200000, max_retries=2, view=None):
        self.arm = arm
        self.model_id = model_id
        self.max_input_chars = max_input_chars
        self.max_retries = max_retries
        self.view = view or ("minimal" if arm == "B" else "full")


class DemoLocalProvider:
    """Deterministic local stub: valid empty extraction, no external calls."""

    def __call__(self, messages):
        return "[]"


def build_messages(texts, attrs, view):
    if view == "minimal":
        view_data = {
            aid: {"value_type": rec.get("value_type"),
                  "canonical_unit": rec.get("canonical_unit"),
                  "dimension": rec.get("dimension")}
            for aid, rec in sorted(attrs.items())
        }
    else:
        view_data = attrs
    instruction = (
        "Extract food attribute facts from the product texts. "
        "Reply with a JSON list of {attribute_id, raw_value} objects only."
    )
    return [
        {"role": "system", "content": instruction + "\n" + json.dumps(view_data, sort_keys=True, ensure_ascii=False)},
        {"role": "user", "content": json.dumps(texts, sort_keys=True, ensure_ascii=False)},
    ]


def run_arm(snapshot, attrs, provider, config):
    by_field = {(r["product_id"], r["source_field"]): r for r in snapshot.get("source_records", [])}
    facts = []
    evidence = []
    failures = []
    rejected = []
    calls = 0
    retries = 0
    for product in snapshot.get("products", []):
        pid = product["product_id"]
        texts = {}
        for field in ("title", "description", "specifications"):
            srec = by_field.get((pid, field))
            texts[field] = srec["raw_text"] if srec else ""
        messages = build_messages(texts, attrs, config.view)
        input_chars = len(json.dumps(messages, ensure_ascii=False))
        if input_chars > config.max_input_chars:
            failures.append({"product_id": pid, "reason": "BUDGET_EXCEEDED", "attempts": 0})
            continue
        parsed = None
        attempts = 0
        while True:
            attempts += 1
            calls += 1
            try:
                raw_out = provider(messages)
            except Exception:
                if attempts > config.max_retries:
                    failures.append({"product_id": pid, "reason": "PROVIDER_ERROR", "attempts": attempts})
                    break
                retries += 1
                continue
            try:
                candidate = json.loads(raw_out)
                if not isinstance(candidate, list):
                    raise ValueError("provider output must be a JSON list")
                parsed = candidate
            except Exception:
                if attempts > config.max_retries:
                    failures.append({"product_id": pid, "reason": "PARSE_ERROR", "attempts": attempts})
                    break
                retries += 1
                continue
            break
        if parsed is None:
            continue
        for item in parsed:
            if not isinstance(item, dict):
                rejected.append({"product_id": pid, "reason": "ITEM_NOT_OBJECT"})
                continue
            attr_id = item.get("attribute_id")
            raw_value = item.get("raw_value")
            if attr_id not in attrs:
                rejected.append({"product_id": pid, "attribute_id": attr_id, "reason": "UNKNOWN_ATTRIBUTE"})
                continue
            if not isinstance(raw_value, str) or not raw_value:
                rejected.append({"product_id": pid, "attribute_id": attr_id, "reason": "RAW_VALUE_INVALID"})
                continue
            bound = None
            for field in ("title", "description", "specifications"):
                idx = texts[field].find(raw_value)
                if idx >= 0:
                    bound = (field, idx, idx + len(raw_value))
                    break
            if bound is None:
                rejected.append({"product_id": pid, "attribute_id": attr_id, "reason": "UNBOUND_RAW_VALUE"})
                continue
            field, start, end = bound
            srec = by_field[(pid, field)]
            digest = hashlib.sha256(("%s|%s|%d|%d|%s" % (pid, field, start, end, raw_value)).encode("utf-8")).hexdigest()
            evid = "EV%s-%s" % (config.arm, digest[:12])
            evidence.append({
                "schema_version": "e02-draft-0.1",
                "created_version": config.model_id,
                "recorded_time": IMPORT_RECORDED_TIME,
                "source_ref": "snapshot:%s" % pid,
                "evidence_id": evid,
                "source_id": srec["source_id"],
                "source_sha256": srec["sha256"],
                "start": start,
                "end": end,
                "quote": raw_value,
                "context_refs": [],
                "discovery_method": "arm_%s:%s" % (config.arm.lower(), config.model_id),
                "source_group": "snapshot",
            })
            canonical = attrs[attr_id].get("canonical_unit")
            dimension = attrs[attr_id].get("dimension")
            normalized = None
            reasons = []
            nm = _NUM_RE.search(raw_value)
            if attr_id == "food.net_count" and nm:
                normalized = nm.group(1)
            elif nm and nm.group(2) and canonical:
                unit_norm = _UNIT_NORM.get(nm.group(2).lower(), nm.group(2))
                conv, reason = convert(nm.group(1), unit_norm, canonical, dimension)
                normalized = conv
                if conv is None:
                    reasons = [reason or "UNIT_UNKNOWN"]
            else:
                reasons = ["TEXT_VALUE_ONLY"]
            facts.append({
                "schema_version": "e02-draft-0.1",
                "created_version": config.model_id,
                "recorded_time": IMPORT_RECORDED_TIME,
                "source_ref": "snapshot:%s" % pid,
                "fact_id": "F%s-%s" % (config.arm, hashlib.sha256(
                    ("%s|%s|%s" % (pid, attr_id, evid)).encode("utf-8")).hexdigest()[:16]),
                "product_id": pid,
                "subject_id": "%s:PRODUCT" % pid,
                "subject_kind": "PRODUCT",
                "attribute_id": attr_id,
                "attribute_version": attrs[attr_id].get("version"),
                "raw_value": raw_value,
                "normalized_value": normalized,
                "unit": canonical,
                "basis": {"kind": "PER_PACKAGE", "quantity": "1", "unit": "package"},
                "product_state": "UNKNOWN",
                "qualifier": "EXACT",
                "assertion_kind": "SOURCE",
                "evidence_ids": [evid],
                "derivation_ref": None,
                "source_assertor": config.arm,
                "valid_time": None,
                "status": "ASSERTED" if normalized is not None else "PARTIAL",
                "unknown_reasons": reasons,
                "evidence_links": [{"evidence_id": evid, "relation": "SUPPORTS"}],
            })
    facts.sort(key=lambda f: (f["product_id"], f["attribute_id"], f["fact_id"]))
    evidence.sort(key=lambda e: e["evidence_id"])
    return {
        "facts": facts,
        "evidence": evidence,
        "failures": failures,
        "rejected": rejected,
        "log": {"arm": config.arm, "model_id": config.model_id, "view": config.view,
                "provider_calls": calls, "retries": retries},
    }
