"""Offline synthetic smoke test only. No formal execution path is enabled."""
import argparse
import json
from collections import Counter
from engine import ROOT, load, sha, gate, evaluate

def fixtures():
    text={'s1':'Total Fat 0.8 g per 100 g. Total Fat 1.0 g per serving.',
          's2':'Caffeine Free.', 's3':'Net Weight 500 g.'}
    sources={s:{'product_id':f'p{i+1}','text':t,'sha256':sha(t)} for i,(s,t) in enumerate(text.items())}
    subjects={'p1':('p1','PRODUCT'),'p2':('p2','PRODUCT'),'p3-unit':('p3','UNIT'),'p3-case':('p3','CASE')}
    def f(s, a, sub, typ, val, unit, basis, quote, kind='QUANTITATIVE_CLAIM',state='AS_SOLD'):
        raw=text[s]; start=raw.index(quote)
        return {'product_id':sources[s]['product_id'],'attribute_id':a,'subject_id':sub,'subject_type':typ,
                'kind':kind,'value':val,'unit':unit,'basis':basis,'state':state,
                'qualifier':'EXACT' if kind=='QUANTITATIVE_CLAIM' else 'NOT_APPLICABLE',
                'evidence':[{'source_id':s,'source_sha256':sha(raw),'start':start,'end':start+len(quote),'quote':quote}]}
    a=f('s1','food.total_fat','p1','PRODUCT',0.8,'g','PER_100_G','Total Fat 0.8 g per 100 g')
    b=f('s1','food.total_fat','p1','PRODUCT',1.0,'g','PER_SERVING','Total Fat 1.0 g per serving')
    c=f('s2','food.caffeine_claim','p2','PRODUCT','Caffeine Free',None,'NONE','Caffeine Free',kind='QUALITATIVE_CLAIM')
    d=f('s3','food.net_mass','p3-unit','UNIT',500,'g','NONE','Net Weight 500 g')
    wrong=f('s2','food.caffeine_content','p2','PRODUCT',0,'mg','PER_100_G','Caffeine Free')
    wrong_basis=dict(a,basis='PER_SERVING')
    wrong_subject=dict(d,subject_id='p3-case',subject_type='CASE')
    return sources,subjects,[a,b,c,d],{'A':[a,wrong,d], 'B':[a,wrong,wrong_subject], 'C':[a,b,c,d,wrong,wrong_basis]}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--formal',action='store_true'); args=p.parse_args()
    if args.formal:
        print('HOLD: formal execution deliberately disabled; see config/protocol.json'); return 2
    sources,subjects,ref,arms=fixtures()
    attrs=load(ROOT/'config/ontology.demo.json')['attributes']
    reasons=[gate(f,sources,attrs,subjects) for f in arms['C']]
    arms['D']=[f for f,r in zip(arms['C'],reasons) if r=='PASS']
    result={'status':'SYNTHETIC_SMOKE_TEST_NOT_RESEARCH_RESULT','arms':{k:evaluate(v,ref,sources) for k,v in arms.items()},'D_gate_reasons':dict(Counter(reasons)), 'limitations':['A/B/C candidates are hand-authored fixtures','No model calls','Strict reference span equivalence demo only','Reference mismatch is not an independent safety outcome']}
    print(json.dumps(result,indent=2,ensure_ascii=False)); return 0
if __name__=='__main__':
    raise SystemExit(main())
