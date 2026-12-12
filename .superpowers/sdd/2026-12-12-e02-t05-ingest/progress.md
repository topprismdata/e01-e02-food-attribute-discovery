# SDD ledger — plan: docs/superpowers/plans/2026-12-12-e02-t05-ingest.md
Spec: docs/superpowers/specs/2026-12-12-e02-t05-ingest-design.md (GPT-012 APPROVE_WITH_CHANGES)
Pre-flight: Task1 produces build_snapshot/load_product_rows; Task2 consumes subject record shape; Task3 consumes build_subject_graph index; Task4 consumes validate_graph + T04 validate_batch upgrade — names aligned in plan, no conflict found.
Ruling: plan Task4 Step3 prose typo "sha256152" read as "sha256" — typographical, no semantic change — cost if wrong: none.
Task 1: complete (files e02/src/ingest.py snapshot core + e02/tests/test_ingest_snapshot.py, tests: snapshot+schema → 6/6 pass; RED was ModuleNotFoundError ingest)
Task 2: Ruling: plan cross-product test omitted pid="P2.PH" (default P1.PH made it a two-roots case, not cross-product) — fixed test to pass pid explicitly — cost if wrong: none, intent restored; validator unchanged on this point.
Task 2: complete (validate_graph + build_subject_graph in ingest.py, tests: graph+snapshot → 10/10 pass; RED was ImportError validate_graph)
Task 3: complete (total_units recursive in ingest.py, tests: total+graph+snapshot → 15/15 pass; RED was ImportError total_units; plan walk/walk_count merged into single recursion, root-is-not-leaf guard added)
Task 4: complete (verify_source_fields + build_evidence_records + CLI + validate_batch three-state; tests: discover e02/tests → 55/55 pass; real cohort80 snapshot_id 85c4b6bd… counts products80/source_records240/subjects80/evidence351, verify mismatches 0, graph errors [], double-run byte-identical; E01 SHA re-verified 30/30; registered e02/reports/T05_task_result.json TESTED, T04 result hashes refreshed for validator change). Final whole-branch review dispatched.
Final review: NOT CLEAN (0 Critical, 2 Important, 6 Minor, 8 Declined). Fix pass done:
Final: fixed non-positive/non-integer quantities — validate_graph E_QUANTITY loop + total_units guard (bool/float/zero/negative → unknown) incl fallback validity — test_zero_quantity_rejected, test_negative_float_bool_quantity_rejected, test_nonpositive_quantity_rejected RED→GREEN
Final: fixed cyclic-graph crash in total_units — seen-set guard returns (None, E_CYCLE) — test_cycle_returns_reason_not_crash RED→GREEN (was RecursionError)
Suite after fix pass: python3 -m unittest discover -s e02/tests → 59/59 pass.
Final: Ruling (declined: snapshot records vs T04 validate_record): internal ingest records behind a later adapter stand as designed — cost if wrong: T06 must map shapes before T04 validation applies
Final: Ruling (declined: fallback evidence presence): presence-only check stands within total_units signature — cost if wrong: stub evidence id satisfies fallback
Final: Ruling (declined: conservative quantity semantics): unknown-quantity poisoning and leaf definition stand — cost if wrong: unknown non-target branches poison totals
Final: Ruling (declined: optional evidence map / checker defaults): CLI always supplies the map; protocol ambiguity stands — cost if wrong: miswired checker could PASS an unchecked segment
Final: Ruling (declined: duplicate product_id rows): not policed at ingest (T01 input contract) — cost if wrong: duplicates surface later as duplicate roots
Final: Ruling (declined: VARIANT representation): parent-pointer model with detached-variant reachability exemption stands — cost if wrong: variant modeling revisited at T07/T08
Final: Ruling (declined: build_snapshot does not validate extras): caller responsibility stands; CLI subjects valid by construction — cost if wrong: direct API callers must validate_graph themselves
Final: Ruling (declined: literal-null missing_reason=None): stands downstream-policy reading — cost if wrong: consumers must re-check raw_text == "null"
Final: minor (deferred): JSONL written with default separators, not canonical_json; outputs_sha256 omitted from on-disk manifest so manifest_sha256 is not recomputable from shipped manifest alone
Final: minor (deferred): validate_batch duplicates checker codes in combined errors for list/False-returning checkers
Final: minor (deferred): load and verify share errors="replace", masking decode-level corruption from the independent check
Final: minor (deferred): evidence numbering lacks tie-breakers (span_end/quote/split) — permuted tied rows swap EV ids
Final: minor (deferred): shallow copies alias caller nested lists — post-build mutation desynchronizes snapshot_id
Final: minor (deferred): family_id hardcoded None in build_snapshot — TC05-07 family sensitivity has no input path or test
Ruling: real CSV inventory includes highlight/images/description_images beyond the three imported fields — recorded as explicit field_policy exclusion in snapshot manifest (inventory retained, not imported) — cost if wrong: highlight-only facts missed until a later task extends FIELD_SOURCES.
