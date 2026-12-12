"""Read-only task bundle integrity checker. Not a formal experiment gate."""
import hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def validate_dag(tasks):
    ids=[t['id'] for t in tasks]
    if len(ids)!=len(set(ids)): raise ValueError('duplicate task')
    deps={t['id']:set(t['depends_on']) for t in tasks}
    if any(not v<=set(ids) for v in deps.values()): raise ValueError('missing dependency')
    pending=set(ids); done=set()
    while pending:
        ready={i for i in pending if deps[i]<=done}
        if not ready: raise ValueError('cycle')
        done|=ready; pending-=ready
    return len(done)
def check(root=ROOT):
    rows=(root/'SHA256SUMS').read_text().splitlines()
    paths=set()
    for row in rows:
        digest,rel=row.split('  ',1); p=root/rel
        if rel in paths or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest: raise ValueError('integrity: '+rel)
        paths.add(rel)
    actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts}
    if paths!=actual: raise ValueError('manifest coverage')
    tasks=json.loads((root/'contracts/task_registry.json').read_text())['tasks']; n=validate_dag(tasks)
    if any(t['status']!='NOT_STARTED' for t in tasks): raise ValueError('unexpected task claim')
    plan=json.loads((root/'contracts/experiment_plan.json').read_text())
    sign=json.loads((root/'templates/owner_signoff.json').read_text())
    if plan['formal']!='HOLD' or plan['owner_signoff'] is not None or plan['freeze_hash'] is not None or any(v!='PENDING' for v in plan['gates'].values()) or sign['status']!='PENDING' or sign['owner_identity'] is not None: raise ValueError('unexpected authorization')
    return {'files_verified':len(paths),'tasks':n,'dag':'PASS','formal':'HOLD','scope':'PACKAGE_INTEGRITY_ONLY'}
if __name__=='__main__': print(json.dumps(check(),indent=2))
