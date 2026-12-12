# SDD ledger — plan: docs/superpowers/plans/2026-12-12-e02-t06-ontology.md
Spec: docs/superpowers/specs/2026-12-12-e02-t06-ontology-design.md (GPT-013 APPROVE_WITH_CHANGES)
Pre-flight: Task1 produces bundle + DIMENSION_BY_UNIT/ALLOWED_UNITS_BY_DIMENSION; Task2 consumes bundle attributes; Task3 consumes unit tables; Task4 consumes adapt_ontology outputs + PARENT_MAP — names aligned in plan, no conflict found.
Task 1: complete (ontology.py load_ontology + unit tables + PARENT_MAP, tests: test_ontology_load → 4/4 pass; RED was ModuleNotFoundError ontology)
Ruling: plan Task1 semantic-constraints test hardcoded GPT example pair (caffeine_content→caffeine_claim) absent from real REF-N not_equivalent_to — corrected to actual pair (net_mass→total_weight) + dynamic completeness count vs source — cost if wrong: none, source file is authority.
Task 2: complete (adapt_entry/adapt_ontology in ontology.py, tests: adapt+load → 8/8 pass; RED was ImportError adapt_ontology)
Ruling: plan Task2 risk test asserted top-level requirement_level on adapted record, but T04 ontology schema has no such field (validator would E_TYPE unknown key) — requirement_level preserved nested inside risk_policy alongside UNASSESSED status — cost if wrong: consumers expecting top-level field must read risk_policy.
Task 3: complete (convert + CONVERSION_FACTORS in ontology.py, tests: convert+adapt+load → 14/14 pass; RED was ImportError convert)
Task 4: complete (scoring/applicability/report/CLI in ontology.py, tests: discover e02/tests → 78/78 pass; real adapter report written, statuses PENDING/DRAFT_UNAPPROVED/HOLD/False, entries 42, semantic constraints 12; E01 SHA re-verified 30/30; registered T06_task_result.json TESTED). Final whole-branch review dispatched (T06FinalReviewer).
Final review: NOT CLEAN (0 Critical, 3 Important, 3 Minor, 6 Declined). Fix pass done:
Final: fixed bundle hash coverage — DIMENSION_BY_UNIT/ALLOWED_UNITS/CONVERSION_FACTORS/PARENT_MAP/SCORING_POLICY contents now hashed (TC06-13) — test_bundle_hash_covers_unit_table RED→GREEN
Final: fixed missing milk_ingredient→key_ingredient parent (E01 PARENT_MAP parity) + SCORING_POLICY CONTEXTUAL_PARENT — test_milk_ingredient_parent_relation RED→GREEN
Final: fixed unconditional 6dp quantization zeroing exact small mass/volume conversions — quantize now energy-only — test_small_mass_exact_not_zeroed RED→GREEN
Suite after fix pass: discover e02/tests → 81/81 pass.
Final: Ruling (declined: snapshot internal records vs T04 subjects): adapt_ontology output is the T04-facing layer; ingest records feed it as inputs — cost if wrong: double-shape confusion at T07 boundary, mitigated by adapter tests
Final: Ruling (declined: adapter status trusted from caller-built bundles): load_ontology is the specified producer — cost if wrong: hand-built bundles could spoof status; T07 must call load_ontology
Final: Ruling (declined: spec §2 approval_ref prefix vs §5.4 full SHA): draft emits None; future APPROVED path defined in §5 (full SHA only) — cost if wrong: none in draft
Final: Ruling (declined: source_ref value / count "3.0" / negative mass outputs): unpinned by validator/spec, plan pseudocode shares behavior — cost if wrong: cosmetic variance at edges
Final: minor (deferred): convert quantize InvalidOperation on very large finite energy values (1e30) raises instead of (None, reason)
Final: minor (deferred): load_ontology does not reject missing target reference_version (TC06-06 version half); only CLI validator catches
Final: minor (deferred): duplicate-ID test also trips sha check first; COMPLETE branch (TC06-12) and table-mutation invalidation (TC06-13) lack direct tests (hash-cover test added in fix pass covers TC06-13 mechanism)
