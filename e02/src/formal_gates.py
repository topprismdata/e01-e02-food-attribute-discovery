"""Protocol §5 formal decision gates (joint intersection, conservative bounds).

Three-valued decisions: PASS / FAIL / NOT_EVALUABLE.
- Quality and non-inferiority gates consume one-sided conservative bounds,
  never point estimates.
- The two primary superiority tests use one-sided Bonferroni alpha=0.025
  lower bounds that must be > 0, plus the substantive point targets.
- Overall decision = joint intersection: any FAIL -> FAIL; otherwise any
  NOT_EVALUABLE -> NOT_EVALUABLE; otherwise PASS.
- C risk = 0 (or zero denominator / missing) makes relative risk reduction
  NOT_EVALUABLE (NA): never claimed as 50% improvement, and not a FAIL.
- all_pass is True only when decision == PASS.
"""

DEFAULTS = {
    "f1_target": 0.05,
    "relative_risk_reduction_target": 0.50,
    "d_precision_threshold": 0.95,
    "d_risk_threshold": 0.02,
    "d_recall_loss_margin": 0.03,
}


def _gate(status, reason="PASS", **extra):
    out = {"status": status, "pass": status == "PASS", "reason": reason}
    out.update(extra)
    return out


def evaluate_formal_gates(
    cb_f1_point,
    cb_f1_lower_025,
    c_minus_d_risk_point,
    c_minus_d_risk_lower_025,
    c_risk,
    d_risk,
    d_precision_lower_95,
    d_risk_upper_95,
    d_recall_diff_lower_95,
    **overrides
):
    """Evaluate the joint formal gate set.

    Primary superiority tests use one-sided Bonferroni alpha=0.025 lower bounds
    (must be > 0): C-B F1 difference and C-D unsafe release rate improvement.
    Substantive point targets: C-B F1 >= +5pp; relative risk reduction >= 50%
    (C risk > 0 required; zero C risk is NOT_EVALUABLE). Absolute quality and
    non-inferiority gates use one-sided 95% conservative bounds:
    D precision lower >= 95%, D unsafe-release upper <= 2%,
    D-C recall difference lower >= -3pp.
    """
    th = dict(DEFAULTS)
    th.update(overrides)

    if cb_f1_point is None or cb_f1_lower_025 is None:
        cb_gate = _gate("NOT_EVALUABLE", "NA")
    elif cb_f1_point < th["f1_target"]:
        cb_gate = _gate("FAIL", "POINT_TARGET_NOT_MET",
                        point=cb_f1_point, lower=cb_f1_lower_025)
    elif cb_f1_lower_025 <= 0:
        cb_gate = _gate("FAIL", "LOWER_BOUND_NOT_POSITIVE",
                        point=cb_f1_point, lower=cb_f1_lower_025)
    else:
        cb_gate = _gate("PASS", "PASS", point=cb_f1_point,
                        lower=cb_f1_lower_025)

    if c_minus_d_risk_point is None or c_minus_d_risk_lower_025 is None:
        risk_gate = _gate("NOT_EVALUABLE", "NA")
    elif c_minus_d_risk_lower_025 <= 0:
        risk_gate = _gate("FAIL", "LOWER_BOUND_NOT_POSITIVE",
                          point=c_minus_d_risk_point,
                          lower=c_minus_d_risk_lower_025)
    else:
        risk_gate = _gate("PASS", "PASS", point=c_minus_d_risk_point,
                          lower=c_minus_d_risk_lower_025)

    if c_risk is None or d_risk is None or c_risk <= 0:
        rel = None
        rel_gate = _gate("NOT_EVALUABLE", "UNDECIDABLE_RELATIVE_RISK",
                         relative_reduction=None)
    else:
        rel = (c_risk - d_risk) / c_risk
        if rel >= th["relative_risk_reduction_target"]:
            rel_gate = _gate("PASS", "PASS", relative_reduction=rel)
        else:
            rel_gate = _gate("FAIL", "RELATIVE_RISK_TARGET_NOT_MET",
                             relative_reduction=rel)

    if d_precision_lower_95 is None:
        prec_gate = _gate("NOT_EVALUABLE", "NA")
    elif d_precision_lower_95 >= th["d_precision_threshold"]:
        prec_gate = _gate("PASS", "PASS", lower=d_precision_lower_95)
    else:
        prec_gate = _gate("FAIL", "BELOW_THRESHOLD", lower=d_precision_lower_95)

    if d_risk_upper_95 is None:
        drisk_gate = _gate("NOT_EVALUABLE", "NA")
    elif d_risk_upper_95 <= th["d_risk_threshold"]:
        drisk_gate = _gate("PASS", "PASS", upper=d_risk_upper_95)
    else:
        drisk_gate = _gate("FAIL", "ABOVE_THRESHOLD", upper=d_risk_upper_95)

    if d_recall_diff_lower_95 is None:
        rec_gate = _gate("NOT_EVALUABLE", "NA")
    elif d_recall_diff_lower_95 >= -th["d_recall_loss_margin"]:
        rec_gate = _gate("PASS", "PASS", lower=d_recall_diff_lower_95)
    else:
        rec_gate = _gate("FAIL", "BELOW_MARGIN", lower=d_recall_diff_lower_95)

    gates = {
        "cb_f1_superiority": cb_gate,
        "risk_superiority": risk_gate,
        "relative_risk_reduction": rel_gate,
        "d_precision": prec_gate,
        "d_risk": drisk_gate,
        "d_recall_non_inferiority": rec_gate,
    }
    statuses = {g["status"] for g in gates.values()}
    if "FAIL" in statuses:
        decision = "FAIL"
    elif "NOT_EVALUABLE" in statuses:
        decision = "NOT_EVALUABLE"
    else:
        decision = "PASS"
    return {
        "decision": decision,
        "all_pass": decision == "PASS",
        "gates": gates,
        "thresholds": th,
    }
