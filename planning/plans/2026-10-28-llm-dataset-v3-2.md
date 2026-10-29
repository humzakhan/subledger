# LLM statement dataset v3.2

- Status: automated gates complete; independent parent review pending
- Written: 2026-10-28 by implementation agent
- Executor: Humza-Desktop, Windows/WSL, existing local renderer and GPU OCR environments
- Related: `experiments/statement-trial/V31_PLAN.md`, `V31_CONTRACTS.md`, `REALISM_GATES.md`; local `synthetic/v3.1-full/reports/full_report.md`; `docs/models.md`

## 1. Problem

The fictional v3.1-full build accepted 999/1000 households, has capture content CER 538435/5705729 = 9.4367%, amount exact 93839/119561 = 78.4863%, realism 29 PASS / 1 WARN / 4 FAIL, and four households below 12 eligible matcher links. The frozen source and baseline must remain untouched. Diagnosis artifacts are local `synthetic/v3.2-diagnosis/baseline.json` and `world.json`; only aggregate profile diagnostics are exposed.

OCR diagnosis before generator changes: scan 7.0098%, rotated 7.4375%, photo 9.9806%, fax 13.3548%. Low source resolutions (110–200 dpi), fax vertical halving to approximately 100 dpi, blur/noise and tiny condensed text destroy glyph detail; upscaling cannot restore it. Detection additionally downsamples to a 1600-pixel longest side. Layout is a large confound: Tangerine-card captures have 22.7753% CER (229490/1007629), 42.6% of all errors, with 7739/28498 unmatched reference lines. Amex is 5.346%, Tangerine-chequing 6.209%, syn00/01/02 6.677/5.777/6.117%. Worst small OOD family syn11 is 21.477% on four captures; its font set includes FreeMono/Lato. The major high-error font set includes NimbusSans/OpenSans and is confounded with the Tangerine layout; this does not establish a causal font defect. Paired fictional lines show near-adjacent two-column text merged/reordered by OCR, plus 5–7pt, horizontally condensed, vertically offset wrapped descriptions. Diagnostic aligned-line slices (not the headline CER definition) have 34999/914742 errors in numeric-date lines and 723751/4635417 in other content; grouping differences inflate these slices. Amount loss is material (21.51% unresolved), not merely prose noise. Dates and descriptors will be separately audited in the bounded paired probe. No image has been certified illegible merely because OCR failed.

Each realism nonpass has a generator cause to address:

- CARD-PAYMENT-MIX: full and minimum-only shares fail. `reprice_payments` overwrites selected minimum/partial modes with full whenever cash exists. Preserve the selected instruction and its cumulative cycle target, subject to actual funds and debt headroom.
- AMOUNT-DIGIT-REALISM warning: MAD 0.040270 > 0.015, although whole-dollar share 5.8645% passes. Narrow category/lognormal tickets, especially coffee, concentrate leading digits. Broaden plausible ticket variation within existing category amount bounds, preserving currency, whole-dollar and cash-denomination semantics. Do not edit the MAD criterion.
- DESCRIPTOR-SURFACE: maximum stem share 1.025% exceeds 1%. A concentrated category/merchant draw plus finite catalogue makes one stem too frequent. Increase fictional stem diversity and avoid category concentration through the joint spending recipe, without relabeling rows or weakening the gate.
- DESCRIPTOR-BANK-CONVENTIONS: 127 USD-location violations. Per-transaction home/travel overrides conflict with the generator/checker's stable merchant-level Canadian-cross-border ownership. Respect that ownership and USD/online location rules consistently, including rerouted purchases.
- PROFILE-FIT: 191/300 households fail. Existing aggregate-loader diagnosis counts monthly-spend misses 140/300, rows/month 71/300, median-ticket 120/236 evaluable; payment ratio has no evaluable fitted bands. The active budget-fill loop ignores sampled row and median targets. Generate the selected account's joint count/spend/median budget before other-account allocations; preserve account scope and full-month definitions. Do not replace the profile loader or expose its values.

h00496: all 20 attempts failed WORLD-REPRICING. Replay identifies `cashflow_violation_without_discretionary_ticket` on its fictional MXN chequing purchase. Reserve withdrawals consider current balance but not committed future purchases; monthly debit-funding repricing omits those outbound reserve transfers. Reserve the future balance floor and fund the complete committed secondary-account net debit budget.

