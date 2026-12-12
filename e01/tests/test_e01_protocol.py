import json
import unittest

from e01.screening import validate_protocol

PROTOCOL = r"D:\projects\e01\screening_protocol.json"
EXPECTED_KEYS = {
    "beverage_non_alcoholic",
    "dairy",
    "condiment_sauce",
    "snack_candy",
    "grain_staple",
}


class TestProtocol(unittest.TestCase):
    def test_protocol_valid(self):
        errs = validate_protocol(PROTOCOL)
        self.assertEqual(errs, [])

    def test_five_categories(self):
        with open(PROTOCOL, encoding="utf-8") as fh:
            p = json.load(fh)
        self.assertEqual(set(p["target_categories"].keys()), EXPECTED_KEYS)

    def test_tri_state_and_audit_seed(self):
        with open(PROTOCOL, encoding="utf-8") as fh:
            p = json.load(fh)
        self.assertEqual(set(p["states"]), {"INCLUDE", "EXCLUDE", "UNCERTAIN"})
        self.assertEqual(p["audit"]["seed"], 20261212)
        self.assertEqual(sum(p["audit"]["strata"].values()), 400)


if __name__ == "__main__":
    unittest.main()
