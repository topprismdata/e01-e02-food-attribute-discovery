"""REF-N / REF-O schema validation and freeze hashing (WP04, extended in WP06)."""
import hashlib
import json

REQUIRED_FIELDS = [
    "attribute_id",
    "canonical_name",
    "definition",
    "data_type",
    "unit",
    "measurement_basis",
    "applicable_product_types",
    "synonyms",
    "not_equivalent_to",
    "requirement_level",
    "reference_source",
    "reference_version",
]
NUMERIC_MARKERS = ("decimal", "integer", "number", "float", "double")


def _load_rows(path):
    rows = []
    errors = []
    with open(path, encoding="utf-8") as fh:
        for i, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception as exc:
                errors.append(f"line {i}: invalid json: {exc}")
    return rows, errors


def validate_reference(path, kind="normative", cohort_ids=None):
    rows, errors = _load_rows(path)
    seen = {}
    for idx, row in enumerate(rows):
        rid = row.get("attribute_id") or f"row{idx}"
        for f in REQUIRED_FIELDS:
            if f not in row:
                errors.append(f"{rid}: missing field {f}")
        if rid in seen:
            errors.append(f"duplicate attribute_id: {rid}")
        seen[rid] = row
        dt = str(row.get("data_type") or "").lower()
        if any(m in dt for m in NUMERIC_MARKERS):
            if not str(row.get("unit") or "").strip():
                errors.append(f"{rid}: numeric type requires unit")
            if not str(row.get("measurement_basis") or "").strip():
                errors.append(f"{rid}: numeric type requires measurement_basis")
    for rid, row in seen.items():
        for other in row.get("not_equivalent_to") or []:
            if other not in seen and kind != "observable":
                errors.append(f"{rid}: not_equivalent_to unknown {other}")
            elif other in seen and rid not in (seen[other].get("not_equivalent_to") or []):
                errors.append(f"not_equivalent_to asymmetric: {rid} -> {other}")
    if kind == "observable":
        if cohort_ids is None:
            errors.append("observable validation requires cohort_ids")
        for rid, row in seen.items():
            ev = row.get("evidence_product_ids") or []
            spans = row.get("observed_spans") or []
            if not ev:
                errors.append(f"{rid}: missing evidence_product_ids")
            if cohort_ids is not None:
                for pid in ev:
                    if pid not in cohort_ids:
                        errors.append(f"{rid}: evidence outside cohort: {pid}")
            if not spans:
                errors.append(f"{rid}: missing observed_spans span")
    return errors


def freeze_reference(path):
    h = hashlib.sha256()
    entries = 0
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                entries += 1
    return {"path": path, "entries": entries, "sha256": h.hexdigest()}
