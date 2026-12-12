"""E02-F T04 record-level contract validator (DEV draft e02-draft-0.1)."""
import re
from decimal import Decimal, InvalidOperation

SCHEMA_VERSION = "e02-draft-0.1"
DECIMAL_RE = re.compile(r"-?(0|[1-9][0-9]*)(\.[0-9]+)?\Z")
SHA_RE = re.compile(r"[0-9a-f]{64}\Z")

REQUIRED = {
    "source_record": ["source_id", "product_id", "source_field", "raw_text", "sha256",
                      "snapshot_id", "language", "origin_group"],
    "product": ["product_id", "family_id", "product_type", "type_policy_version",
                "variants", "source_ids"],
    "subject": ["subject_id", "product_id", "subject_kind", "quantity",
                "count_unit", "identity_evidence_ids"],
    "ontology": ["attribute_id", "version", "definition", "value_type", "dimension",
                 "allowed_units", "canonical_unit", "basis_policy", "state_policy",
                 "subject_policy", "applicability", "relations", "evidence_policy",
                 "risk_policy", "status", "provenance", "approval_ref"],
    "evidence": ["evidence_id", "source_id", "source_sha256", "start", "end",
                 "quote", "context_refs", "discovery_method", "source_group"],
    "candidate_fact": ["fact_id", "product_id", "subject_id", "subject_kind",
                       "attribute_id", "attribute_version", "raw_value",
                       "normalized_value", "unit", "basis", "product_state",
                       "qualifier", "assertion_kind", "evidence_ids",
                       "derivation_ref", "source_assertor", "valid_time",
                       "status", "unknown_reasons", "evidence_links"],
}
COMMON_REQUIRED = ["schema_version", "created_version", "recorded_time", "source_ref"]
ENUMS = {
    "subject_kind": {"PRODUCT", "VARIANT", "PACKAGE", "INGREDIENT"},
    "status": {"ASSERTED", "PARTIAL", "UNKNOWN"},
    "assertion_kind": {"SOURCE", "COMPUTED"},
    "relation": {"SUPPORTS", "CONTRADICTS", "INSUFFICIENT"},
    "basis_kind": {"PER_PACKAGE", "PER_100G_OR_100ML", "PER_SERVING", "TOTAL"},
    "qualifier": {"EXACT", "APPROXIMATE", "RANGE", "LESS_THAN", "GREATER_THAN"},
    "ontology_relation": {"EQUIVALENT", "IS_A", "COMPONENT_OF", "DECLARATION_OF", "DERIVABLE_FROM", "SUPERSEDES"},
}
OPTIONAL = {
    "source_record": {"source_uri"},
    "subject": {"parent_id"},
    "candidate_fact": {"value", "candidate_id", "semantic_fact_key", "duplicate_candidate_ids"},
}


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def check_decimal(value):
    if isinstance(value, bool) or not isinstance(value, str):
        return "E_DECIMAL"
    if not DECIMAL_RE.match(value):
        return "E_DECIMAL"
    try:
        d = Decimal(value)
    except InvalidOperation:
        return "E_DECIMAL"
    return None if d.is_finite() else "E_DECIMAL"


