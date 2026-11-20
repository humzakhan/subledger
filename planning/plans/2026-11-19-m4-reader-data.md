# M4: training data for tm-reader-9b

- Status: draft
- Written: 2026-11-19 by Sol (design sub-agent, task 6ab7e635)
- Builder roles and handoff are listed in section 8.
- Related: [NORTHSTAR](../../NORTHSTAR.md), [M3 plan](2026-11-19-m3-reading-bench.md),
  [components](../../docs/northstar/02-components.md), [acceptance](../../docs/northstar/03-acceptance.md),
  [privacy](../../docs/northstar/04-data-privacy.md), [lessons](../../notebook/what-failed.md)

## 1. Problem

M4 needs an auditable training corpus for Qwen3.5-9B + LoRA: reading raw statement
text, answering history questions through code tools, and routing categorization.
The v5.3 4B scored about 0.98 on fictional extraction but recovered 0 of 1,112
real rows (aggregate evidence: `STATUS.md`, `docs/northstar/02-components.md`).
Its fictional inputs exposed structured ISO dates and separate signs; real intake
exposes PDF/OCR reading order. Better synthetic scores alone cannot establish transfer.

Existing building blocks are useful source designs, not approved M4 data:
`src/finlab/synth/` has code truth, three templates, bounded rendering, variants
and evidence alignment; `experiments/llm-gen-v4/` has twelve fictional presets,
actual PDF/OCR inputs and code labels; `experiments/v53_full/build.py` imports
v52 and changes quotas dynamically. No historical export is accepted wholesale.

## 2. First principles

The reader sees the harness's raw extracted page text, instructions and only
state available at inference. Never give it truth JSON, pre-split transaction
fields, row-reference watermarks, answer sidecars or hidden layout IDs.
Code creates fictional truth first; rendering and extraction determine what is
visible. Code builds targets from truth plus supported evidence, not vice versa.
Retain raw lexemes and evidence; code interprets dates, signs and Decimal money.
Missing, ambiguous or destroyed information stays unknown, even when truth knows it.

Layout variation must change reading order, columns and continuation structure,
not just fonts or merchant names. History answers need executable queries over
fictional ledgers; the reader chooses tools and quotes code-computed results.
Neither reconciliation nor a valid schema proves a row is supported.

## 3. Decisions

| Decision | Frozen design intent |
| --- | --- |
| Reading inputs | Actual rendered-PDF text layer plus local OCR of degraded fictional PDFs using shared intake |
| Targets | Shared rows-v1 targets with raw date, amount, currency and sign evidence, explicit unknown reasons and provenance sidecars |
| Layout scope | At least 16 structural families after exclusions (12 train including f01–f04, 4 dev). Family aliases and derivatives count as one |
| Task mix | 60% reading, 25% history Q&A, 15% routing episodes by example count; report token shares separately |
| Language/product/currency | Balanced EN/FR, credit card/chequing and CAD/USD; cross all eight combinations rather than coupling FR to CAD |
| Teacher | None in initial build. No Claude/GPT outputs as targets, including inherited labels or final answers |
| M5 technique stance | SFT first; then rejection sampling with code-verified reconciliation and evidence checks; GRPO only if SFT plateaus below 0.87. M5 defines plateau, budgets and runs separately |

Reject structured-field inputs as the main reading task (v5.3 mismatch), copying
private layout statistics (real-derived), and training the reader as a replacement
categorizer (route to tm-cat/tm-gate). If a future teacher is proposed, require an
open-weight permissively licensed model, pinned revision/weight hash, licence and
output-use evidence, prompt hash and recorded role; code still owns numeric targets.
An exception requires a recorded amendment before generation, not silent substitution.

## 4. Scope and constraints

This assignment writes this plan only. No generation, rendering, OCR, inference,
paid API, tests, commits or pushes. No edits to ROADMAP or notebook files.
Never open `F:/projects/finance-models-data/private/**`,
`C:/Users/humza/Documents/Statements`, `experiments/fresh`, `experiments/v7`, or
`experiments/public_ledgers`. Source review here excludes those trees entirely.
Only public, permissioned inputs and hand-set fictional fixtures may train.
Real-derived aggregates, parameter tuning and copied prompts are also forbidden.
Public availability alone is insufficient licence evidence. No new internet collection
is part of this plan; any later acquisition needs its own scoped authorization.

