import unittest

from e01.reference import validate_reference

FIXTURE = r"D:\projects\e01\tests\fixtures\refo_bad.jsonl"


class TestRefO(unittest.TestCase):
    def test_evidence_outside_cohort_rejected(self):
        errs = validate_reference(FIXTURE, "observable", cohort_ids={"1.PH"})
        self.assertTrue(any("cohort" in e for e in errs))

    def test_missing_span_rejected(self):
        errs = validate_reference(FIXTURE, "observable", cohort_ids={"9.PH"})
        self.assertTrue(any("span" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
