import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from verify_all import check_compile, check_e01_sums

class TestVerifyAll(unittest.TestCase):
    def test_all_sources_compile(self):
        self.assertEqual(check_compile(), [])

    def test_e01_sums_intact(self):
        ok, total = check_e01_sums()
        self.assertEqual(ok, total)
        self.assertGreater(total, 0)

if __name__ == "__main__":
    unittest.main()