Future build bounds: one renderer and one local OCR worker, no services/network
fetches, lazy OCR imports, allowlisted licensed assets, explicit output root,
immutable staging/publication. Cap 400 rows/statement, 12 pages, 20M pixels/page,
120M pixels/document, 120 seconds/render and 180 seconds/OCR document, 30 GiB
staging and 12 hours elapsed per generation job. Kill timed-out worker processes;
retain failure receipts. Stop at caps; do not silently drop hard cases.

## 5. Expected outcomes (pre-registered, do not edit after start)

These are proposed build targets, not observed counts or reader accuracy promises.

| Metric | Expected / falsification |
| --- | --- |
| Pilot before scale | 160 fictional statements + 80 ledger episodes; review 64 stratified input/target pairs; zero unresolved material defects before scale |
| Final corpus | 20,000 episodes: 12,000 reading, 5,000 history, 3,000 routing; 90/10 train/dev by episodes, assigned by groups first |
| Reading parents | 4,000 distinct statements; three episodes each; 3,600 train / 400 dev parents; native/OCR reading examples 50/50 |
| Reading windows | Aim for 50% single-page windows, 30% two-page continuation windows and 20% whole documents. Size or select parents to meet the mix under shared intake without truncation |
| Coverage | Each EN/FR x CAD/USD x card/chequing cell >=10% of reading parents; FX >=10%, multi-account >=10%, unknown-bearing >=10% of reading examples; slices may overlap |
| Integrity | 100% inputs and targets hash-linked; zero forbidden lineage, reserved-family overlaps, listed content hash or fingerprint overlaps, cross-split parent/ledger groups, unsupported resolved values or duplicate exports |
| Resource outcome | Complete within stated caps or fail visibly with partial inventory; total bytes/tokens unknown until built |

Failure of integrity or inability to produce raw extraction diversity falsifies
readiness. Missing quotas block scale handoff; record a deviation before any
revised build. M4 cannot predict whether SFT reaches the 0.87 reader bar.

## 6. Procedure

1. **Audit before reuse.** Review permitted code and docs. Publish
   `reports/m4/generator-audit.md` and a machine-readable inventory for M3 to use
   before its freeze. The audit can start before M4 data generation. Recursively
   enumerate every generator, template, vocabulary, noise rule, prompt, parameter
   and imported ancestor by path/hash; source = public / hand-set / real-derived,
   with evidence, reviewer, decision and blocked descendant hashes. Unknown
   provenance is unresolved and blocked until classified. Check: no missing node
   and no admitted descendant of a real-derived or unlicensed input.

   Initial source-review inventory below is a starting point, not a completed audit.

   | Component / evidence | Source classification to establish | Admission decision |
   | --- | --- | --- |
   | `synth/truth.py`, `scenarios.py`, `recipe.py`, `spec.py` | Hand-set candidate: numeric ranges, periods, products, scenario weights | Review every constant and ancestor before reuse |
   | `synth/layouts.py`, `templates/*.j2`, `render.py`, `assets.py` | Hand-set layout candidates; public font assets with bundled licence files | Three existing families do not satisfy 16-family target |
   | `synth/wording.py` built-ins and optional `WordingArtifact` | Hand-set candidate pools; external model/prompt lineage unresolved | Optional artifact disabled until audit; permission_note alone insufficient |
   | `synth/variants.py`; v4 `capture.py`, `ocr_backend.py` | Hand-set candidate noise presets; public OCR code/weights require licence hashes | Check parameter origins; no private error-profile fitting |
   | v4 `truth.py`, `names.py`, `layouts/`, `labels.py`, `build.py`, `release.py` | Hand-set truth/prompts + public places inputs claimed by README | Public name redistribution unresolved; row-reference-dependent labels unsuitable unchanged |
   | `lab/synth5/core.py:69,111,171-259`, README | Profile-driven account/category shares, amount quantiles, descriptor targets and repeat controls | Real-derived whenever supplied profile came from real statements; block such outputs, including aggregates |
   | `lab/synth5/author_lexicon.py`, legacy v5 lexicon prompts | Hand-set/general-knowledge claims; inherited author/model lineage unresolved | Quarantine inherited vocabulary/category targets pending origin audit; do not accept Claude/GPT targets |
   | `experiments/v5/realfull_cat2.py`, `realfull_match*.py` | Real-derived fitting/calibration explicitly documented in module docstrings | Exclude trained artifacts and fitted parameters; never import these paths into M4 |
   | v53 `pilot.py`; v53_full `build.py` -> v52 | Inherited dataset/prompt lineage unresolved; source-row retention and quota changes | Audit transitive code/docs only before any reuse; no old export admitted |
   | Prior v3.2 designs (notebook what-worked/what-failed, 2026-10-28) | Journal reports bank-specific geometry/OCR and aggregate calibration | Treat historical calibrated settings as blocked pending clean public/hand-set derivation |
   | New history templates, tool schema, routing fixtures and all prompts | Hand-set fictional definitions | Record exact files/hashes and review before generation |

   Code accepting a profile is evidence of a contamination route, not proof that
   every invocation was real-calibrated. No private profile or generated rows were
   inspected. Re-author blocked components from independent public/hand-set inputs;
   deleting source names or scanning output strings cannot clear their lineage.

