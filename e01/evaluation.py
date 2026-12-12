"""M01-M08 metric computation with explicit denominators (WP07)."""


def _norm(name):
    return " ".join(str(name or "").strip().lower().split())


def match_attribute(proposal, ref_entry):
    pname = _norm(proposal.get("canonical_name"))
    if pname and pname == _norm(ref_entry.get("canonical_name")):
        return True
    synonyms = [_norm(s) for s in (ref_entry.get("synonyms") or [])]
    if pname in synonyms:
        return True
    alt = [_norm(s) for s in (proposal.get("synonyms") or [])]
    return _norm(ref_entry.get("canonical_name")) in alt


def _metric(numerator, denominator, value=None):
    if denominator == 0:
        return {"value": None, "numerator": numerator,
                "denominator": denominator, "status": "NOT_APPLICABLE"}
    v = (numerator / denominator) if value is None else value
    return {"value": v, "numerator": numerator,
            "denominator": denominator, "status": "OK"}


PARENT_MAP = {
    "food.milk_flavor": "food.flavor",
    "food.milk_ingredient": "food.key_ingredient",
    "food.net_mass": "food.net_content",
    "food.volume": "food.net_content",
    "food.net_count": "food.net_content",
}
CHILDREN_OF = {}
for _child, _parent in PARENT_MAP.items():
    CHILDREN_OF.setdefault(_parent, []).append(_child)


def _scored_attr(entry_id, present_ids):
    if entry_id == "food.net_content":
        return None
    if entry_id in CHILDREN_OF and any(c in present_ids
                                        for c in CHILDREN_OF[entry_id]):
        return None
    return entry_id


def compute_metrics(proposals, ref_o, ref_n, adjudications):
    proposals = proposals or []
    ref_o = ref_o or []
    ref_n = ref_n or []
    adjudications = adjudications or {}

    def adj_of(p):
        return adjudications.get(p.get("proposal_id")) or {}

    adjudicated = [p for p in proposals if p.get("proposal_id") in adjudications]
    unadjudicated = len(proposals) - len(adjudicated)

    m01_num = sum(1 for p in adjudicated if adj_of(p).get("valid"))
    m01 = _metric(m01_num, len(adjudicated))

    types_present = {p.get("product_type") for p in proposals if p.get("product_type")}
    applicable_ref_o = []
    for entry in ref_o:
        cats = set(entry.get("applicable_product_types") or [])
        if not types_present or cats & types_present:
            applicable_ref_o.append(entry)
    present_ids = {e.get("attribute_id") for e in applicable_ref_o}
    den_units = set()
    for entry in applicable_ref_o:
        scored = _scored_attr(entry.get("attribute_id"), present_ids)
        if scored is None:
            continue
        cats = set(entry.get("applicable_product_types") or [])
        types = (cats & types_present) if types_present else cats
        if not types:
            types = {""}
        for t in types:
            den_units.add((t, scored))
    num_units = set()
    for p in adjudicated:
        if not adj_of(p).get("valid"):
            continue
        matched = [e for e in applicable_ref_o if match_attribute(p, e)]
        if not matched:
            continue
        child_hits = [e for e in matched
                      if e.get("attribute_id") in PARENT_MAP]
        scored_entries = child_hits if child_hits else matched
        for e in scored_entries:
            t = p.get("product_type") or ""
            if not t:
                ac = sorted(set(e.get("applicable_product_types") or []))
                t = ac[0] if ac else ""
            num_units.add((t, e.get("attribute_id")))
    m02 = _metric(len(num_units & den_units), len(den_units))

    new_props = [p for p in adjudicated if p.get("governance_action") == "NEW"]
    m03_num = sum(1 for p in new_props if adj_of(p).get("redundant"))
    m03 = _metric(m03_num, len(new_props))

    reuse_props = [p for p in adjudicated if p.get("governance_action") == "REUSE"]
    m04_num = sum(1 for p in reuse_props if adj_of(p).get("valid") is False)
    m04 = _metric(m04_num, len(reuse_props))

    def_key_props = [p for p in adjudicated if "definition_complete" in adj_of(p)]
    m05_num = sum(1 for p in def_key_props if adj_of(p).get("definition_complete"))
    m05 = _metric(m05_num, len(def_key_props))

    ev_key_props = [p for p in adjudicated if "evidence_supported" in adj_of(p)]
    m06_num = sum(1 for p in ev_key_props if adj_of(p).get("evidence_supported"))
    m06 = _metric(m06_num, len(ev_key_props))

    minutes = [float(adj_of(p).get("minutes"))
               for p in adjudicated if adj_of(p).get("minutes") is not None]
    if minutes:
        total = sum(minutes)
        m07 = {"value": total, "numerator": total, "denominator": len(minutes),
               "per_proposal": total / len(minutes), "status": "OK"}
    else:
        m07 = {"value": None, "numerator": 0, "denominator": 0,
               "per_proposal": None, "status": "NOT_APPLICABLE"}

    novel = 0
    for p in adjudicated:
        if not adj_of(p).get("novel_validated"):
            continue
        in_o = any(match_attribute(p, e) for e in ref_o)
        in_n = any(match_attribute(p, e) for e in ref_n)
        if not in_o and not in_n:
            novel += 1
    if adjudicated:
        m08 = {"value": novel, "numerator": novel,
               "denominator": len(adjudicated), "status": "OK"}
    else:
        m08 = {"value": None, "numerator": 0, "denominator": 0,
               "status": "NOT_APPLICABLE"}

    return {
        "M01": m01, "M02": m02, "M03": m03, "M04": m04,
        "M05": m05, "M06": m06, "M07": m07, "M08": m08,
        "unadjudicated": unadjudicated,
    }
