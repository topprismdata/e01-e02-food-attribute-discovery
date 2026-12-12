import copy, hashlib, json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from evolution import (apply_proposal, approve_proposal, attrs_sha256,
                       create_proposal, match_decision, rollback_proposal)

def record(aid, version="v1", definition="net mass"):
    return {"attribute_id": aid, "version": version, "definition": definition}

def base_attrs():
    return {"food.net_mass": record("food.net_mass")}

class TestEvolution(unittest.TestCase):
    def setUp(self):
        self.attrs = base_attrs()
        self.sha = attrs_sha256(self.attrs)

    def test_kt14_new_concept_proposal_only(self):
        entries = {"food.net_mass": {"canonical_name": "Net Mass",
                                     "definition": "net mass of product",
                                     "synonyms": ["net weight"]}}
        decision = match_decision(entries, {"name": "Sparkling Level",
                                            "definition": "carbonation degree",
                                            "synonyms": []})
        self.assertEqual(decision["decision"], "NEW_CONCEPT")
        prop = create_proposal("P1", "ADD_ATTRIBUTE",
                               payload=record("food.sparkle_level"),
                               based_on_sha=self.sha, proposer="alice", risk_level="L1")
        result = apply_proposal(self.attrs, prop, self.sha)
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "NOT_APPROVED")
        self.assertEqual(attrs_sha256(self.attrs), self.sha)

    def test_match_duplicate_candidate(self):
        entries = {"food.net_mass": {"canonical_name": "Net Mass",
                                     "definition": "net mass",
                                     "synonyms": ["net weight"]}}
        decision = match_decision(entries, {"name": "Net Weight",
                                            "definition": "net weight of product",
                                            "synonyms": []})
        self.assertEqual(decision["decision"], "DUPLICATE_CANDIDATE")
        self.assertEqual(decision["matched_attribute_id"], "food.net_mass")

    def test_kt16_cas_and_version_gate(self):
        prop = create_proposal("P2", "MODIFY_ATTRIBUTE",
                               payload={"attribute_id": "food.net_mass",
                                        "changes": {"definition": "revised"},
                                        "new_version": "v2"},
                               based_on_sha=self.sha, proposer="alice", risk_level="L1")
        bad = approve_proposal(prop, "bob", "0" * 64)
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["reason"], "CAS_MISMATCH")
        approved = approve_proposal(prop, "bob", self.sha)
        self.assertTrue(approved["ok"], approved)
        stale = apply_proposal(self.attrs, approved["proposal"], "f" * 64)
        self.assertFalse(stale["ok"])
        self.assertEqual(stale["reason"], "CAS_MISMATCH")
        self.assertEqual(attrs_sha256(self.attrs), self.sha)

    def test_kt17_apply_and_rollback(self):
        prop = create_proposal("P3", "MODIFY_ATTRIBUTE",
                               payload={"attribute_id": "food.net_mass",
                                        "changes": {"definition": "revised"},
                                        "new_version": "v2"},
                               based_on_sha=self.sha, proposer="alice",
                               risk_level="L2", rollback_ref="rb-1")
        approved = approve_proposal(prop, "bob", self.sha)["proposal"]
        applied = apply_proposal(self.attrs, approved, self.sha)
        self.assertTrue(applied["ok"], applied)
        self.assertEqual(applied["attrs"]["food.net_mass"]["version"], "v2")
        self.assertEqual(self.attrs["food.net_mass"]["version"], "v1")
        rolled = rollback_proposal(applied["proposal"], "carol", current_attrs=applied["attrs"])
        self.assertTrue(rolled["ok"], rolled)
        self.assertEqual(rolled["attrs"], self.attrs)

    def test_l2_requires_rollback_ref_and_no_self_approval(self):
        prop = create_proposal("P4", "RETIRE_ATTRIBUTE",
                               payload={"attribute_id": "food.net_mass", "new_version": "v2"},
                               based_on_sha=self.sha, proposer="alice", risk_level="L2")
        self.assertFalse(approve_proposal(prop, "bob", self.sha)["ok"])
        self.assertEqual(approve_proposal(prop, "alice", self.sha)["reason"], "SELF_APPROVAL_BLOCKED")

    def test_add_existing_id_conflict_no_mutation(self):
        prop = create_proposal("P5", "ADD_ATTRIBUTE",
                               payload=record("food.net_mass", version="v9"),
                               based_on_sha=self.sha, proposer="alice", risk_level="L1")
        approved = approve_proposal(prop, "bob", self.sha)["proposal"]
        result = apply_proposal(self.attrs, approved, self.sha)
        self.assertFalse(result["ok"])
        self.assertEqual(attrs_sha256(self.attrs), self.sha)

    def _approved_modify(self):
        prop = create_proposal("PX", "MODIFY_ATTRIBUTE",
                               payload={"attribute_id": "food.net_mass",
                                        "changes": {"definition": "revised"},
                                        "new_version": "v2"},
                               based_on_sha=self.sha, proposer="alice", risk_level="L1")
        return approve_proposal(prop, "bob", self.sha)["proposal"]

    def test_payload_tamper_after_approval_rejected(self):
        approved = self._approved_modify()
        approved["payload"]["changes"]["definition"] = "evil"
        result = apply_proposal(self.attrs, approved, self.sha)
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "PROPOSAL_HASH_MISMATCH")

    def test_forged_current_sha_rejected(self):
        approved = self._approved_modify()
        other = copy.deepcopy(self.attrs)
        other["food.net_mass"]["definition"] = "sneaky"
        result = apply_proposal(other, approved, self.sha)
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "CAS_MISMATCH")

    def test_stale_rollback_rejected(self):
        approved = self._approved_modify()
        applied = apply_proposal(self.attrs, approved, self.sha)
        self.assertTrue(applied["ok"], applied)
        current = copy.deepcopy(applied["attrs"])
        current["food.net_mass"]["definition"] = "later change"
        rolled = rollback_proposal(applied["proposal"], "carol", current_attrs=current)
        self.assertFalse(rolled["ok"])
        self.assertEqual(rolled["reason"], "ROLLBACK_STALE_STATE")

    def test_missing_approval_hash_rejected(self):
        approved = self._approved_modify()
        approved.pop("approved_proposal_hash", None)
        approved.pop("proposal_hash", None)
        result = apply_proposal(self.attrs, approved, self.sha)
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "PROPOSAL_HASH_MISSING")

    def test_rollback_without_current_state_rejected(self):
        approved = self._approved_modify()
        applied = apply_proposal(self.attrs, approved, self.sha)
        self.assertTrue(applied["ok"], applied)
        rolled = rollback_proposal(applied["proposal"], "carol")
        self.assertFalse(rolled["ok"])
        self.assertEqual(rolled["reason"], "CURRENT_STATE_REQUIRED")

    def test_tampered_rollback_snapshot_rejected(self):
        approved = self._approved_modify()
        applied = apply_proposal(self.attrs, approved, self.sha)
        self.assertTrue(applied["ok"], applied)
        prop = copy.deepcopy(applied["proposal"])
        prop["_rollback_attrs"]["food.net_mass"]["definition"] = "evil"
        rolled = rollback_proposal(prop, "carol", current_attrs=applied["attrs"])
        self.assertFalse(rolled["ok"])
        self.assertEqual(rolled["reason"], "ROLLBACK_SNAPSHOT_TAMPERED")

if __name__ == "__main__":
    unittest.main()