2. **Freeze shared boundaries.** M3 owns and freezes
   `configs/reader/m3-exclusions-v1.json` before M4 generation. Pin its hash.
   The file lists family IDs and structural relatives with `role`
   (`seen_shared` or `unseen_reserved`), template/generator/noise-preset/
   question-template hashes, reserved vocabulary-pool hashes, all eval parent,
   derivative and ledger content hashes and structural fingerprints, and seed
   namespaces. It also lists bench-v1 `test` and `test_unseen_layout` parents,
   unseen layout families and seed. Wait for M3's frozen, reported rows-v1 to
   bench-json-1 adapter before building M4 data.
   Exclude only `unseen_reserved` families (f05–f08 and relatives, and
   reserved bench-v1 families). Include all four `seen_shared` families
   (f01–f04) in M4 train with fresh truth and M4-only seeds. Reuse approved
   shared family designs using their recorded design hashes. Keep reserved
   templates, generators, vocabularies, degradation presets, question templates,
   seed namespaces and eval content out of both M4 splits. The M3 custodian
   checks M4 structural fingerprints against reserved families and returns an
   aggregate gate receipt. Missing or changed exclusion pins block generation.
   Freeze M4 family, account/period, ledger, parent and derivative groups before
   augmentation. Keep transitive groups in one split. Schedule quotas by group
   and fail on insufficient groups. Deduplicate content and fingerprints while
   preserving legitimate repeated rows.

3. **Adopt contracts and clean fixtures.** Use M3-owned
   `schemas/reader/tools-v1.json` verbatim for `query`, `filter`, `aggregate`
   (per-currency sum, count, max, min, list), `money.reconcile`, `tm-cat` and
   `tm-gate`. Use the shared `ok|unknown|clarify` answer status and reason enum.
   Code computes every count, max and min. Use the shared trace and pagination
   bounds. Record M4 recipes and pins in `configs/reader/m4-data-v1.yaml`.
   Adopt `schemas/reader/intake-v1.json` and `schemas/reader/rows-v1.json`
   verbatim with M3 and M7. Pin extractor version and options, page separator,
   tokenizer, windowing and continuation-state schema. Use the whole document
   when input plus output fits 16,384 tokens and harness windows otherwise.
   Reading targets use visible evidence and continuation state available at inference.
   Pin prompts and chat template with M3.

4. **Build reviewed pilot, then bounded batches.** Truth -> PDF -> native/OCR intake
   -> page windows -> code targets. Vary debit/credit columns, signed amounts,
   transaction/posting dates, EN/FR decimal/group separators, wrapping, repeated
   headers, page breaks, multi-account sections and FX original/posted currency
   pairs. No synthetic row-reference labels in inputs; align actual evidence
   conservatively and retain alignment failures. Include absent, illegible and
   ambiguous fields and leave missing FX rates unknown. Preserve window boundary
   provenance and reject truncation. Review actual text/target pairs for shortcuts.
   Pilot parents belong to final frozen groups or are excluded, never recycled
   into a different split. Stop on unsupported labels before scale.

