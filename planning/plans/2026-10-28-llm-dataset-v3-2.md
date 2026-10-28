# LLM statement dataset v3.2

- Status: registered; implementation pending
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

Pending.

## 10. Expected vs actual

Pending; section 5 remains immutable.

## 11. Deviations and follow-ups

Pending. No independent realism approval is claimed.
