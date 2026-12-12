import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from check_package import check, validate_dag
class TestPackage(unittest.TestCase):
    def test_integrity(self): self.assertEqual(check()['formal'],'HOLD')
    def test_dag(self): self.assertEqual(validate_dag([{'id':'a','depends_on':[]},{'id':'b','depends_on':['a']}]),2)
    def test_cycle(self):
        with self.assertRaises(ValueError): validate_dag([{'id':'a','depends_on':['a']}])
    def test_missing(self):
        with self.assertRaises(ValueError): validate_dag([{'id':'a','depends_on':['b']}])
    def test_duplicate(self):
        with self.assertRaises(ValueError): validate_dag([{'id':'a','depends_on':[]},{'id':'a','depends_on':[]}])