Matcher: h00605/h00715/h00917/h00977 have 10/11/10/11 eligible genuine links; refunds/duplicates do not count as eligible transfer/payment links. Short histories and zero completed payment instructions reduce genuine availability. Generate bounded real installment instructions for short histories, respecting cycle targets, timing, balances, currencies and the unchanged matcher eligibility guard; reject a candidate below 12 rather than inventing pairs.

Pre-rebuild checker defect discovered in the full candidate: h00004's selected zero-spend account has no ledger rows. Its declared opening carries into the published account months, all within the unchanged bounds. `Context.balance_audit` iterates only `by_account.items()` populated from rows, so an account with zero rows receives no daily/month-end replay at all. `CHQ-BALANCE-BOUND` then reports 22 missing balances, not 22 out-of-bound balances. This contradicts REALISM_GATES.md's explicit carry-forward rule and support for empty statements. The proposed v32-only correction initializes every declared account from its explicit opening/open-date and replays zero or more rows; missing opening/date still fails. No balance bound, denominator, exemption or threshold changes. This amendment is recorded before the next build; the concrete checker diff and outcome require independent parent review in results.

## 2. First principles

The LLM reads actual OCR/native serialized evidence and emits printed fields. Simulation truth is separate. Unreadable or unrecognized fields must remain null with reasons; no reference-driven character correction, arithmetic recovery or clean-text substitution is permitted. Synthetic labels are not independently reviewed gold or proof of real-bank performance. The parent reviews the fixed sample independently. Generator tuning uses the disclosed synthetic OOD diagnostics; it does not preserve an untouched synthetic-layout evaluation claim. The real holdout is never read.

## 3. Decisions

Reuse v3.1 world/render/OCR/chunk/export interfaces and exact task contracts. Keep frozen household/account/layout/split assignments and seed lineage. Record new generation seed **2026102832**, derived alongside original household seeds; retain the frozen master seed for split and merchant ownership. Copy/fork only necessary experiment modules into `v32_*.py`; preserve existing uncommitted edits, especially layout.py, scan.py and family.html.j2. Hash the actual sources and dependencies used.

Improve capture source resolution and bound severity; retain all four capture profiles and their seeded assignments. Increase detection resolution within bounded pixel memory. Diagnose and fix tiny/offset wrapped text and ambiguous adjacent layout bands at the generator, not by changing the CER normalization. Keep the frozen content-CER algorithm and all 34 realism thresholds. No gate correction is proposed at registration. Any demonstrated checker defect must be documented before full generation and reviewed explicitly in results; no silent amendment.

Keep difficult captures. Flag captures with unresolved key amounts and preserve their null-with-reason targets; report flagged and dropped counts, including all-profile denominators. Do not compute the headline CER only on a selected easy subset. Rejected alternatives: dropping all fax/photo captures, threshold relaxation, synthetic OCR text, truth-based OCR correction, fabricated matcher links, or household substitution.

## 4. Scope and constraints

Local build/render/OCR/diagnostics explicitly authorized by the user on Humza-Desktop. No new unit tests or full-project validation. At most two heavy processes; use one worker while the categorizer child is active, native thread counts one, one OCR GPU owner. No training, cloud inference, private originals/holdout, authenticated banking or uploads except authorized Git pushes. Existing aggregate calibration profiles may be consumed only through the existing pipeline with aggregate-only diagnostics; never inspect/print profile contents or real text. Do not access `/srv/finlab-operator/temporal.env`, `/opt/finlab-r1`, or the user's Statements directory.

Runtime output: `F:/projects/finance-models-data/synthetic/v3.2-full/`. v3.1-full is read-only. Experiment code/notes remain uncommitted on experiment/statement-trial. Registration/results publication uses a temporary worktree from origin/main; commits contain only this plan and, for results, append-only notebook entries. Every commit has the requested Claude Opus 5.5 coauthor trailer. That trailer is attribution, not an independent review claim.

## 5. Expected outcomes (pre-registered, do not edit after start)

Capture content CER <=5% overall, amount exact >=78.4862957% overall, wrong-resolved amounts zero. Expect every profile to improve; report all profile denominators regardless of outcome. Zero captures dropped is preferred; any dropped/flagged fraction is explicitly reported and difficult profiles retained. Realism exactly 34 PASS / 0 WARN / 0 FAIL under unchanged thresholds. Exactly 1000/1000 original households accepted, including h00496. Every household has >=12 genuinely eligible matcher links. Zero split leakage and zero private/real references in exports. At least 99% of examples fit 8192 total tokens for both existing Qwen tokenizers; expect 100% under existing chunk caps. Thirty fixed-seed examples are supplied for parent review; no implementation self-certification of realism. Missing measurements fail the corresponding gate. Any missed hard criterion falsifies release readiness; fix causes and rebuild affected outputs without rewriting this section.

