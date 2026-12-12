import json, os, unittest

ROOT = os.path.join(os.path.dirname(__file__), "..", "contracts", "fact_schema.json")

class TestSchemaFile(unittest.TestCase):
    def setUp(self):
        with open(ROOT, encoding="utf-8") as fh:
            self.schema = json.load(fh)

    def test_six_objects_and_common(self):
        defs = self.schema["$defs"]
        for name in ["source_record", "product", "subject", "ontology",
                     "evidence", "candidate_fact", "common_metadata"]:
            self.assertIn(name, defs)

    def test_each_object_requires_schema_version(self):
        for name, spec in self.schema["$defs"].items():
            if name in ("decimal_string", "basis", "evidence_link"):
                continue
            self.assertIn("schema_version", spec.get("required", []), name)

    def test_status_enum_is_three_state(self):
        en = self.schema["$defs"]["candidate_fact"]["properties"]["status"]["enum"]
        self.assertEqual(en, ["ASSERTED", "PARTIAL", "UNKNOWN"])

if __name__ == "__main__":
    unittest.main()