5. **Build fictional history and routing episodes.** Generate person/household and
   business ledger sequences from hand-set ranges. Run aggregates and reconciliation
   in code using raw-string Decimal money. Hand-set EN/FR question
   templates cover time filters, refunds, transfers, empty results, mixed currencies
   and follow-ups. Tool traces are deterministic state machines, not model prose.
   Training fixtures for tm-cat/tm-gate responses are explicitly simulated, with
   ambiguity, low confidence, ask/suggest-only and tool-error cases; no model calls
   or claims of measured gate calibration. The reader must obey tm-gate and not
   silently file after an ask decision. Check final numbers against independent
   recomputation, visible row support and trace/schema state transitions.

6. **Package and hand off.** Output immutable train/dev JSONL, truth/evidence
   sidecars kept separate, licence ledger and manifest. Record SHA-256 and bytes
   for each artifact; row/token counts, actual mix ratios by split/slice, seeds,
   group IDs, source snapshot, code/lock/renderer/OCR/font/model versions and hashes,
   prompts, exclusion/split/audit hashes, failures, reviewer and licence decisions.
   Licence ledger separates access, training and redistribution evidence (source,
   terms/version/hash, obligations, reviewer); unknown denies admission. Keep model
   training permission separate from permission to publish PDFs/fonts/data.

## 7. Acceptance gates

- Audit and licence closure: every admitted input classified and reviewed; zero
  real-derived inputs or Claude/GPT targets. Unknown or blocked lineage stops use.
- Isolation requires the pinned M3 exclusion file, zero reserved-family or ancestor
  overlap and zero overlap with any listed content hash or fingerprint. Include
  the custodian receipt. All f01–f04 families occur in train with fresh truth and
  M4-only seeds. Freeze M4 groups before augmentation and require zero cross-split
  content duplicates.
- Data integrity: all section 5 quotas met, valid bounded traces and supported
  targets; no hidden truth in model inputs. All rejected cases counted with reasons.
- Review: pilot's 64 pairs cover every family and required slice; independent
  reviewer checks visible support/semantics. Review is not runtime validation.
- Handoff: immutable hashes, sizes, licences and limitations complete. M5 waits
  for the frozen M3 bench and its own approved plan. **M5 cloud GPU work is halted
  until the user approves budget and access.** M5/M6 retain all NORTHSTAR bars,
  including ≥0.87 and local real evaluation.

## 8. Deliverables

This writing task: this plan only; return proposed board/journal text to root.
Future implementation delivers the M4 recipe with pins to M3-owned contracts
and exclusions, the complete audit/licence ledger, bounded generator/export
code, the frozen split manifest, corpus artifacts outside Git and
`reports/m4/data-report.md`.

### Ownership

- M4 builder is GPT Sol in a context separate from M3-public and unseen/sealed.
- M3-public builder is GPT Sol. The unseen/sealed builder is a separate GPT context.
- Root orchestrator Claude Opus owns integration, review, publication and sealed
  custody. Private local steps use Claude only (Opus labels, Haiku scores).

Effort is ≈300 agent wall-clock minutes. Allow 40 min for audit and contracts,
90–120 min for clean layouts (L), 60 min for extraction/windows/labels, 45 min
for history/traces and 50 min for packaging and review fixes. The critical path
runs from audit and shared contract freeze through layouts and evidence alignment.
Historical calibration is limited to one unlike task (90 min estimated, 47.5 actual).

Generation machine time and human review are separate, unmeasured; budget up to
12 hours/job, stop at resource caps. Workers report at 1.5x their estimate.
Main risks: inherited contamination, superficial family diversity, OCR information
loss, split coupling and synthetic tool shortcuts. Block contaminated lineage,
review structural families/raw inputs, preserve unknowns and report slice counts.

---

## 9. Results (filled after execution)

2026-11-19 Phase A by GPT-6.2 Sol. The source review classified 86 items across
315 pinned paths. Ten real-derived and 18 unresolved items are blocked. The
licence ledger records the six packaged font faces, M4's fictional fixtures,
blocked legacy inputs and Qwen/Qwen3.5-9B publisher terms at a pinned revision.
See the [audit](../../reports/m4/generator-audit.md),
[inventory](../../reports/m4/generator-inventory.json) and
[licence ledger](../../reports/m4/licence-ledger.md).

The Phase A renderer built f01–f04 as seen-shared and f09–f16 as train-only.
One smoke fixture per family rendered locally in WSL using the frozen Python
3.12.14 and WeasyPrint 70.0 environment. All 12 PDFs reopened, with 103 fictional
transaction rows across 15 pages. Native text and raster previews were inspected.
The f01–f04 structural descriptors and their canonical hashes matched M3's
concurrent public design code. The run produced smoke-only receipts and fixtures.
The independent data review and M3 custodian approval remain pending.
See the [layout handoff](../../experiments/reader/m4/README.md) and
[smoke receipts](../../reports/m4/phase-a-smoke.jsonl).