## 6. Procedure

1. Preserve baseline diagnostics and source identities; publish registration before generator changes/full build.
2. Implement scoped generator/capture/OCR changes in v32 experiment modules, with source provenance and resumable identities. Run bounded fictional probes for the diagnosed causes and field evidence. Record any deviations before full generation.
3. Freeze source hashes and run 1000 original households, no substitutions; audit minimum eligible link count and all 34 realism gates. Correct generator causes before rendering the full candidate. Preserve failed attempts as diagnostics.
4. Render existing frozen PDF selection/count and seeded capture assignments into the new root, then actual GPU OCR. Use bounded source and OCR pixels/pages/time; report profile CER, amount exact, unresolved flags and zero wrong-resolved amounts. Preserve full truth separately.
5. Reuse full_tasks/chunking and export all three task families. Run the same frozen split audit and strict export guard. Count both tokenizers with their existing local files and hashes; produce distribution and 8192 coverage.
6. Select 30 LLM examples by fixed seed **2026102830**, covering task/format/split slices, with input excerpt and full target in reports/review_sample.md. Record identities and hashes so the parent can inspect full examples. Do not substitute hand-picked examples.
7. Publish measured results, misses and limitations in sections 9–11 plus append-only notebook timeline/what-worked/what-failed and a new datasets-and-sources section-A row. Leave experiment code uncommitted and hand off the review sample.

## 7. Acceptance gates

| Gate | Hard condition |
| --- | --- |
| G1 | Overall content CER <=5%; each profile reported; amount exact >=v3.1 93839/119561; zero wrong-resolved amounts; dropped/flagged fractions reported. |
| G2 | All 34 unchanged realism gates PASS, no warning. |
| G3 | All 1000 frozen households accepted, h00496 included, no substitution. |
| G4 | Every accepted household has >=12 genuine eligible matcher links, unchanged eligibility. |
| G5 | Same v3.1 household/account/layout/parent/merchant/derivative split checks; zero leakage. |
| G6 | Strict export guard passes; zero private/real references. |
| G7 | >=99% LLM examples <=8192 total chat tokens under each existing Qwen tokenizer; distribution/hashes reported. |
| G8 | reports/review_sample.md contains 30 fixed-seed input-excerpt/full-target examples for independent parent review. |

Any missing measurement is FAIL. Failed candidates are not labeled training-ready. Parent review remains independent of these automated gates.

## 8. Deliverables

New local dataset root and receipts/reports; `v32_*.py`, `V32_NOTES.md`; per-profile before/after CER and field metrics, realism diagnoses, acceptance/link inventory, split/export guards, token distributions, artifact counts, review sample, registration/results commit SHAs. No commits on experiment/statement-trial.

---

## 9. Results (filled after execution)

Automated gate measurements below are separate from independent human review. The parent must review the sample; no implementation self-certification of realism is made.
v3.1-full was read-only. No new unit tests, full-project validation, private originals/real holdout, training or uploads. Authorized Git publication is separate.

| Gate | v3.1 | v3.2 | Automated result |
| --- | --- | --- | --- |
| G1 | CER 9.4367%; amount 78.4863% | CER 3.0049%; amount 105328/110314 (95.4802%) | PASS |
| G2 | 29 PASS / 1 WARN / 4 FAIL | 34 PASS / 0 WARN / 0 FAIL | PASS |
| G3 | 999/1000; h00496 rejected | 1000/1000; h00496 included | PASS |
| G4 | available minimum 10; emitted minimum 8 | available minimum 16; emitted minimum 12; zero below 12 | PASS |
| G5 | PASS; zero reported leakage | {'pass': True, 'households': 1000, 'parents': 93191, 'reserved_merchant_families': 102, 'ordinary_merchant_overlap_allowed': True, 'frozen_plan_sha256': 'fe480d734bf82a851ffe2c81b09f072c671e76a67ea08d2b55b3c194f5e43804'} | PASS |
| G6 | PASS; zero forbidden reference matches | {'pass': True, 'files': 9, 'bytes': 759919875}; all 12 task split files scanned, 0 private/real reference matches | PASS |
| G7 | 100% <=8192; max 7082 | 4b: 100.0000% <=8192, max 7184; 9b: 100.0000% <=8192, max 7184 | PASS |
| G8 | No registered 30-LLM-example artifact | 30 fixed-seed examples; independent parent review pending | PASS |

