"""Development-only deterministic gate and reference evaluator. No LLM or external data access."""
import hashlib
import json
import re
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

def normalize_value(v):
    if isinstance(v, bool) or v is None:
        raise ValueError('INVALID_VALUE')
    if isinstance(v, (int, float, Decimal)):
        d = Decimal(str(v))
        if not d.is_finite():
            raise ValueError('NONFINITE_VALUE')
        return ('NUMBER', d)
    if isinstance(v, str) and v.strip():
        return ('TEXT', v)
    raise ValueError('INVALID_VALUE')

def fact_key(f):
    return (f['product_id'], f['attribute_id'], f['subject_id'], f['subject_type'],
            f['kind'], normalize_value(f['value']), f['unit'], f['basis'], f['state'], f['qualifier'])

def evidence_check(f, sources):
    spans = f.get('evidence', [])
    if not spans:
        return False
    for e in spans:
        try:
            s = sources[e['source_id']]
            raw = s['text']
            if s['product_id'] != f['product_id'] or s['sha256'] != sha(raw) or e['source_sha256'] != s['sha256']:
                return False
            a,b = e['start'], e['end']
            if type(a) is not int or type(b) is not int or not 0 <= a < b <= len(raw) or raw[a:b] != e['quote']:
                return False
        except (KeyError, TypeError):
            return False
    return True

def gate(f, sources, attrs, subjects):
    """Checks public inputs only; REF-F is deliberately absent. Conservative demo rules, not semantic proof."""
    try:
        fact_key(f)
        a = attrs[f['attribute_id']]
        if subjects.get(f['subject_id']) != (f['product_id'], f['subject_type']):
            return 'SUBJECT_UNKNOWN_OR_MISMATCH'
        if f['kind'] != a['kind'] or f['unit'] != a['unit'] or f['basis'] not in a['basis'] or f['subject_type'] not in a['subject']:
            return 'CONTRACT_MISMATCH'
        if f['state'] not in ('AS_SOLD','PREPARED','UNKNOWN','NOT_APPLICABLE') or f['qualifier'] not in ('EXACT','APPROXIMATE','NOT_APPLICABLE'):
            return 'INVALID_CONTEXT'
        if not evidence_check(f,sources):
            return 'EVIDENCE_BINDING_FAILED'
        text = ' '.join(e['quote'] for e in f['evidence'])
        if not re.search(a['pattern'], text):
            return 'EVIDENCE_POLICY_FAILED'
        if a['kind'] == 'QUANTITATIVE_CLAIM':
            if normalize_value(f['value'])[0] != 'NUMBER' or Decimal(str(f['value'])) < 0:
                return 'INVALID_QUANTITATIVE_VALUE'
            if f['state'] == 'UNKNOWN':
                return 'MISSING_PRODUCT_STATE'
            # Demo permits exact raw-unit evidence only; unit normalization is intentionally not implemented.
            matches = re.findall(r'(?<![\w.\-])(\d+(?:\.\d+)?)\s*'+re.escape(a['unit'])+r'\b', text, flags=re.I)
            if Decimal(str(f['value'])) not in [Decimal(v) for v in matches]:
                return 'VALUE_NOT_IN_EVIDENCE'
            basis_pattern={'PER_100_G':r'(?i)per\s*100\s*g\b','PER_100_ML':r'(?i)per\s*100\s*ml\b','PER_SERVING':r'(?i)per\s*serving','PER_PACKAGE':r'(?i)per\s*package'}
            if f['basis'] != 'NONE' and not re.search(basis_pattern[f['basis']],text):
                return 'BASIS_NOT_IN_EVIDENCE'
        elif not isinstance(f['value'],str) or f['value'] not in text:
            return 'CLAIM_NOT_IN_EVIDENCE'
        return 'PASS'
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return 'INVALID_FACT_OR_UNKNOWN_ATTRIBUTE'

def evidence_signature(f):
    return frozenset((e['source_id'],e['source_sha256'],e['start'],e['end'],e['quote']) for e in f.get('evidence',[]))

def evaluate(pred, ref, sources):
    """Strict demo scorer: frozen reference facts + approved evidence alternatives; maximum one-to-one matching."""
    def compatible(p,r):
        try:
            if fact_key(p) != fact_key(r) or not evidence_check(p,sources):
                return False
            sig = evidence_signature(p)
            choices = r.get('evidence_alternatives',[r['evidence']])
            return any(sig == evidence_signature({'evidence':c}) for c in choices)
        except (ValueError, KeyError, TypeError, InvalidOperation):
            return False
    # Augmenting paths support overlapping valid evidence alternatives.
    matched = {}
    def augment(i,seen):
        for j,r in enumerate(ref):
            if j in seen or not compatible(pred[i],r):
                continue
            seen.add(j)
            if j not in matched or augment(matched[j],seen):
                matched[j]=i
                return True
        return False
    for i in range(len(pred)):
        augment(i,set())
    tp=len(matched); fp=len(pred)-tp; fn=len(ref)-tp
    # FP is a conservative reference mismatch, not automatically a proven real-world safety incident.
    return {'tp':tp,'fp':fp,'fn':fn,'precision':tp/(tp+fp) if tp+fp else None,
            'recall':tp/(tp+fn) if tp+fn else None,
            'f1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,
            'reference_mismatch_rate':fp/(tp+fp) if tp+fp else None}