def validate_record(record, kind):
    if not isinstance(record, dict):
        return ["E_TYPE"]
    if kind not in REQUIRED:
        return ["E_KIND"]
    errors = []
    if record.get("schema_version") != SCHEMA_VERSION:
        errors.append("E_SCHEMA_VERSION")
    for field in COMMON_REQUIRED + REQUIRED[kind]:
        if field not in record:
            errors.append("E_MISSING_FIELD")
    allowed = set(COMMON_REQUIRED) | set(REQUIRED[kind]) | OPTIONAL.get(kind, set())
    if set(record) - allowed:
        errors.append("E_TYPE")
    if kind == "source_record":
        sha = record.get("sha256")
        if not (isinstance(sha, str) and SHA_RE.match(sha)):
            errors.append("E_SHA_FORMAT")
    if kind == "evidence":
        start, end, quote = record.get("start"), record.get("end"), record.get("quote")
        span_ok = _is_int(start) and _is_int(end) and start >= 0 and (end - start) > 0
        if not span_ok:
            errors.append("E_SPAN")
        if not isinstance(quote, str):
            errors.append("E_TYPE")
        elif len(quote) != end - start:
            errors.append("E_QUOTE_LEN")
        sha = record.get("source_sha256")
        if not (isinstance(sha, str) and SHA_RE.match(sha)):
            errors.append("E_SHA_FORMAT")
    if kind == "subject":
        if record.get("subject_kind") not in ENUMS["subject_kind"]:
            errors.append("E_ENUM")
        q = record.get("quantity")
        if q is not None and not (_is_int(q) and q > 0):
            errors.append("E_CONDITIONAL")
    if kind == "ontology":
        rels = record.get("relations")
        if not isinstance(rels, list):
            errors.append("E_TYPE")
        else:
            for rel in rels:
                if not isinstance(rel, dict) or rel.get("relation") not in ENUMS["ontology_relation"] or not rel.get("target_attribute_id") or not rel.get("target_version"):
                    errors.append("E_ENUM")
    if kind == "candidate_fact":
        status = record.get("status")
        if status not in ENUMS["status"]:
            errors.append("E_ENUM")
        if record.get("subject_kind") not in ENUMS["subject_kind"]:
            errors.append("E_ENUM")
        if record.get("assertion_kind") not in ENUMS["assertion_kind"]:
            errors.append("E_ENUM")
        nv = record.get("normalized_value", None)
        if nv is not None:
            derr = check_decimal(nv)
            if derr:
                errors.append(derr)
        typed_complete = False
        val = record.get("value")
        if val is not None:
            if not isinstance(val, dict) or "type" not in val:
                errors.append("E_TYPE")
            else:
                t = val.get("type")
                if t == "DECIMAL":
                    derr = check_decimal(val.get("decimal"))
                    if derr:
                        errors.append(derr)
                    else:
                        typed_complete = True
                        if nv is not None and Decimal(str(nv)) != Decimal(str(val.get("decimal"))):
                            errors.append("E_CONDITIONAL")
                elif t == "ENUM":
                    if isinstance(val.get("canonical_id"), str) and val.get("canonical_id"):
                        typed_complete = True
                    else:
                        errors.append("E_CONDITIONAL")
                elif t == "BOOLEAN":
                    if isinstance(val.get("value"), bool):
                        typed_complete = True
                    else:
                        errors.append("E_CONDITIONAL")
                elif t == "TEXT":
                    if isinstance(val.get("text"), str) and val.get("text"):
                        typed_complete = True
                    else:
                        errors.append("E_CONDITIONAL")
                elif t == "ENTITY_REF":
                    if val.get("entity_id") and val.get("entity_type"):
                        typed_complete = True
                    else:
                        errors.append("E_CONDITIONAL")
                elif t == "RANGE":
                    lo_err = check_decimal(val.get("lower"))
                    hi_err = check_decimal(val.get("upper"))
                    if lo_err or hi_err:
                        errors.append("E_DECIMAL")
                    elif Decimal(str(val.get("upper"))) >= Decimal(str(val.get("lower"))):
                        typed_complete = True
                    else:
                        errors.append("E_CONDITIONAL")
                elif t == "SET":
                    vals = val.get("values")
                    if isinstance(vals, list) and vals and all(isinstance(x, str) and x for x in vals):
                        typed_complete = True
                    else:
                        errors.append("E_CONDITIONAL")
                else:
                    errors.append("E_ENUM")
        ev_raw = record.get("evidence_ids")
        if not isinstance(ev_raw, list):
            errors.append("E_TYPE")
            ev_ids = []
        else:
            ev_ids = ev_raw
        reasons_raw = record.get("unknown_reasons")
        if not isinstance(reasons_raw, list):
            errors.append("E_TYPE")
            reasons = []
        else:
            reasons = reasons_raw
        for sf in ("fact_id", "product_id", "subject_id", "attribute_id", "attribute_version", "source_assertor"):
            if sf in record and not isinstance(record.get(sf), str):
                errors.append("E_TYPE")
                break
        if status == "ASSERTED":
            if not ev_ids:
                errors.append("E_EVIDENCE_IDS")
            if nv is None and not typed_complete:
                errors.append("E_CONDITIONAL")
        if status == "PARTIAL":
            if not ev_ids:
                errors.append("E_EVIDENCE_IDS")
            if not reasons:
                errors.append("E_NULL_WITHOUT_REASON")
        if status == "UNKNOWN":
            if not reasons:
                errors.append("E_NULL_WITHOUT_REASON")
        if record.get("assertion_kind") == "COMPUTED":
            if not record.get("derivation_ref"):
                errors.append("E_CONDITIONAL")
            if not ev_ids:
                errors.append("E_EVIDENCE_IDS")
        qualifier = record.get("qualifier")
        if qualifier not in ENUMS["qualifier"]:
            errors.append("E_ENUM")
        basis_raw = record.get("basis")
        basis_missing_ok = status in ("PARTIAL", "UNKNOWN") and bool(reasons)
        if basis_raw is None:
            if not basis_missing_ok:
                errors.append("E_CONDITIONAL")
        elif not isinstance(basis_raw, dict):
            errors.append("E_TYPE")
        else:
            basis = basis_raw
            if basis.get("kind") not in ENUMS["basis_kind"]:
                errors.append("E_ENUM")
            if "quantity" not in basis or "unit" not in basis:
                errors.append("E_CONDITIONAL")
            else:
                bq = basis.get("quantity")
                if bq is None:
                    if not basis_missing_ok:
                        errors.append("E_CONDITIONAL")
                elif check_decimal(bq):
                    errors.append("E_DECIMAL")
                if not isinstance(basis.get("unit"), str) or not basis.get("unit"):
                    errors.append("E_CONDITIONAL")
            if qualifier == "RANGE":
                if check_decimal(basis.get("lower")) or check_decimal(basis.get("upper")):
                    errors.append("E_CONDITIONAL")
            if qualifier in ("LESS_THAN", "GREATER_THAN"):
                if check_decimal(basis.get("threshold")):
                    errors.append("E_CONDITIONAL")
        links_raw = record.get("evidence_links")
        if not isinstance(links_raw, list):
            errors.append("E_TYPE")
            links = []
        else:
            links = links_raw
        link_ids = []
        for link in links:
            if not isinstance(link, dict) or link.get("relation") not in ENUMS["relation"]:
                errors.append("E_ENUM")
            elif link.get("evidence_id"):
                link_ids.append(link.get("evidence_id"))
        if set(link_ids) != set(ev_ids):
            errors.append("E_EVIDENCE_IDS")
    return errors


def validate_batch(records, kind, graph_checker=None):
    errors = []
    for i, record in enumerate(records):
        codes = validate_record(record, kind)
        if codes:
            errors.append({"index": i, "codes": codes})
    record_state = "FAIL" if errors else "PASS"
    if graph_checker is None:
        ref_state = "NOT_CHECKED"
        graph_state = "NOT_CHECKED"
        not_checked = ["reference_existence", "graph_validation"]
    else:
        result = graph_checker(records)
        if isinstance(result, dict):
            ref_codes = result.get("reference_existence") or []
            graph_codes = result.get("graph_validation") or []
        elif isinstance(result, list):
            ref_codes = result
            graph_codes = result
        else:
            ref_codes = [] if result else ["E_GRAPH"]
            graph_codes = ref_codes
        ref_state = "FAIL" if ref_codes else "PASS"
        graph_state = "FAIL" if graph_codes else "PASS"
        not_checked = []
        combined = list(dict.fromkeys(list(ref_codes) + list(graph_codes)))
        if combined:
            errors.append({"index": None, "codes": combined})
    return {"errors": errors, "not_checked": not_checked, "total": len(records),
            "record_validation": record_state,
            "reference_existence": ref_state,
            "graph_validation": graph_state}
