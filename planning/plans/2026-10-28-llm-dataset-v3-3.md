# LLM statement dataset v3.3

- Status: full text-only candidate building; independent review pending
- Written: 2026-10-28
- Executor: Humza-Desktop

## 1. Problem
v3.2 passed eight automated gates, but independent review found 9 OK, 6 MINOR and 15 WRONG among 30 samples. Arithmetic was sound; evidence policy and realism failed.

## 2. First principles
Resolve every field evidenced in the actual input, including carried state. Never use hidden truth to repair OCR. Synthetic labels are not reviewed gold. Preserve the baseline read-only and disclose holdout-informed synthetic changes.

## 3. Decisions
Derive v3.3-full from v3.2-full. Fork necessary v33 modules; reuse media and OCR only when source world and rendering are unchanged. Distinguish annual rate, daily periodic rate and interest charged. Audit population-wide rather than fixing sample identities.

## 4. Scope and constraints
Local Python/render/GPU OCR authorized. At most two heavy processes total and one GPU OCR process; share resources with categorizer v4.6, native threads one. No private paths, uploads or hosted AI. Code remains uncommitted on experiment/statement-trial. Publish only this plan through a temporary origin/main worktree with the requested attribution.

## 5. Expected outcomes (pre-registered, do not edit after start)
All v3.2 gates pass: capture CER <=5%, amount exact >=78.4862957%, zero wrong-resolved amounts; realism 34/34 PASS; 1000/1000 original households; >=12 genuine eligible emitted matcher links per household; >=99% <=8192 tokens under both existing tokenizers; zero split leakage and zero private references; 30 fixed-seed stratified review examples without self-grading. New population-wide gates each require zero violations: (1) null fields resolvable from literal input/state, including dates/currencies/headers/accounts; (2) package/FICTIVA/capture evidence omission, wrapped-row omission or inaccurate reason codes; (3) undiscriminated rate/interest summary entries, contaminated product names or unmasked card numbers; (4) mixed sign dialect within an export file; (5) provenance/placeholder merchant descriptors, transfer direction mismatch, zero transit or French-header/date-convention mismatch; (6) implausible installment schedules or interchangeable same-day matcher tranches; (7) interest inconsistent with card terms or foreign mailing address on Canadian statements. Report all declared zero-row accounts and causes; remove generator artifacts. Missing measurements fail; no threshold relaxation.

## 6. Procedure

User amendment: incremental batches, frozen v3.2 base. First pilot has 50 seeded households (30 train, 8 val, 8 test, 4 OOD). Deterministically relabel existing examples; regenerate only affected households/media. Run every gate on the pilot and write 30 fixed-seed examples, then STOP for independent review. Scale only after approval; freeze passing batches and repair failing batches independently. Independent acceptance: at most 3 WRONG of 30, with zero arithmetic, hallucination or wrong-amount WRONG; log MINOR backlog and stop polishing once accepted. This updates procedure/acceptance, not the immutable section 5 targets.
Register before implementation. Inspect source and saved fictional evidence. Implement generic fixes and source-aware reuse. Run bounded population build and all registered audits. Produce fresh 30-example sample with v3.2 seed/stratification. Publish measured results in sections 9–11 without editing section 5.

## 7. Acceptance gates
Existing G1–G8 unchanged; additional G9–G15 correspond to items 1–7 in section 5, each zero population violations. Empty-account inventory is required. Independent review remains pending regardless of automated outcomes.

## 8. Deliverables
F:/projects/finance-models-data/synthetic/v3.3-full; v33_*.py and V33_NOTES.md; audit receipts, media reuse identities, empty-account inventory, reports/review_sample.md and publication SHAs.

## 9. Results
Full-source deterministic relabel pass completed: 111,784 input examples, initially 83,321 retained and 28,463 uniquely excluded. Exact full-chat token counts for both local tokenizers completed for that candidate; all fit 8,192. Residual native zero-transit and direction defects are being filtered, and descriptor vocabulary is being tightened generically. Final population gates and final sample are pending.

## 10. Limitations
Not yet a final passing release. The matcher filter found only 10 genuine eligible links for h00942; the unchanged >=12 target fails there. Independent review remains pending. No private aggregate profile files were read by this final text-only build; source worlds and OCR are frozen.

## 11. Handoff
Current candidate root: F:/projects/finance-models-data/synthetic/v3.3-full. Earlier batches/pilot-001 preparation is superseded and is excluded from the release export. Code remains uncommitted on experiment/statement-trial. Final results and the ungraded 30-example review sample are due by 16:25 local.
