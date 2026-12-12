"""E02-F T21 dependency impact analysis: closure, incremental vs full oracle, channel view."""
try:
    from ontology import DIMENSION_BY_UNIT, STRUCTURAL_PARENTS, children_of, convert, normalize_fact, parent_of, scored_attribute_ids
except ImportError:
    from e02.src.ontology import DIMENSION_BY_UNIT, STRUCTURAL_PARENTS, children_of, convert, normalize_fact, parent_of, scored_attribute_ids


def dependency_closure(attrs, changed_ids, constraints=None):
    closure = set(changed_ids)
    partners = {}
    for c in constraints or []:
        partners.setdefault(c["source_attribute_id"], set()).add(c["target_attribute_id"])
        partners.setdefault(c["target_attribute_id"], set()).add(c["source_attribute_id"])
    queue = list(changed_ids)
    seen = set(changed_ids)
    while queue:
        aid = queue.pop()
        neighbours = set(partners.get(aid, set()))
        parent = parent_of(aid)
        if parent:
            neighbours.add(parent)
        neighbours.update(children_of(aid))
        for nb in neighbours:
            if nb not in seen:
                seen.add(nb)
                closure.add(nb)
                queue.append(nb)
    return sorted(closure)


def _structural_parents(attrs):
    from_records = {
        aid for aid, rec in (attrs or {}).items()
        if ((rec.get("state_policy") or {}).get("scoring_policy") == "STRUCTURAL_ONLY")
    }
    return set(STRUCTURAL_PARENTS) | from_records


def oracle_scored(attrs, facts_by_product):
    """Independent full recomputation (does not call ontology.scored_attribute_ids)."""
    structural = _structural_parents(attrs)
    out = {}
    for pid in sorted(facts_by_product):
        attrs_seen = {f["attribute_id"] for f in facts_by_product[pid]}
        out[pid] = sorted(a for a in attrs_seen if a not in structural)
    return out


def _semantic_tuple(attrs, aid):
    import json as _json
    rec = attrs.get(aid) or {}
    return (aid, rec.get("version"), rec.get("canonical_unit"), rec.get("value_type"),
            rec.get("status"),
            _json.dumps(rec.get("evidence_policy") or rec.get("state_policy") or {}, sort_keys=True))


def oracle_semantic(attrs, facts_by_product):
    """Full semantic recomputation: attribute identity plus version/unit/type/policy per product."""
    scored = oracle_scored(attrs, facts_by_product)
    return {pid: sorted(_semantic_tuple(attrs, aid) for aid in aids)
            for pid, aids in scored.items()}


def migrate_facts(facts_by_product, attrs_before, attrs_after):
    """Independent value-migration path: recompute normalized values under the after-state units."""
    from decimal import Decimal
    migrated = []
    verified = True
    for pid, facts in (facts_by_product or {}).items():
        for f in facts:
            _nf = normalize_fact(f)
            if _nf.get("normalized_value") is None:
                continue
            f = _nf
            aid = f.get("attribute_id")
            ub = f.get("unit") or (attrs_before.get(aid) or {}).get("canonical_unit")
            ua = (attrs_after.get(aid) or {}).get("canonical_unit")
            if not ub or not ua or ub == ua:
                continue
            dim = DIMENSION_BY_UNIT.get(ua) or DIMENSION_BY_UNIT.get(ub)
            if dim is None:
                verified = False
                continue
            conv, err = convert(str(f["normalized_value"]), ub, ua, dim)
            if conv is None:
                verified = False
                continue
            back, _e2 = convert(str(conv), ua, ub, dim)
            if back is None or Decimal(str(back)) != Decimal(str(f["normalized_value"])):
                verified = False
            migrated.append({"product_id": pid, "fact_id": f.get("fact_id"),
                             "attribute_id": aid, "from_value": str(f["normalized_value"]),
                             "from_unit": ub,
                             "to_value": str(conv), "to_unit": ua,
                             "attribute_version_after": (attrs_after.get(aid) or {}).get("version")})
    return migrated, verified


def republish_facts(facts_by_product, attrs_before, attrs_after):
    """Independent publishability path: evidence/state policy changes re-adjudicate fact status."""
    out = []
    changed = set()
    for pid, facts in (facts_by_product or {}).items():
        for f in facts:
            aid = f.get("attribute_id")
            sp_b = (attrs_before.get(aid) or {}).get("state_policy")
            sp_a = (attrs_after.get(aid) or {}).get("state_policy")
            ep_b = (attrs_before.get(aid) or {}).get("evidence_policy")
            ep_a = (attrs_after.get(aid) or {}).get("evidence_policy")
            if sp_b == sp_a and ep_b == ep_a:
                continue
            decision_after = "REVIEW" if (((sp_a or {}).get("publish") == "review_all")
                                          or ((ep_a or {}).get("publish") == "review_all")) else "PUBLISH"
            status_after = f.get("status")
            out.append({"product_id": pid, "fact_id": f.get("fact_id"), "attribute_id": aid,
                        "status_before": f.get("status"), "status_after": status_after,
                        "decision_after": decision_after})
            if decision_after != "PUBLISH":
                changed.add(pid)
    return out, sorted(changed)