### OCR by capture profile

| Profile | v3.1 count | v3.1 CER | v3.1 amount exact | v3.2 count | v3.2 CER | v3.2 amount exact |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| scan | 765 | 7.0098% | 85.1808% | 767 | 2.3003% | 95.9446% |
| rotated | 764 | 7.4375% | 84.8198% | 765 | 2.3395% | 96.4093% |
| photo | 713 | 9.9806% | 79.7539% | 712 | 2.6082% | 95.1041% |
| fax | 745 | 13.3548% | 64.3015% | 742 | 4.7847% | 94.4595% |
| all | 2987 | 9.4367% | 78.4863% | 2986 | 3.0049% | 95.4802% |

Selection lineage: 34 v3.1 backfill PDF IDs were replaced by 34 original IDs from ['h00496']. Their seeded capture counts changed from 10 to 9. This is frozen-selection restoration, not a capture quality filter; media_selection_lineage.json binds both plan hashes.

Capture flags: 874/2986 (29.2699%), for unresolved printed OCR amounts. Dropped: 0 (0.0000%). All captures and all four profiles remain in headline CER. Unresolved fields are null with reasons; OCR failure is not proof of image illegibility. Wrong-resolved amounts: 0.

### Counts

| Artifact | Count |
| --- | ---: |
| households | 1,000 |
| llm | 111,784 |
| categorizer | 1,615,717 |
| matcher | 62,710 |
| pdfs | 10,000 |
| captures | 2,986 |

### Fixed causes

- OCR: source glyph detail was lost to low DPI, fax vertical halving and capture severity; the detector also reduced images to 1600px. Tangerine-card wrapped descriptions had conflicting visual-line order and 5pt condensed text. Higher bounded source/detection resolution, bounded severity and a full-width table with a separate rates/legend page address those causes. The CER algorithm and threshold are unchanged. Difficult profiles remain represented.
- CARD-PAYMENT-MIX: preserve selected minimum/partial instructions when cash is available. Versioned cumulative installments for short histories use independent amount/funds arithmetic; cash availability does not silently upgrade the holder instruction.
- AMOUNT-DIGIT-REALISM: replace narrow prior ticket draws with broad category-bounded variation and a decade-spanning cafe distribution. Keep category bounds, currency units, cash denominations and fitted aggregate calibration.
- DESCRIPTOR-SURFACE: larger authored merchant catalogue and less purchase-category concentration reduce the most common stem share.
- DESCRIPTOR-BANK-CONVENTIONS: per-purchase USD home/travel overrides respect stable merchant-level Canadian-cross-border ownership and online-location rules. Transfer phrases remain complete, preventing a truncated dangling TO; the full world was regenerated after the one-orphan candidate failed.
- PROFILE-FIT: generate the selected account jointly from sampled count/spend/median targets, instead of ignoring count/median while filling a household budget. A minimum ticket is part of generation before rows/labels exist; infeasible candidates are rejected. Existing unfitted payment-ratio bands and undefined zero-spend medians remain explicitly not evaluable, under the unchanged eligibility rules.
- h00496: reserve future account debits before moving money and include committed outbound reserve/FX transfers when repricing secondary funding.
- Matcher shortfalls: genuinely posted, funded installment instructions supply additional eligible links in short histories; exporter eligibility/exclusions remain unchanged and each candidate must have >=12 links.
- Matcher sampling: legacy per-case caps could emit fewer than 12 links despite availability. Fill to 12 from the same eligible deduplicated choices, preserving all PairGuard/negative/hardness rules. The compatibility receipt verifies unchanged LLM/categorizer code after excluding that matcher function and normalizing the explicit summary-provenance release-name extension from v3.1-full to v3.2-full. The full provenance guard remains active.
- Empty-account audit correction: the old balance auditor initialized only accounts with rows, incorrectly treating an entirely empty account as missing daily/monthly evidence. The v32 auditor carries its explicit opening through its declared life, rejects missing opening/date or undeclared row accounts, and retains every original bound/threshold/denominator. This was documented before rebuilding and requires independent parent review.

