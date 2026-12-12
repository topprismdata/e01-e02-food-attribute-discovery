"""Gated attribute-discovery runner (WP07). Execution requires G1 pass + B10b freeze."""
import json

GOVERNANCE_ACTIONS = {"REUSE", "NEW", "PENDING_REVIEW"}


def assert_g1_passed(stats):
    if not stats or not stats.get("passed"):
        raise RuntimeError("G1 not passed: discovery runner refused")


def _parse_raw(raw):
    if isinstance(raw, str):
        return json.loads(raw)
    return raw


def run_discovery(products, b10b, llm_fn, g1_stats):
    assert_g1_passed(g1_stats)
    if not b10b or not all((b10b.get(k) or b10b.get(k) == 0)
                            for k in ("model", "prompt_version")):
        raise RuntimeError("B10b not frozen: model/prompt_version required")
    proposals = []
    failures = []
    for prod in products or []:
        pid = prod.get("product_id") or ""
        try:
            parsed = _parse_raw(llm_fn(prod, b10b))
            items = parsed.get("proposals") if isinstance(parsed, dict) else parsed
            if not isinstance(items, list):
                raise ValueError("discovery output has no proposals list")
            for it in items:
                if not isinstance(it, dict) or not it.get("canonical_name"):
                    raise ValueError("proposal missing canonical_name")
                gov = it.get("governance_action") or "PENDING_REVIEW"
                if gov not in GOVERNANCE_ACTIONS:
                    raise ValueError(f"bad governance_action: {gov}")
                rec = dict(it)
                rec["product_id"] = pid
                rec["governance_action"] = gov
                proposals.append(rec)
        except Exception as exc:
            failures.append({"product_id": pid, "error": str(exc)[:200]})
    return {"proposals": proposals, "failures": failures}
