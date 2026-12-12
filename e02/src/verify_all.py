"""Frozen acceptance gate: compile, tests, demo determinism, E01 hashes."""
import hashlib
import os
import subprocess
import sys
import tempfile

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
E02_ROOT = os.path.dirname(SRC_DIR)
PROJECTS = os.path.dirname(E02_ROOT)
TESTS_DIR = os.path.join(E02_ROOT, "tests")
SNAPSHOT_DIR = os.path.join(E02_ROOT, "reports", "snapshot_cohort80")
REF_EVIDENCE = os.path.join(PROJECTS, "e01", "reference_observable_evidence_final.jsonl")


def _sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def check_compile():
    failures = []
    for base in (SRC_DIR, TESTS_DIR):
        for dp, _dn, files in os.walk(base):
            for name in files:
                if name.endswith(".py"):
                    path = os.path.join(dp, name)
                    try:
                        compile(open(path, encoding="utf-8").read(), path, "exec")
                    except SyntaxError as exc:
                        failures.append("%s: %s" % (path, exc))
    return failures


def check_e01_sums():
    ok = 0
    total = 0
    sums_path = os.path.join(PROJECTS, "e01", "SHA256SUMS")
    with open(sums_path, encoding="utf-8") as fh:
        for line in fh:
            parts = line.split()
            if len(parts) >= 2:
                total += 1
                target = os.path.join(PROJECTS, "e01", parts[1])
                if os.path.exists(target) and _sha256(target) == parts[0]:
                    ok += 1
    return ok, total


def check_demo_determinism():
    sys.path.insert(0, SRC_DIR)
    from demo import run_demo
    seen = []
    for _ in range(2):
        with tempfile.TemporaryDirectory() as td:
            run_demo(SNAPSHOT_DIR, REF_EVIDENCE, td)
            seen.append({
                name: _sha256(os.path.join(td, name))
                for name in ("facts.jsonl", "metrics.json", "run_manifest.json")
            })
    return seen[0] == seen[1]


def main():
    all_ok = True
    compile_failures = check_compile()
    print("compile:", "PASS" if not compile_failures else "FAIL %s" % compile_failures[:3])
    all_ok = all_ok and not compile_failures
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", TESTS_DIR],
        cwd=PROJECTS, capture_output=True, text=True)
    tail = (proc.stdout + proc.stderr).strip().splitlines()[-3:]
    print("unittest e02:", "PASS" if proc.returncode == 0 else "FAIL")
    for line in tail:
        print("  " + line)
    all_ok = all_ok and proc.returncode == 0
    deterministic = check_demo_determinism()
    print("demo determinism:", "PASS" if deterministic else "FAIL")
    all_ok = all_ok and deterministic
    ok_count, total = check_e01_sums()
    print("e01 sha256sums: %d/%d" % (ok_count, total))
    all_ok = all_ok and ok_count == total
    print("VERIFY_ALL", "PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