| Previously nonpassing realism gate | v3.2 status | Measured detail |
| --- | --- | --- |
| CARD-PAYMENT-MIX | pass | {'violations': 0, 'units_evaluated': 3} |
| AMOUNT-DIGIT-REALISM | pass | {'violations': 0, 'units_evaluated': 1, 'first_digit_mad': 0.003172993153993119, 'round_amount_share': '0.05884061201264763231084476715'} |
| DESCRIPTOR-SURFACE | pass | {'violations': 0, 'units_evaluated': 1615717, 'max_merchant_stem_share': 0.008893} |
| DESCRIPTOR-BANK-CONVENTIONS | pass | {'violations': 0, 'units_evaluated': 1615717, 'usd_location_violations': 0} |
| PROFILE-FIT | pass | {'violations': 0, 'units_evaluated': 300, 'households_evaluated': 300} |

### Paired field diagnostic (selected train sample)

The same fixed 16-capture diagnostic is separate from the complete-population CER above. Fields not located in the native printed reference are excluded from exactness denominators and reported separately.

| Version | Field | Exact / printed evaluable | Native-unlocated |
| --- | --- | ---: | ---: |
| before | amount | 218/258 | 0 |
| before | transaction_date | 185/217 | 41 |
| before | posting_date | 224/258 | 0 |
| before | description | 180/238 | 20 |
| after | amount | 257/258 | 0 |
| after | transaction_date | 213/217 | 41 |
| after | posting_date | 257/258 | 0 |
| after | description | 240/250 | 8 |

### Token lengths

Recommended sequence length: **8192** for both existing local Qwen tokenizers. Counts include system/user/assistant chat markers with thinking disabled.

| Tokenizer / split | p50 | p95 | p99 | Maximum |
| --- | ---: | ---: | ---: | ---: |
| 4b / train | 1515 | 3733 | 5388 | 7184 |
| 4b / val | 1618 | 3503 | 4626 | 4996 |
| 4b / test | 1527 | 3439 | 4110 | 5018 |
| 4b / ood_test | 1743 | 3514 | 4414 | 4868 |
| 9b / train | 1515 | 3733 | 5388 | 7184 |
| 9b / val | 1618 | 3503 | 4626 | 4996 |
| 9b / test | 1527 | 3439 | 4110 | 5018 |
| 9b / ood_test | 1743 | 3514 | 4414 | 4868 |

Tokenizer-only file hashes are retained in v32_results.json and tasks/manifest.json. These are actual builder counts, not estimated lengths.

### Review and provenance

Review sample: `reports/review_sample.md`; identities/target hashes: `reports/review_sample_index.json`; seed 2026102830. Parent review is pending.
New generation seed: 2026102832, derived alongside frozen household seeds. Frozen master/household/layer/split lineage is retained. Seeds do not guarantee bitwise PDF/OCR reproducibility.
Registration: main commit 7006f3c. Experiment sources remain uncommitted. Source freeze, generator plan hashes, renderer receipts, OCR engine/model hashes, export SHA256 inventory and run times are local.
The revised Tangerine table is a synthetic design adjustment. Its geometry/parser compatibility and the versioned installment verifier adapter need parent review. All 34 realism thresholds and the CER normalization are unchanged.
The full synthetic gate inventory, including OOD metadata and the one offending fictional OOD transfer description, informed generator repairs. These are development measurements, not an untouched OOD evaluation. Frozen split ownership is retained; the real holdout was never read.
Only the registered gates are assessed here; no real-bank accuracy, trained-model result or independent gold certification is claimed.

## 10. Expected vs actual

All eight registered automated gates met their measured conditions. Section 5 is unchanged. The selected OCR probe was diagnostic only; G1 uses the complete seeded capture population. Independent parent review of the 30 examples and the documented checker correction is pending; the implementation does not certify realism or reviewed gold.

## 11. Deviations and follow-ups

Before full generation: the paired 16-capture train-only probe measured 14.8889% -> 3.0274% content CER and 587/692 -> 688/692 printed amounts exact, zero wrong-resolved amounts. Date lexeme matches improved 225/252 -> 249/252. This is a selected diagnostic, not the population estimate. The corrected reference-inspired Tangerine card layout widens its transaction table and moves rates/legend to a separate page, preserving all fields; it is explicitly a revised synthetic layout, not a claim of matching an authentic issuer layout. Four bounded parser comparisons recovered 126/126 rows and all expected fields with zero mismatches after a metadata-product expectation correction. The native parser adapter recognizes the revised geometry; no realism threshold or CER metric changed.