def production_scored(facts_by_product):
    out = {}
    for pid in sorted(facts_by_product):
        attr_list = [f["attribute_id"] for f in facts_by_product[pid]]
        out[pid] = sorted(set(scored_attribute_ids(attr_list)))
    return out


def build_channel_view(scored_by_product, facts_by_product):
    view = {}
    for pid in sorted(scored_by_product):
        by_attr = {}
        for f in sorted(facts_by_product.get(pid, []), key=lambda x: str(x.get("fact_id") or "")):
            if f.get("_decision") not in (None, "PUBLISH"):
                continue
            by_attr.setdefault(f["attribute_id"], f.get("normalized_value"))
        view[pid] = {aid: by_attr.get(aid) for aid in scored_by_product[pid] if aid in by_attr}
    return view


def analyze_impact(attrs_before, attrs_after, products, facts_by_product, constraints=None):
    all_ids = set(attrs_before) | set(attrs_after)
    changed = sorted(aid for aid in all_ids if attrs_before.get(aid) != attrs_after.get(aid))
    closure = dependency_closure(attrs_after, changed, constraints)
    changed_set = set(changed)
    affected = []
    for product in products:
        pid = product["product_id"]
        ptype = product.get("product_type")
        fact_attrs = {f["attribute_id"] for f in facts_by_product.get(pid, [])}
        hit = False
        for aid in closure:
            before_app = aid in attrs_before and ptype in (attrs_before[aid].get("applicability") or [])
            after_app = aid in attrs_after and ptype in (attrs_after[aid].get("applicability") or [])
            if before_app != after_app:
                hit = True
                break
        if not hit and fact_attrs & changed_set:
            hit = True
        if hit:
            affected.append(pid)
    oracle = oracle_scored(attrs_after, facts_by_product)
    previous = oracle_scored(attrs_before, facts_by_product)
    incremental = dict(previous)
    prod_after = production_scored(facts_by_product)
    for pid in affected:
        incremental[pid] = prod_after.get(pid, [])
    sem_after = oracle_semantic(attrs_after, facts_by_product)
    sem_before = oracle_semantic(attrs_before, facts_by_product)
    sem_incremental = dict(sem_before)
    for pid in affected:
        sem_incremental[pid] = sem_after.get(pid, [])
    semantic_changed = sorted(
        pid for pid in set(sem_before) | set(sem_after)
        if sem_before.get(pid) != sem_after.get(pid))
    migrated, migration_verified = migrate_facts(facts_by_product, attrs_before, attrs_after)
    republished, publishability_changed = republish_facts(facts_by_product, attrs_before, attrs_after)
    channel_before = build_channel_view(previous, facts_by_product)
    _mig_by_fact = {(m["product_id"], m["fact_id"]): m for m in migrated}
    _repub_by_fact = {(r["product_id"], r["fact_id"]): r for r in republished}
    facts_after_view = {}
    for _pid, _fl in (facts_by_product or {}).items():
        _view = []
        for _f in _fl:
            _g = dict(_f)
            _m = _mig_by_fact.get((_pid, _f.get("fact_id")))
            if _m:
                _g["normalized_value"] = _m["to_value"]
                _g["unit"] = _m["to_unit"]
                _g["attribute_version"] = _m.get("attribute_version_after")
                if isinstance(_g.get("value"), dict) and _g["value"].get("type") == "DECIMAL":
                    _g["value"] = dict(_g["value"], decimal=_m["to_value"])
            _r = _repub_by_fact.get((_pid, _f.get("fact_id")))
            if _r:
                _g["_decision"] = _r.get("decision_after", "PUBLISH")
            _view.append(_g)
        facts_after_view[_pid] = _view
    channel_after = build_channel_view(oracle, facts_after_view)
    channel_after_detailed = {}
    for _pid, _fl in facts_after_view.items():
        _det = {}
        for _f in _fl:
            if _f.get("_decision") not in (None, "PUBLISH"):
                continue
            _det.setdefault(_f["attribute_id"], []).append({
                "subject_id": _f.get("subject_id"), "basis": _f.get("basis"),
                "value": _f.get("normalized_value"), "unit": _f.get("unit"),
                "attribute_version": _f.get("attribute_version"),
                "decision": _f.get("_decision") or "PUBLISH"})
        channel_after_detailed[_pid] = _det
    channel_changed = sorted(
        pid for pid in set(channel_before) | set(channel_after)
        if channel_before.get(pid) != channel_after.get(pid))
    return {
        "changed_attrs": changed,
        "closure": closure,
        "affected_product_ids": sorted(affected),
        "oracle_scored": oracle,
        "incremental_scored": incremental,
        "incremental_equals_full": incremental == oracle,
        "semantic_oracle": sem_after,
        "semantic_incremental": sem_incremental,
        "semantic_equals_full": sem_incremental == sem_after,
        "semantic_metadata_impact_coverage": sem_incremental == sem_after,
        "migrated_facts": migrated,
        "migration_verified": migration_verified,
        "republished_facts": republished,
        "publishability_changed_products": publishability_changed,
        "semantic_changed_products": semantic_changed,
        "channel_changed_products": channel_changed,
        "channel_before": channel_before,
        "channel_after": channel_after,
        "channel_after_detailed": channel_after_detailed,
        "change_evidence": {
            "changed_attrs": changed,
            "affected_product_count": len(affected),
        },
    }
