import json
import os
import tempfile
import unittest

from e01.check_a1 import run_checks


class TestCheckA1(unittest.TestCase):
    def test_missing_artifact_named(self):
        out = run_checks(r"D:\projects\e01", required=["does_not_exist.json"])
        self.assertFalse(out["all_pass"])
        self.assertTrue(any("does_not_exist.json" in c["detail"] for c in out["checks"]
                            if not c["pass"]))

    def test_sha_mismatch_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write(os.path.join(tmp, "screening_protocol.json"), "{}\n")
            _write(os.path.join(tmp, "SHA256SUMS"),
                   "0" * 64 + "  screening_protocol.json\n")
            out = run_checks(tmp, required=["screening_protocol.json"])
            grp = [c for c in out["checks"] if c["name"] == "sha256sums_match"][0]
            self.assertFalse(grp["pass"])
            self.assertIn("screening_protocol.json", grp["detail"])


def _ref_row(**over):
    row = {"attribute_id": "food.x", "canonical_name": "X",
           "definition": "d", "data_type": "Text", "unit": "",
           "measurement_basis": "", "applicable_product_types": ["dairy"],
           "synonyms": [], "not_equivalent_to": [],
           "requirement_level": "conditional",
           "reference_source": "expert", "reference_version": "v1"}
    row.update(over)
    return row


def _write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


class TestGateHelpers(unittest.TestCase):
    def _ref_fixture(self, tmp, human_review, expert_review):
        import hashlib
        _write(os.path.join(tmp, "pilot_cohort_manifest.json"),
               json.dumps({"dev": [{"product_id": "1.PH", "category": "dairy",
                                    "family_key": "x@PH"}], "eval": []}))
        ntext = json.dumps(_ref_row(), ensure_ascii=False) + "\n"
        _write(os.path.join(tmp, "reference_normative.jsonl"), ntext)
        orow = _ref_row(evidence_product_ids=["1.PH"], observed_spans=["span text"])
        otext = json.dumps(orow, ensure_ascii=False) + "\n"
        _write(os.path.join(tmp, "reference_observable.jsonl"), otext)
        osha = hashlib.sha256(open(os.path.join(tmp, "reference_observable.jsonl"), "rb").read()).hexdigest()
        nsha = hashlib.sha256(open(os.path.join(tmp, "reference_normative.jsonl"), "rb").read()).hexdigest()
        _write(os.path.join(tmp, "reference_observable_freeze.json"),
               json.dumps({"human_review": human_review, "output_sha256": osha}))
        _write(os.path.join(tmp, "reference_normative_freeze.json"),
               json.dumps({"expert_review": expert_review, "sha256": nsha}))

    def test_reference_pending_review_fails(self):
        from e01.check_a1 import _check_reference_valid
        with tempfile.TemporaryDirectory() as tmp:
            self._ref_fixture(tmp, "PENDING", "PENDING")
            ok, detail = _check_reference_valid(tmp)
            self.assertFalse(ok)

    def test_reference_complete_passes(self):
        from e01.check_a1 import _check_reference_valid
        with tempfile.TemporaryDirectory() as tmp:
            self._ref_fixture(tmp, "COMPLETE", "COMPLETE")
            ok, detail = _check_reference_valid(tmp)
            self.assertTrue(ok, detail)

    def _signoff_fixture(self, tmp, status, approver, frozen):
        import hashlib
        sp = "{}\n"
        ep = json.dumps({"status": status}) + "\n"
        _write(os.path.join(tmp, "screening_protocol.json"), sp)
        _write(os.path.join(tmp, "evaluation_protocol.json"), ep)
        spsha = hashlib.sha256(open(os.path.join(tmp, "screening_protocol.json"), "rb").read()).hexdigest()
        epsha = hashlib.sha256(open(os.path.join(tmp, "evaluation_protocol.json"), "rb").read()).hexdigest()
        _write(os.path.join(tmp, "g1_signoff.json"), json.dumps({
            "decision": "APPROVED", "approver": approver,
            "frozen_numbers": frozen,
            "screening_protocol_sha256": spsha,
            "evaluation_protocol_sha256": epsha}))

    def test_signoff_thin_rejected(self):
        from e01.check_a1 import _check_signoff
        with tempfile.TemporaryDirectory() as tmp:
            self._signoff_fixture(tmp, "PROPOSED", "", {"pilot_total": 999})
            ok, detail = _check_signoff(tmp)
            self.assertFalse(ok)

    def test_signoff_complete_passes(self):
        from e01.check_a1 import _check_signoff
        frozen = {"pilot_total": 80, "dev": 24, "eval": 56,
                  "audit_total": 400, "precision_min": 0.95, "wilson_min": 0.90}
        with tempfile.TemporaryDirectory() as tmp:
            self._signoff_fixture(tmp, "APPROVED", "owner", frozen)
            ok, detail = _check_signoff(tmp)
            self.assertTrue(ok, detail)


if __name__ == "__main__":
    unittest.main()
