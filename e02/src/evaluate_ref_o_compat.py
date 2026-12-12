"""REF-O compatibility scorer entry (historical demo/regression only).

The REF-O reference set is text-derived; this entry intentionally keeps the
lenient span-inference behaviour of evaluate.py for E01 historical regression.
Formal REF-F evaluation must use evaluate_ref_f.evaluate_facts_ref_f.
"""
try:
    from evaluate import evaluate_facts
except ImportError:
    from e02.src.evaluate import evaluate_facts

__all__ = ["evaluate_facts"]
