"""REF-F formal scorer entry (NF12): structured gold only, no span guessing.

Gold rows must carry the full structured contract (subject, value+unit,
basis, qualifier, assertion_kind, attribute_version). REF-O style rows
(source_span only) are rejected at load instead of being silently coerced.
Scoring itself delegates to the shared matcher, which is strict whenever
the gold fields are present.
"""
try:
    from evaluate import evaluate_facts
    from ontology import normalize_fact
except ImportError:
    from e02.src.evaluate import evaluate_facts
    from e02.src.ontology import normalize_fact

REQUIRED_GOLD_FIELDS = ("product_id", "subject_id", "attribute_id", "basis",
                        "qualifier", "assertion_kind", "attribute_version")


def _validate_gold_row(row, idx):
    missing = [f for f in REQUIRED_GOLD_FIELDS if row.get(f) in (None, "")]
    if missing:
        raise ValueError("REF-F gold row %d missing structured fields: %s" % (idx, missing))
    nf = normalize_fact(row)
    if nf.get("_value_conflict"):
        raise ValueError("REF-F gold row %d has contradictory typed/legacy values" % idx)
    if nf.get("normalized_value") is None:
        val = row.get("value") if isinstance(row.get("value"), dict) else {}
        if not (val.get("canonical_id") or val.get("entity_id") or val.get("text")):
            raise ValueError("REF-F gold row %d has no value" % idx)
    elif not row.get("unit") and not (isinstance(row.get("value"), dict)
                                      and row["value"].get("type") in ("ENUM", "ENTITY_REF", "TEXT")):
        raise ValueError("REF-F gold row %d numeric value without unit" % idx)
    return row


def evaluate_facts_ref_f(pred, gold, attrs):
    gold = [_validate_gold_row(r, i) for i, r in enumerate(gold)]
    return evaluate_facts(pred, gold, attrs)
