import json
import os
import tempfile
import unittest

from e01.reference import freeze_reference, validate_reference


def make_row(**over):
    row = {"attribute_id": "food.x", "canonical_name": "X",
           "definition": "d", "data_type": "Text", "unit": "",
           "measurement_basis": "", "applicable_product_types": ["beverage"],
           "synonyms": [], "not_equivalent_to": [],
           "requirement_level": "conditional",
           "reference_source": "expert", "reference_version": "v1"}
    row.update(over)
    return row


def write_jsonl(rows):
    fd, path = tempfile.mkstemp(suffix=".jsonl")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    return path


class TestReference(unittest.TestCase):
    def test_duplicate_id_rejected(self):
        path = write_jsonl([make_row(), make_row()])
        errs = validate_reference(path, "normative")
        os.unlink(path)
        self.assertTrue(any("duplicate" in e for e in errs))

    def test_numeric_requires_unit(self):
        path = write_jsonl([make_row(data_type="Decimal")])
        errs = validate_reference(path, "normative")
        os.unlink(path)
        self.assertTrue(any("unit" in e for e in errs))

    def test_not_equivalent_symmetric(self):
        a = make_row(attribute_id="food.a", not_equivalent_to=["food.b"])
        b = make_row(attribute_id="food.b", not_equivalent_to=[])
        path = write_jsonl([a, b])
        errs = validate_reference(path, "normative")
        os.unlink(path)
        self.assertTrue(any("not_equivalent_to" in e for e in errs))

    def test_freeze_returns_sha(self):
        path = write_jsonl([make_row()])
        out = freeze_reference(path)
        os.unlink(path)
        self.assertEqual(out["entries"], 1)
        self.assertEqual(len(out["sha256"]), 64)


class TestSourcesCsv(unittest.TestCase):
    def test_sources_complete(self):
        import csv as _csv
        path = r"D:\projects\e01\reference_normative_sources.csv"
        with open(path, encoding="utf-8", newline="") as fh:
            rows = list(_csv.DictReader(fh))
        self.assertEqual(len(rows), 42)
        for r in rows:
            for col in ("locator", "provenance_type", "proposed_by", "confirmation_status"):
                self.assertTrue(str(r.get(col) or "").strip(),
                                f"{r.get('attribute_id')} missing {col}")


if __name__ == "__main__":
    unittest.main()
