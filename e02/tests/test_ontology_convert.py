import os, sys, unittest
from decimal import Decimal, ROUND_HALF_EVEN
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ontology import convert

class TestConvert(unittest.TestCase):
    def test_mass_volume_exact(self):
        self.assertEqual(convert("500", "g", "kg", "mass"), ("0.5", None))
        self.assertEqual(convert("250", "mL", "L", "volume"), ("0.25", None))

    def test_same_unit_unknown_rejected(self):
        value, reason = convert("5", "xyz", "xyz", "UNKNOWN")
        self.assertIsNone(value)
        self.assertTrue(reason)

    def test_wrong_dimension_rejected(self):
        value, reason = convert("5", "g", "g", "volume")
        self.assertIsNone(value)

    def test_count_positive_int_only(self):
        self.assertIsNone(convert("2.5", "items", "items", "count")[0])
        self.assertEqual(convert("3", "items", "items", "count"), ("3", None))

    def test_nan_rejected(self):
        self.assertIsNone(convert("NaN", "g", "g", "mass")[0])

    def test_small_mass_exact_not_zeroed(self):
        self.assertEqual(convert("0.1", "mg", "kg", "mass"), ("0.0000001", None))

    def test_energy_quantized(self):
        expected = (Decimal("100") / Decimal("4.184")).quantize(Decimal("0.000001"), rounding=ROUND_HALF_EVEN)
        value, reason = convert("100", "kJ", "kcal", "energy")
        self.assertEqual(Decimal(value), expected)

    def test_large_energy_returns_reason_not_raise(self):
        value, reason = convert("1e30", "kJ", "kcal", "energy")
        self.assertIsNone(value)
        self.assertTrue(reason)

if __name__ == "__main__":
    unittest.main()
