"""E02-F T06 ontology compatibility layer (DEV draft, REF-N unapproved)."""
import hashlib
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN

CONVERSION_TABLE_VERSION = "v1"
DIMENSION_BY_UNIT = {
    "mg": "mass", "g": "mass", "kg": "mass",
    "mL": "volume", "L": "volume",
    "kJ": "energy", "kcal": "energy",
    "items": "count", "%": "ratio",
}
ALLOWED_UNITS_BY_DIMENSION = {
    "mass": ["mg", "g", "kg"],
    "volume": ["mL", "L"],
    "energy": ["kJ", "kcal"],
    "count": ["items"],
    "ratio": ["%"],
    "NONE": [],
    "UNKNOWN": [],
}
PARENT_MAP = {
    "food.net_mass": "food.net_content",
    "food.volume": "food.net_content",
    "food.net_count": "food.net_content",
    "food.milk_flavor": "food.flavor",
    "food.milk_ingredient": "food.key_ingredient",
}


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def load_ontology(refn_path, freeze_path):
    with open(freeze_path, encoding="utf-8") as fh:
        freeze = json.load(fh)
    with open(refn_path, "rb") as fh:
        raw = fh.read()
    source_sha256 = hashlib.sha256(raw).hexdigest()
    if source_sha256 != freeze.get("sha256"):
        raise ValueError("REF-N sha256 mismatch with freeze")
    rows = []
    for line in raw.decode("utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    attributes = {}
    for entry in rows:
        aid = entry["attribute_id"]
        if aid in attributes:
            raise ValueError("duplicate attribute_id: %s" % aid)
        attributes[aid] = entry
    if len(rows) != freeze.get("entries"):
        raise ValueError("entry count mismatch: %d != %r" % (len(rows), freeze.get("entries")))
    for child, parent in PARENT_MAP.items():
        if child not in attributes or parent not in attributes:
            raise ValueError("parent relation target missing: %s -> %s" % (child, parent))
        if not attributes[child].get("reference_version") or not attributes[parent].get("reference_version"):
            raise ValueError("parent relation version missing: %s -> %s" % (child, parent))
    for aid in attributes:
        seen = set()
        cur = aid
        while cur in PARENT_MAP:
            if cur in seen:
                raise ValueError("parent cycle at %s" % aid)
            seen.add(cur)
            cur = PARENT_MAP[cur]
    semantic_constraints = []
    for entry in rows:
        for target_id in entry.get("not_equivalent_to") or []:
            if target_id not in attributes:
                raise ValueError("semantic constraint target missing: %s" % target_id)
            if not attributes[target_id].get("reference_version"):
                raise ValueError("semantic constraint target version missing: %s" % target_id)
            semantic_constraints.append({
                "kind": "NOT_EQUIVALENT",
                "source_attribute_id": entry["attribute_id"],
                "source_version": entry.get("reference_version"),
                "target_attribute_id": target_id,
                "target_version": attributes[target_id].get("reference_version"),
            })
    semantic_constraints.sort(key=lambda c: (c["source_attribute_id"], c["target_attribute_id"]))
    bundle_payload = {
        "source_sha256": source_sha256,
        "entries": sorted(rows, key=lambda r: r["attribute_id"]),
        "semantic_constraints": semantic_constraints,
        "conversion_table_version": CONVERSION_TABLE_VERSION,
        "dimension_by_unit": DIMENSION_BY_UNIT,
        "allowed_units_by_dimension": ALLOWED_UNITS_BY_DIMENSION,
        "conversion_factors": {d: {u: str(f) for u, f in t.items()}
                               for d, t in CONVERSION_FACTORS.items()},
        "parent_map": PARENT_MAP,
        "scoring_policy": SCORING_POLICY,
    }
    bundle_sha256 = hashlib.sha256(_canonical(bundle_payload)).hexdigest()
    source_status = "APPROVED" if freeze.get("expert_review") == "COMPLETE" else "PENDING"
    return {
        "source_approval_status": source_status,
        "adapter_approval_status": "DRAFT_UNAPPROVED",
        "ontology_approval_gate": "HOLD",
        "formal_evaluation_allowed": False,
        "attributes": attributes,
        "entry_count": len(rows),
        "source_sha256": source_sha256,
        "semantic_constraints": semantic_constraints,
        "bundle_sha256": bundle_sha256,
    }


SCHEMA_VERSION = "e02-draft-0.1"
IMPORT_RECORDED_TIME = "2026-12-12T00:00:00Z"


def _dimension_for(unit):
    if not unit:
        return "NONE"
    return DIMENSION_BY_UNIT.get(unit, "UNKNOWN")


def adapt_entry(entry, bundle):
    aid = entry["attribute_id"]
    unit = entry.get("unit") or None
    dimension = _dimension_for(unit)
    parent = PARENT_MAP.get(aid)
    relations = []
    if parent:
        relations.append({
            "relation": "IS_A",
            "target_attribute_id": parent,
            "target_version": bundle["attributes"][parent].get("reference_version"),
        })
    draft = {"provenance": "DEV_DERIVED", "approval_status": "DRAFT_UNAPPROVED"}
    return {
        "schema_version": SCHEMA_VERSION,
        "created_version": entry.get("reference_version"),
        "recorded_time": IMPORT_RECORDED_TIME,
        "source_ref": "reference_normative.jsonl",
        "attribute_id": aid,
        "version": entry.get("reference_version"),
        "definition": entry.get("definition"),
        "value_type": entry.get("data_type"),
        "dimension": dimension,
        "allowed_units": list(ALLOWED_UNITS_BY_DIMENSION.get(dimension, [])),
        "canonical_unit": unit,
        "basis_policy": {"basis": entry.get("measurement_basis") or "unspecified", **draft},
        "state_policy": {"unknown": "null+reason", "missing": "null+reason", **draft},
        "subject_policy": {"default_subject_kind": "PRODUCT", **draft},
        "applicability": list(entry.get("applicable_product_types") or []),
        "relations": relations,
        "evidence_policy": {"min_evidence_for_asserted": 1, **draft},
        "risk_policy": {"status": "UNASSESSED",
                        "requirement_level": entry.get("requirement_level")},
        "status": bundle.get("adapter_approval_status", "DRAFT_UNAPPROVED"),
        "provenance": entry.get("reference_source"),
        "approval_ref": None,
    }


def adapt_ontology(bundle):
    return {aid: adapt_entry(entry, bundle)
            for aid, entry in sorted(bundle["attributes"].items())}


def validate_typed_value(fact, attrs):
    """Ontology-level check: typed value kind must fit the attribute data_type."""
    val = fact.get("value")
    if val is None:
        if fact.get("normalized_value") is None:
            return []
        rec = attrs.get(fact.get("attribute_id")) or {}
        return [] if rec.get("value_type") in ("Decimal", "Integer") else ["ONTOLOGY_TYPE_MISMATCH"]
    rec = attrs.get(fact.get("attribute_id")) or {}
    data_type = rec.get("value_type")
    allowed = {
        "Decimal": {"DECIMAL"},
        "Integer": {"DECIMAL"},
        "Text": {"TEXT", "ENUM", "ENTITY_REF"},
        "Enum": {"ENUM"},
    }
    t = val.get("type") if isinstance(val, dict) else None
    if data_type in allowed:
        return [] if t in allowed[data_type] else ["ONTOLOGY_TYPE_MISMATCH"]
    if t in ("BOOLEAN", "RANGE", "SET"):
        return ["ONTOLOGY_TYPE_MISMATCH"]
    return []


def normalize_fact(fact):
    """Single canonical entry: typed DECIMAL supplies normalized_value when the legacy field is absent.

    All downstream consumers (gate conflicts, unit checks, scoring) must read the
    normalized view so old-field and typed-value representations cannot diverge.
    """
    out = dict(fact)
    val = out.get("value")
    if isinstance(val, dict) and val.get("type") == "DECIMAL" and out.get("normalized_value") is None:
        out["normalized_value"] = val.get("decimal")
    return out


CONVERSION_FACTORS = {
    "mass": {"mg": Decimal("0.001"), "g": Decimal("1"), "kg": Decimal("1000")},
    "volume": {"mL": Decimal("1"), "L": Decimal("1000")},
    "energy": {"kJ": Decimal("1"), "kcal": Decimal("4.184")},
    "count": {"items": Decimal("1")},
}
QUANTUM = Decimal("0.000001")


def _norm_decimal(d):
    return format(d.normalize(), "f")


def convert(value, from_unit, to_unit, dimension):
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None, "VALUE_INVALID"
    if not dec.is_finite():
        return None, "VALUE_INVALID"
    if dimension == "ratio":
        return None, "RATIO_BASIS_UNBOUND"
    table = CONVERSION_FACTORS.get(dimension)
    if table is None or from_unit not in table or to_unit not in table:
        return None, "UNIT_UNKNOWN_OR_DIMENSION_MISMATCH"
    if DIMENSION_BY_UNIT.get(from_unit) != dimension or DIMENSION_BY_UNIT.get(to_unit) != dimension:
        return None, "UNIT_UNKNOWN_OR_DIMENSION_MISMATCH"
    if dimension == "count":
        if dec != dec.to_integral_value() or not (dec > 0):
            return None, "COUNT_NOT_POSITIVE_INT"
    result = dec * table[from_unit] / table[to_unit]
    if dimension == "energy":
        try:
            result = result.quantize(QUANTUM, rounding=ROUND_HALF_EVEN)
        except InvalidOperation:
            return None, "VALUE_INVALID"
    return _norm_decimal(result), None


SCORING_POLICY = {
    "food.net_content": "STRUCTURAL_ONLY",
    "food.flavor": "CONTEXTUAL_PARENT",
    "food.key_ingredient": "CONTEXTUAL_PARENT",
}
STRUCTURAL_PARENTS = {a for a, p in SCORING_POLICY.items() if p == "STRUCTURAL_ONLY"}


def parent_of(attr_id):
    return PARENT_MAP.get(attr_id)


def children_of(attr_id):
    return {child for child, parent in PARENT_MAP.items() if parent == attr_id}


def scored_attribute_ids(attr_ids):
    out = []
    for aid in attr_ids:
        if aid in STRUCTURAL_PARENTS:
            continue
        out.append(aid)
    return out


def is_applicable(attrs, attr_id, product_type):
    rec = attrs.get(attr_id)
    if rec is None:
        return False
    return product_type in (rec.get("applicability") or [])


def build_adapter_report(bundle, attrs):
    return {
        "entry_count": bundle["entry_count"],
        "source_sha256": bundle["source_sha256"],
        "bundle_sha256": bundle["bundle_sha256"],
        "source_approval_status": bundle["source_approval_status"],
        "adapter_approval_status": bundle["adapter_approval_status"],
        "ontology_approval_gate": bundle["ontology_approval_gate"],
        "formal_evaluation_allowed": bundle["formal_evaluation_allowed"],
        "semantic_constraint_count": len(bundle["semantic_constraints"]),
        "derived_field_notes": [
            "dimension/allowed_units derived from controlled unit table (DEV_DERIVED)",
            "risk_policy UNASSESSED; requirement_level preserved nested, never mapped to risk",
            "not_equivalent_to preserved as bundle semantic_constraints (machine-readable)",
        ],
    }


def main():
    try:
        from contract_validator import validate_record
    except ImportError:
        from e02.src.contract_validator import validate_record
    refn = r"D:/projects/e01/reference_normative.jsonl"
    freeze = r"D:/projects/e01/reference_normative_freeze.json"
    bundle = load_ontology(refn, freeze)
    attrs = adapt_ontology(bundle)
    failures = {}
    for aid, rec in attrs.items():
        codes = validate_record(rec, "ontology")
        if codes:
            failures[aid] = codes
    if failures:
        print("adapted records failing T04 validation:", failures)
        return 1
    report = build_adapter_report(bundle, attrs)
    out_path = r"D:/projects/e02/reports/ontology_adapter_report.json"
    import os
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(report, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    print("adapter report written:", out_path)
    print("statuses: source=%s adapter=%s gate=%s formal=%s" % (
        report["source_approval_status"], report["adapter_approval_status"],
        report["ontology_approval_gate"], report["formal_evaluation_allowed"]))
    print("entries:", report["entry_count"],
          "semantic_constraints:", report["semantic_constraint_count"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
