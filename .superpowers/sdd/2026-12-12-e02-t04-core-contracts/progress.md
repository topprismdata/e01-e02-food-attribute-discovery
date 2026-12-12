# SDD ledger — plan: docs/superpowers/plans/2026-12-12-e02-t04-core-contracts.md
Spec: docs/superpowers/specs/2026-12-12-e02-t04-core-contracts-design.md (GPT-011 APPROVE_WITH_CHANGES)
Pre-flight: Task1 produces $defs keys + required lists; Task2 consumes REQUIRED names; Task4 consistency test compares schema required (minus common) vs validator REQUIRED — names aligned in plan, no conflict found.
Task 1: RED watched (FileNotFoundError fact_schema.json, 3 errors) — matches Expected.
Task 1: complete (no git; files e02/contracts/fact_schema.json + e02/tests/test_schema_file.py + e02/README.md, tests: python3 -m unittest e02.tests.test_schema_file → 3/3 pass)
Task 2: complete (files e02/src/contract_validator.py core + e02/tests/test_validator_core.py, tests: test_validator_core + test_schema_file → 9/9 pass; RED was ModuleNotFoundError)
Task 3: complete (conditional matrix + evidence_links in contract_validator.py, tests: conditional+core+schema → 16/16 pass; RED was 6 failures with conditions unimplemented)
Task 4: complete (validate_batch + ENUMS constants + consistency tests, tests: python3 -m unittest discover -s e02/tests → 20/20 pass; E01 SHA256SUMS re-verified 30/30; registered e02/reports/T04_task_result.json gate_result=PASS task_status=TESTED). Final whole-branch review dispatched (T04FinalReviewer).
Final review: NOT CLEAN (1 Critical + 6 Important + 4 Minor + 6 Declined). Fix pass done, each RED→GREEN via e02/tests/test_review_fixes.py (13 tests):
Final: fixed qualifier enum + GREATER_THAN threshold — test_qualifier_bogus_rejected, test_greater_than_without_threshold_rejected RED→GREEN
Final: fixed basis nested null/missing rules + basis=None PARTIAL-with-reason reading — test_basis_* RED→GREEN
Final: fixed crash-on-malformed-input (basis str/list, evidence_ids int, None record → E_TYPE) — RED→GREEN
Final: fixed E_TYPE emission (quote type, unknown keys, string fields) + source_record SHA format — RED→GREEN
Final: fixed schema normalized_value nullable (anyOf decimal|null) — consistency test_normalized_nullable_pinned GREEN
Final: fixed consistency pinning (qualifier/basis/subject_kind/ontology_relation enums, quantity range, nullable) — test_consistency extensions GREEN
Final: fixed positive controls for source_record/product/subject/ontology incl TC04-04 parent_id=null — test_positive_controls_all_kinds GREEN
Final: fixed ontology relations closed enum both sides (schema items + validator branch) — test_ontology_relation_bogus_rejected GREEN
Suite after fix pass: python3 -m unittest discover -s e02/tests → 36/36 pass. E01 SHA256SUMS re-verified 30/30 at Task 4 (reviewer declined to re-verify; main-agent evidence stands).
Final: Ruling: COMPUTED+PARTIAL/UNKNOWN also requires evidence_ids — plan Task3 sanctions; conservative rejection is safe — cost if wrong: some partial computed facts rejected at T04, recoverable in T10 review path
Final: Ruling: ASSERTED with normalized_value=null → E_CONDITIONAL stands — complete assertion needs a value — cost if wrong: borderline asserted facts pushed to PARTIAL by producers
Final: Ruling: RANGE bound ordering (lower≤upper) not checked in T04 — spec only requires bound presence; ordering belongs to T10 semantic checks — cost if wrong: inverted ranges pass T04, must be caught downstream
Final: Ruling: float span (5.0) rejected via _is_int — JSON-text inputs parsed upstream must yield ints — cost if wrong: none expected at JSONL boundary
Final: minor (deferred): E_CONDITIONAL not in spec §5 code table / §6 expects E_MISSING_FIELD for TC04-05/06 — spec text amend pending
Final: minor (deferred): Decimal anchor $ (schema) vs \Z (validator) newline drift not pinned by sample list
Final: minor (deferred): validate_batch returns all errors without per-code counts/first-batch cap; bogus-kind empty batch surfaces no E_KIND; NOT_CHECKED key naming vs spec row
Final: minor (deferred): evidence_ids/link duplicate entries and empty-string unknown_reasons not rejected (set/truthiness checks only)
Workspace retention ruling: ledger kept (no git history to fall back on) — cost: scratch dir remains under .superpowers/sdd/
