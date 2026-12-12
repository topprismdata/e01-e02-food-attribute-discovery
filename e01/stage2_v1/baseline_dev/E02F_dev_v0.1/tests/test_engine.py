import sys
import unittest
from copy import deepcopy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from engine import ROOT,load,gate,evaluate,evidence_check
from run_demo import fixtures
class EngineTests(unittest.TestCase):
    def setUp(self):
        self.s,self.u,self.r,self.a=fixtures()
        self.attrs=load(ROOT/'config/ontology.demo.json')['attributes']
    def g(self,f): return gate(f,self.s,self.attrs,self.u)
    def test_valid(self):
        self.assertTrue(all(self.g(f)=='PASS' for f in self.r))
    def test_claim_not_zero(self): self.assertNotEqual(self.g(self.a['C'][4]),'PASS')
    def test_basis(self): self.assertEqual(self.g(self.a['C'][5]),'BASIS_NOT_IN_EVIDENCE')
    def test_tamper(self):
        f=deepcopy(self.r[0]); f['evidence'][0]['quote']='fabricated'; self.assertFalse(evidence_check(f,self.s))
    def test_cross_product(self):
        f=deepcopy(self.r[0]); f['product_id']='p2'; self.assertNotEqual(self.g(f),'PASS')
    def test_source_hash(self):
        self.s['s1']['text']+=' changed'; self.assertFalse(evidence_check(self.r[0],self.s))
    def test_duplicate(self):
        res=evaluate([self.r[0],self.r[0]],self.r,self.s); self.assertEqual((res['tp'],res['fp'],res['fn']),(1,1,3))
    def test_empty(self):
        res=evaluate([],[],self.s); self.assertIsNone(res['precision']); self.assertIsNone(res['recall']); self.assertIsNone(res['f1'])
    def test_wrong_subject_reference(self):
        # A known but incorrect packaging subject can survive a syntactic gate: reference evaluator must catch it.
        res=evaluate([self.a['B'][2]],self.r,self.s); self.assertEqual(res['tp'],0)
    def test_candidate_subset(self):
        d=[f for f in self.a['C'] if self.g(f)=='PASS']; self.assertEqual(d,self.r)
    def test_alternative_span(self):
        ref=deepcopy(self.r[0]); pred=deepcopy(ref); e=pred['evidence'][0]; e['end']+=1; e['quote']+='.'
        ref['evidence_alternatives']=[ref['evidence'],pred['evidence']]; self.assertEqual(evaluate([pred],[ref],self.s)['tp'],1)
    def test_invalid_numeric(self):
        f=deepcopy(self.r[0]); f['value']=True; self.assertNotEqual(self.g(f),'PASS')
if __name__=='__main__': unittest.main()