## 10. Expected vs actual

| Metric | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| Train layout coverage | 12 train families, including f01–f04 | 12 smoke-rendered with M4-only smoke keys | Phase A complete. Reserved-family check pending. |
| Source inventory and licences | Audit and permission evidence before pilot | 86 audited items and six verified font faces. Legacy inputs quarantined. | Phase A complete. Phase B admission and review pending. |
| Corpus, pilot and coverage | Section 5 | Deferred to Phase B | Pending |
| Integrity and resources | Section 7 and job caps | Single-worker smoke only | Corpus gates pending |

## 11. Deviations and follow-ups

- The user split implementation into Phase A and B. Phase A rendered 12
  smoke-only fixtures and stopped before the registered 160-statement pilot.
  The 4 dev families, final recipe, OCR, alignment, executable tool targets,
  pilot, bulk generation and release gates are Phase B work. The registered
  quotas and contracts are unchanged.
- M4 projects the four public M3 structural records into its own renderer.
  It uses independently authored wording, M4 seed namespaces and its own
  pagination. The custodian verified all four reusable design pins. Journal
  and Now-board text go to the parent for integration.
- The native Windows Python renderer lacked a Pango/GLib library. The smoke used
  the local WSL Ubuntu stack with the project's locked dependencies installed
  offline. No package or lock changes were needed.
- M3 froze the [exclusion file](../../configs/reader/m3-exclusions-v1.json)
  at SHA-256 `32506ac701417ed3a1c7188a66e088a5cad656712d3d46ebb4a9afb6d77c7493`.
  The [custodian rerun](../../reports/m3/sealed-overlap-receipt.json)
  verified the public pins and found one prohibited structural relative among
  the 12 Phase A layouts and 12 smoke fixtures. Admission is **BLOCKED**.
  Retire M4 layout `f09` and avoid grouping the primary transaction register
  into activity-day blocks. Submit the replacement for custodian review.
- Phase B also needs the final M3 contract pins and rows-v1 legacy adapter
  evidence, the M4 licences and split pins, and both the structural and content
  overlap checks for the planned corpus. The [handoff](../../experiments/reader/m4/README.md#phase-b-handoff)
  records the exact inputs and order.

## 12. Phase B gate 2 handoff

The [M4 recipe](../../configs/reader/m4-data-v1.yaml) freezes 12 train and
four dev families, group allocations, source and licence decisions, native
and OCR policy, and independent M4-only namespaces and degradation settings.
The reading pilot allocation is 10 statements per layout. Pilot parent and
ledger groups have their own namespaces and are excluded from the final corpus.
The 90/10 final episode allocation remains frozen.

`f17` replaces `f09` with product-aware debit and credit registers. `f18`
replaces the date-cell `f15` calendar with one tile per transaction, placed in
posting order. The `f14` balance appendix remains secondary. All four shared
design pins and the verbatim M3 contracts are bound in the recipe.

The [admission request](../../reports/m4/admission-request.json) records the
16 planned layout structures and 12 native smoke fixtures (144 rows across
17 pages). Independent workers reproduced 12/12 PDF byte hashes and all
12 truth and normalized-intake fingerprints on WSL Ubuntu with Python
3.12.14, WeasyPrint 70.0 and pdfplumber 0.11.10. The renderer fixes creation
metadata and embeds whole verified fonts. Repeatability across render stacks
remains unmeasured. The recheck belongs to the custodian. M3 refreshed the
working exclusion file during gate 2. The smoke used the requested SHA from
`9b0694e`, verified byte for byte. The normal smoke entry point rejected the
working-file mismatch before creating output. Reconcile the frozen pin with
the custodian's active exclusion version before a pilot.

The 160-statement pilot and 80 ledger episodes remain pending. Exact OCR
weight and dictionary terms, training truth and vocabulary, the shared
rows-v1 output prompt, and history and routing fixture pins remain approval
gates. The [licence ledger](../../reports/m4/licence-ledger.md#phase-b-gate-2-decisions)
records the known uses and denies unknown ones.
