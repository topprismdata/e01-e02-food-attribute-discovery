import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
from ontology import load_ontology

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")

class TestLoadOntology(unittest.TestCase):
    def test_real_refn_loads_as_draft(self):
        bundle = load_ontology(REFN, FREEZE)
        self.assertEqual(bundle["source_approval_status"], "PENDING")
        self.assertEqual(bundle["adapter_approval_status"], "DRAFT_UNAPPROVED")
        self.assertEqual(bundle["ontology_approval_gate"], "HOLD")
        self.assertFalse(bundle["formal_evaluation_allowed"])
        self.assertEqual(bundle["entry_count"], 42)

    def test_tampered_file_rejected(self):
        rows = [json.loads(l) for l in open(REFN, encoding="utf-8") if l.strip()]
        rows[0]["definition"] = "tampered"
        with tempfile.TemporaryDirectory() as td:
            bad = os.path.join(td, "refn.jsonl")
            with open(bad, "w", encoding="utf-8") as fh:
                for r in rows:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            with self.assertRaises(ValueError):
                load_ontology(bad, FREEZE)

    def test_duplicate_attribute_id_rejected(self):
        rows = [json.loads(l) for l in open(REFN, encoding="utf-8") if l.strip()]
        rows.append(dict(rows[0]))
        with tempfile.TemporaryDirectory() as td:
            bad = os.path.join(td, "refn.jsonl")
            with open(bad, "w", encoding="utf-8") as fh:
                for r in rows:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            with self.assertRaises(ValueError):
                load_ontology(bad, FREEZE)

    def test_semantic_constraints_present(self):
        bundle = load_ontology(REFN, FREEZE)
        kinds = {(c["source_attribute_id"], c["target_attribute_id"]) for c in bundle["semantic_constraints"]}
        self.assertIn(("food.net_mass", "food.total_weight"), kinds)
        expected = sum(len(e.get("not_equivalent_to") or []) for e in bundle["attributes"].values())
        self.assertEqual(len(bundle["semantic_constraints"]), expected)

    def test_bundle_hash_covers_unit_table(self):
        import ontology as ont
        before = load_ontology(REFN, FREEZE)["bundle_sha256"]
        old = ont.DIMENSION_BY_UNIT["g"]
        try:
            ont.DIMENSION_BY_UNIT["g"] = "volume"
            after = load_ontology(REFN, FREEZE)["bundle_sha256"]
        finally:
            ont.DIMENSION_BY_UNIT["g"] = old
        self.assertNotEqual(before, after)

    def test_missing_target_version_rejected(self):
        import hashlib
        rows = [json.loads(l) for l in open(REFN, encoding="utf-8") if l.strip()]
        for r in rows:
            if r["attribute_id"] == "food.net_content":
                r.pop("reference_version", None)
        with tempfile.TemporaryDirectory() as td:
            bad = os.path.join(td, "refn.jsonl")
            with open(bad, "w", encoding="utf-8") as fh:
                for r in rows:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            sha = hashlib.sha256(open(bad, "rb").read()).hexdigest()
            freeze = os.path.join(td, "freeze.json")
            with open(freeze, "w", encoding="utf-8") as fh:
                json.dump({"sha256": sha, "entries": len(rows), "expert_review": "PENDING"}, fh)
            with self.assertRaises(ValueError):
                load_ontology(bad, freeze)

if __name__ == "__main__":
    unittest.main()