The first 50-household probe was stopped after the unchanged funds checker rejected installment targets still marked with the legacy single-instruction contract. This was an integration error, not a defect in the old checker. `statement-window-2` now explicitly records bounded cumulative installment position/count; a separate verifier adapter recomputes that instruction, currency rounding, prior payments, future debt floor and source funds. Legacy statement-window-1 rejects installment fields. Scoped rechecks of the two first rejected IDs and the formerly infeasible calibrated basket passed on attempt 1 under the independent funds predicates. All 34 realism threshold rules remain byte-for-byte unchanged; the separately documented empty-account audit correction is described in section 1. Failed probe checkpoints are retained separately; no accepted release measurements are inferred from the stopped probe.

No independent realism approval is claimed. Parent review remains pending.

The first full candidate was stopped after h00018 failed PROFILE-FIT median ticket on all 20 attempts; spend and count were within band. Ephemeral aggregate-only diagnosis showed each of its six initial monthly baskets was already below the median band. Its independently sampled univariate count/spend/median targets were incompatible with the positive right-skewed basket, so changing transaction randomness could not fix them. The corrected parameter sampler rejects incompatible tuples, inside the original aggregate bands, before creating transactions. A metadata-only inventory found feasible bounded tuples for all 300 calibrated households, without exposing any profile values or bounds. Scoped h00018/h00001/h00009/h00496 rechecks passed on attempt 1 with the independent funds/interest/descriptor predicates. Zero-spend selected accounts are excluded from random purchase routing. The full restart uses a fresh helper-aware namespace; old checkpoints and source identities remain as failed-attempt evidence. Thresholds and section 5 are unchanged.

Before task generation: an additional v3.1 emitted-pair audit found a minimum of eight genuine emitted links, despite the known eligible-link minimum of ten. Legacy per-case sampling caps explain the additional emitted shortfalls. v3.2 strengthens G4 measurement to require both available and emitted genuine links >=12. The task adapter fills a sampling shortfall only from the same eligible deduplicated choices, retaining PairGuard, ambiguity, negative, hardness, budget and FX checks. At that point, an AST authoring receipt proved all other task code/constants, including LLM and categorizer generation, identical to v3.1; the later explicit summary-provenance release-name extension is recorded below. This is an explicit matcher sampling amendment to satisfy the stronger link guarantee; the serving, token, schema, task-assignment and frozen split contracts stay unchanged.


Final execution notes: R3 reached 33 PASS / 0 WARN / 1 FAIL, with a single third-party transfer truncated to INTERAC E-TRANSFER TO. The generator now keeps complete transfer phrases; all 1000 households were regenerated under a new source identity before media creation. No gate threshold was relaxed. Exact source snapshots and failed receipts remain local. The final task-dependent HARD-NEGATIVE-TIGHT gate was re-executed after export; the other 33 actual pre-task measurements were reused only after exact world/profile/checker input hashes were verified unchanged. The receipt explicitly records that scope. Rendering began with one worker; after the user clarified the machine-wide cap of four heavy processes and two per child, it resumed from verified receipts with two workers. Native threads remained one per worker; GPU OCR used a single process. Task generation also used two isolated household-shard workers with at most two pending shards, followed by the unchanged ordered merge. A pre-export source review extended the exact v3.1 summary-provenance release-name guard to v3.2; incomplete earlier task attempts were retained and rebuilt under new source identities. Prompts, labels, serialization and categorizer logic remain unchanged, as recorded by the scoped AST compatibility receipt. G6 also scans all twelve actual task split files for private/real references and verifies their merged-manifest hashes; the existing strict messages-only LLM export guard is unchanged. The first post-task finalizer stopped before rechecking because its identity allowlist omitted the original gate inputs _receipt.json and _schema.json. The corrected finalizer hashes the four known aggregate profiles and those two existing metadata files, requires the exact original pre-task identity, and retains the failed receipt before resuming. An early read-only verifier attempt retained three inherited shards; it was interrupted and rerun with two balanced shards for the two workers, without changing any comparison predicate. No new unit tests or full-project validation were run. The existing modified layout.py, scan.py and family template were preserved. Synthetic OOD metadata and the one fictional orphan descriptor informed repairs; this is not an untouched OOD evaluation. Frozen split ownership remains unchanged, and the real holdout was never read.
