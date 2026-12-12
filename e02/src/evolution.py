"""E02-F T20 knowledge change proposals: matching, L0/L1/L2 approval, CAS apply, rollback."""
import copy
import hashlib
import json
import re

KINDS = ("ADD_ATTRIBUTE", "MODIFY_ATTRIBUTE", "RETIRE_ATTRIBUTE")
RISK_LEVELS = ("L0", "L1", "L2")
_SHA_RE = re.compile(r"[0-9a-f]{64}\Z")


def attrs_sha256(attrs):
    payload = json.dumps(attrs, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _tokens(text):
    return {t for t in re.findall(r"[a-z0-9]+", str(text or "").lower()) if len(t) > 1}


def match_decision(entries, candidate):
    cand_id = candidate.get("attribute_id")
    if cand_id and cand_id in entries:
        return {"decision": "DUPLICATE_CANDIDATE", "matched_attribute_id": cand_id, "score": 1.0}
    cand_phrases = {str(candidate.get("name") or "").strip().lower()}
    cand_phrases.update(str(s).strip().lower() for s in candidate.get("synonyms") or [])
    cand_phrases.discard("")
    for aid in sorted(entries):
        entry = entries[aid]
        entry_phrases = {str(entry.get("canonical_name") or "").strip().lower()}
        entry_phrases.update(str(s).strip().lower() for s in entry.get("synonyms") or [])
        if cand_phrases & entry_phrases:
            return {"decision": "DUPLICATE_CANDIDATE", "matched_attribute_id": aid, "score": 1.0}
    cand_tokens = (_tokens(candidate.get("name")) | _tokens(candidate.get("definition"))
                   | set().union(*[_tokens(s) for s in candidate.get("synonyms") or []]))
    best_id = None
    best_score = 0.0
    for aid in sorted(entries):
        entry = entries[aid]
        entry_tokens = (_tokens(entry.get("canonical_name")) | _tokens(entry.get("definition"))
                        | set().union(*[_tokens(s) for s in entry.get("synonyms") or []]))
        union = cand_tokens | entry_tokens
        score = len(cand_tokens & entry_tokens) / len(union) if union else 0.0
        if score > best_score:
            best_score = score
            best_id = aid
    if best_id is not None and best_score >= 0.8:
        return {"decision": "DUPLICATE_CANDIDATE", "matched_attribute_id": best_id, "score": best_score}
    return {"decision": "NEW_CONCEPT", "matched_attribute_id": None, "score": best_score}


def _proposal_hash(prop):
    body = {k: prop.get(k) for k in ("proposal_id", "kind", "payload", "based_on_sha",
                                     "proposer", "risk_level", "rollback_ref", "evidence_refs")}
    payload = json.dumps(body, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _approval_record_hash(record):
    body = {k: record.get(k) for k in ("proposal_id", "proposal_hash", "approved_by", "approval_sha")}
    payload = json.dumps(body, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _validate_attrs_contract(attrs):
    for aid, rec in attrs.items():
        if rec.get("attribute_id") != aid:
            return "KEY_ID_MISMATCH"
        for f in ("attribute_id", "definition", "version"):
            if not rec.get(f):
                return "MISSING_FIELD:" + f
    for aid in attrs:
        seen = set()
        cur = aid
        while cur in attrs and cur not in seen:
            seen.add(cur)
            nxt = None
            for rel in attrs[cur].get("relations") or []:
                if isinstance(rel, dict) and rel.get("relation") in ("IS_A", "PART_OF", "PARENT"):
                    nxt = rel.get("target_attribute_id")
                    break
            cur = nxt
        if cur in seen:
            return "RELATION_CYCLE"
    return None


def create_proposal(proposal_id, kind, payload, based_on_sha, proposer,
                    risk_level, rollback_ref=None, evidence_refs=None):
    if kind not in KINDS:
        raise ValueError("unknown proposal kind: %s" % kind)
    if risk_level not in RISK_LEVELS:
        raise ValueError("unknown risk level: %s" % risk_level)
    if not str(proposer or "").strip():
        raise ValueError("proposer required")
    if not _SHA_RE.match(str(based_on_sha or "")):
        raise ValueError("based_on_sha must be 64 hex chars")
    prop = {
        "proposal_id": proposal_id,
        "kind": kind,
        "payload": copy.deepcopy(payload),
        "based_on_sha": based_on_sha,
        "proposer": proposer,
        "risk_level": risk_level,
        "rollback_ref": rollback_ref,
        "evidence_refs": list(evidence_refs or []),
        "status": "PROPOSED",
        "approved_by": None,
        "approval_sha": None,
        "applied_sha": None,
        "preimage_sha": None,
    }
    prop["proposal_hash"] = _proposal_hash(prop)
    return prop


def approve_proposal(proposal, approver, expected_sha):
    prop = copy.deepcopy(proposal)

    def fail(reason):
        return {"ok": False, "reason": reason, "proposal": prop}

    if expected_sha != prop.get("based_on_sha"):
        return fail("CAS_MISMATCH")
    if not str(approver or "").strip():
        return fail("APPROVER_REQUIRED")
    if approver == prop.get("proposer"):
        return fail("SELF_APPROVAL_BLOCKED")
    if prop.get("status") != "PROPOSED":
        return fail("INVALID_STATE")
    if prop.get("risk_level") == "L2" and not prop.get("rollback_ref"):
        return fail("L2_ROLLBACK_PLAN_REQUIRED")
    if prop.get("proposal_hash") is not None and prop.get("proposal_hash") != _proposal_hash(prop):
        return fail("PROPOSAL_HASH_MISMATCH")
    prop["status"] = "APPROVED"
    prop["approved_by"] = approver
    prop["approval_sha"] = expected_sha
    prop["approved_proposal_hash"] = _proposal_hash(prop)
    _record = {"proposal_id": prop.get("proposal_id"),
               "proposal_hash": prop["approved_proposal_hash"],
               "approved_by": approver, "approval_sha": expected_sha}
    _record["record_hash"] = _approval_record_hash(_record)
    prop["approval_record"] = _record
    return {"ok": True, "reason": None, "proposal": prop, "approval_record": _record}


def apply_proposal(attrs, proposal, current_sha):
    if proposal.get("status") != "APPROVED":
        return {"ok": False, "reason": "NOT_APPROVED"}
    actual_sha = attrs_sha256(attrs)
    if actual_sha != proposal.get("based_on_sha") or current_sha != actual_sha:
        return {"ok": False, "reason": "CAS_MISMATCH"}
    _approved_hash = proposal.get("approved_proposal_hash")
    if not _approved_hash:
        return {"ok": False, "reason": "PROPOSAL_HASH_MISSING"}
    if _approved_hash != _proposal_hash(proposal):
        return {"ok": False, "reason": "PROPOSAL_HASH_MISMATCH"}
    _rec = proposal.get("approval_record")
    if not _rec:
        return {"ok": False, "reason": "APPROVAL_RECORD_REQUIRED"}
    if (_rec.get("proposal_hash") != _approved_hash
            or _rec.get("proposal_id") != proposal.get("proposal_id")
            or _rec.get("record_hash") != _approval_record_hash(_rec)):
        return {"ok": False, "reason": "APPROVAL_RECORD_MISMATCH"}
    new_attrs = copy.deepcopy(attrs)
    kind = proposal.get("kind")
    payload = proposal.get("payload") or {}
    if kind == "ADD_ATTRIBUTE":
        rec = copy.deepcopy(payload)
        aid = rec.get("attribute_id")
        if aid in new_attrs:
            return {"ok": False, "reason": "CONFLICT_ID_EXISTS"}
        new_attrs[aid] = rec
    elif kind == "MODIFY_ATTRIBUTE":
        aid = payload.get("attribute_id")
        if aid not in new_attrs:
            return {"ok": False, "reason": "TARGET_MISSING"}
        if not payload.get("new_version"):
            return {"ok": False, "reason": "VERSION_REQUIRED"}
        if payload["new_version"] == new_attrs[aid].get("version"):
            return {"ok": False, "reason": "VERSION_POLICY_VIOLATION"}
        for field, value in (payload.get("changes") or {}).items():
            new_attrs[aid][field] = copy.deepcopy(value)
        new_attrs[aid]["version"] = payload["new_version"]
    elif kind == "RETIRE_ATTRIBUTE":
        aid = payload.get("attribute_id")
        if aid not in new_attrs:
            return {"ok": False, "reason": "TARGET_MISSING"}
        if not payload.get("new_version"):
            return {"ok": False, "reason": "VERSION_REQUIRED"}
        if payload["new_version"] == new_attrs[aid].get("version"):
            return {"ok": False, "reason": "VERSION_POLICY_VIOLATION"}
        new_attrs[aid]["status"] = "RETIRED"
        new_attrs[aid]["version"] = payload["new_version"]
    else:
        return {"ok": False, "reason": "UNKNOWN_KIND"}
    _contract_err = _validate_attrs_contract(new_attrs)
    if _contract_err:
        return {"ok": False, "reason": "CONTRACT_VIOLATION", "detail": _contract_err}
    applied = copy.deepcopy(proposal)
    applied["status"] = "APPLIED"
    applied["applied_sha"] = attrs_sha256(new_attrs)
    applied["preimage_sha"] = current_sha
    applied["_rollback_attrs"] = copy.deepcopy(attrs)
    return {"ok": True, "reason": None, "attrs": new_attrs, "proposal": applied}


def rollback_proposal(proposal, approver, current_attrs=None):
    prop = copy.deepcopy(proposal)
    if not str(approver or "").strip():
        return {"ok": False, "reason": "APPROVER_REQUIRED", "proposal": prop}
    if prop.get("status") != "APPLIED":
        return {"ok": False, "reason": "INVALID_STATE", "proposal": prop}
    if current_attrs is None:
        return {"ok": False, "reason": "CURRENT_STATE_REQUIRED", "proposal": prop}
    if attrs_sha256(current_attrs) != prop.get("applied_sha"):
        return {"ok": False, "reason": "ROLLBACK_STALE_STATE", "proposal": prop}
    if "_rollback_attrs" in prop and attrs_sha256(prop["_rollback_attrs"]) != prop.get("preimage_sha"):
        return {"ok": False, "reason": "ROLLBACK_SNAPSHOT_TAMPERED", "proposal": prop}
    if "_rollback_attrs" not in prop:
        return {"ok": False, "reason": "ROLLBACK_SNAPSHOT_MISSING", "proposal": prop}
    restored = copy.deepcopy(prop["_rollback_attrs"])
    prop["status"] = "ROLLED_BACK"
    prop["rolled_back_by"] = approver
    return {"ok": True, "reason": None, "attrs": restored, "proposal": prop}
