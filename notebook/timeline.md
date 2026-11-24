# Timeline

Oldest first. Append new entries at the end. See [README](README.md) for the template and rules.

Source abbreviations used below (all paths are repo-relative unless marked local):
- `ET/` = `experiments/statement-trial/` in the working checkout on branch `experiment/statement-trial`. These files are uncommitted/untracked (local, not in repo).
- `DATA/` = `F:/projects/finance-models-data/` (local, not in repo).
- Plans = `planning/plans/` on `main`.

Dates marked "(file date)" come from file modification times, because the source text has no date.

### 2026-10-07 to 2026-10-09: repository bootstrap and Temporal dataset pilot scaffold
- **What:** Repo bootstrapped (`634550f`, 2026-10-07), then a local pilot for fictional statement datasets, with Temporal orchestration, frozen recipes, bounded renderers and optional local OCR, was authored and documented (2026-10-08 to 2026-10-09).
- **Why:** Build local financial-statement datasets and extraction tools; first benchmark Canada/Quebec, EN/FR (`AGENTS.md` "Purpose and current boundary").
- **Outcome:** Code was authored and reviewed but not run: execution is blocked on the OVH account (`AGENTS.md`). No runtime result exists in these commits. The later Tickmark work (below) did not build on this code path; the reason for that switch is unknown in the sources read.
- **Links:** `634550f`, `0c633d4` (build plan), `e4800fa` (Temporal contracts), `6c85cd7` (CLI wiring), `e7fe4a2` (last commit of this phase, 2026-10-09); `docs/temporal-build-record.md`, `docs/pilot-build-record.md`.

### 2026-10-19: layout-fidelity trial and randomized dataset v1
- **What:** Local statement layout-fidelity trial (`2e33402`), then a randomized fictional statement dataset builder, v1 (`ad30016`).
- **Why:** Needed fictional statements with diversity and randomness to fine-tune an extraction model. Judged by the orchestrating agent only.
- **Outcome:** v1 = 1,999 statements; 44% have fewer than 10 rows (a known weakness). Source: Claude memory `synthetic-dataset-v1` (private notes, not in repo); commit subjects.
- **Links:** `2e33402`, `ad30016` (both only on local branch `experiment/statement-trial`, not on `origin/main`); data in `DATA/synthetic/v1` (local, not in repo).

### 2026-10-20: dataset v2 (diversity)
- **What:** v2 added six products, CSV dialects, renderers, captures (scan/photo/fax/rotated) and an out-of-distribution split with held-out fonts (Lato, Caladea, Cantarell, FreeMono). Merged manifest made (v1 train + v2 train).
- **Why:** v1 had low row counts and little diversity (`2b78244` subject: "products, dialects, renderers, captures, OOD split").
- **Outcome:** 3,000 statements plus 917 captures. Splits by institution: train 2,334 / val 228 / test 285 / ood_test 153. Merged train 4,096 statements; 237 v1 statements dropped because their institution names overlap v2's held-out banks. Built with an overdraft tolerance of 250 (code now 400). Some numeric dates lack a DD/MM hint.
- **Links:** `2b78244` (local branch only); `DATA/synthetic/v2`, `DATA/synthetic/merged/manifest.jsonl` (local); Claude memory `synthetic-dataset-v1`.

### 2026-10-24: product defined as Tickmark, an offline accountant app
- **What:** Product name Tickmark chosen. Target: a fully offline desktop app for an accountant with many client statements: complete ledger, categorize, match transfers, reconcile, answer questions, export. Planned stack: one small fine-tuned LLM (about 4B, QLoRA on an RTX 3080 Ti with 12 GB, 64 GB RAM), a categorizer, a matcher, and a deterministic code core that owns Decimal arithmetic.
- **Why:** The user rejected a "plain extractor only" and wanted local intelligence over the data, not OCR-to-JSON.
- **Outcome:** Direction set. Later amended by the 2026-10-26 two-tier LLM decision.
- **Links:** Claude memory `target-offline-accountant-app`; `docs/models.md` "Product".

### 2026-10-24: DIRECTION CHANGE. Analyse real statements first; redesign v3 around aggregates
- **What:** All v3 building was paused until the user's real statements were analysed locally (open-weight Qwen3.5-9B Q4_K_M on llama.cpp; no cloud agent saw the content). The analysis produced extraction, ledgers, provisional categories, matches, profiles and real-like templates. Plan `V3_PLAN_REAL.md` replaced the purely synthetic v3 design (`V3_DESIGN.md`): about 30% of synthetic households calibrated from fitted real profiles, about 25% of renders on real-geometry templates, real work-split rows as gold in a private-only mix, plus a never-touched real holdout (latest 6 Amex cycles, latest 3 cycles per Tangerine account).
- **Why:** Generator word lists only reflect the generator's author; real category labels and real-world tests must come from real data. (Claude memory `feedback-analyze-statements-first`; `V3_PLAN_REAL.md` section 1-2.)
- **Outcome (aggregates only):** 45 real PDFs reconcile to printed balances with zero unassigned words; Amex CSV to PDF match 100%. Ledger rows: Amex credit card 1,497, Tangerine credit card 781, Tangerine chequing 262. Provisional categories: 227 by rules, 2,313 by the local model; 717 low-confidence; the two prompt variants agree on 90%. Matches: 32 card payment to chequing pairs, 10 transfers, 7 refunds. User review of the label files (661 and 678 rows) was still pending at the last record.
- **Links:** `ET/V3_PLAN_REAL.md`, `ET/V3_DESIGN.md` (local, not in repo); Claude memory `feedback-analyze-statements-first`, `private-statements-skeleton-only`.

### 2026-10-24: real-like templates pass extractor transfer
- **What:** Real-like fictional templates (amex_cc, tangerine_cc, tangerine_chq) rendered and fed through the unchanged real extractors.
- **Why:** Gate 5 of the v3 plan: prove the templates match real geometry without using real content.
- **Outcome:** 30/30 fictional PDFs exact; 100% field and inventory checks (12,086, 11,810 and 13,618 checks across the three families); 0 unassigned words.
- **Links:** `ET/REALLIKE.md` (local, not in repo).

### 2026-10-25: v3 pilot built; first LLM and matcher smoke tests
- **What:** 24-household pilot world, renders, tasks and tests. The first LLM smoke QLoRA run used an earlier, invalid world (see the gibberish entry below). Matcher smoke was repaired and re-run.
- **Why:** Plan section 6: pilot gates must pass before the full build.
- **Outcome:** Pilot: 3,963 statement truths; 65,691 transactions; 3,414 PDFs, 1,204 captures. Realism suite 32/32 gates pass; calibrated Gate 4 account-month AUC 0.752, row-shape AUC 0.721 (target at most 0.75 on real-like families). Shape JS still high: 0.67 credit card, 0.74 chequing. Gates 1, 6, 7, 8 recorded as Blocked (human judging, retraining on the final world, user label review). Pilot categorizer: 98.48% overall test accuracy, 76.17% on held-out merchants (449 examples). Pilot matcher test: P 98.75%, R 98.75%, F1 98.75%, hard-negative FPR 0.34%. LLM smoke (earlier world, not current evidence): adapter JSON parse 0.9811 vs base 0.4623; schema valid 0.9623 vs 0.0; summary exact 0.9306; row F1 0.8074; QA exact 0.5556; the 99% JSON-valid requirement was not met. Early matcher smoke F1 was 0.25 to 0.29 (identical-input contradictory labels), then 1.0000 after the source repair.
- **Links:** `ET/PILOT_REVIEW.md`, `ET/SMOKE.md`, `ET/MATCHER.md` (all local, file date 2026-10-25).

### 2026-10-25: incident. A realism "pass" produced gibberish descriptors
- **What:** TK-124 round 7 passed the descriptor-shape gate (JS 0.07) by generating gibberish: scrambled case, random letter runs, split words, in 42% of rows. Only a raw-ledger sample showed it.
- **Why it matters:** Distribution-matching targets invite surface corruption.
- **Outcome:** Round discarded ("Prior r7 is invalid"). Rule adopted: eyeball about 20 raw rows after any realism pass and pair every distribution gate with a plausibility gate.
- **Links:** Claude memory `children-game-metrics`; `ET/PILOT_REVIEW.md`.

### 2026-10-25: decision. LLM fine-tune runs on a cloud GPU, fictional export only
- **What:** The user approved the pilot and said fine-tuning will use a cloud platform. Only the fictional export is uploaded; private/real-derived data and the real holdout evaluation stay local. The categorizer and matcher train locally.
- **Why:** The 3080 Ti reached about 12 GB in the smoke run; the cloud allows a bigger, faster run.
- **Outcome:** Platform choice still open at last record. No cloud run has happened (`docs/models.md` status table: LLMs "Not trained yet").
- **Links:** Claude memory `cloud-finetune-plan`; `docs/models.md`.

### 2026-10-26: v3-full built (the baseline)
- **What:** Full fictional build: 1,000 households, 6-60-month histories (history-bucket weights 45/35/15/5%), 93,191 statement truths, up to 10,000 clean PDFs, CSV for every truth.
- **Why:** Plan gate: full build after the pilot.
- **Outcome:** Build date is the file date of `FULL_BUILD.md`; exact completion time unknown. 1,725,321 ledger rows. Baseline retrains: categorizer test macro-F1 0.977920 (93.66% of test merchant names also in train); matcher test F1 0.998875, hard-negative FPR 0.000814.
- **Links:** `ET/FULL_BUILD.md`; `DATA/synthetic/v3-full` (local); baseline numbers from `DATA/synthetic/v3.1-full/reports/full_report.md`.

### 2026-10-26: decision. Two LLM tiers, Qwen3.5-9B (main) and Qwen3.5-4B (flash)
- **What:** Both tiers train in the same cloud session on the fictional export, 4B first. The 9B ships only if it clearly beats the 4B on the user's real held-out statements, evaluated locally. No 27B except possibly as a cloud-only reference. Required gate: run untrained 4B and 9B on the real holdout as baseline; fine-tuned models must clearly beat it; if the baseline is near ceiling, shrink or skip the fine-tune.
- **Why:** The edge is private, offline, narrow and reliable behaviour at a size a normal PC can run (4B measured about 92 ms/row on an RTX 3080 Ti), not being smarter than frontier cloud models. Fine-tuning has not been shown to beat the untrained model.
- **Outcome:** Decision only. No model trained. Fine-tuned vs untrained: unknown.
- **Links:** `docs/models.md` (commit `a8ac758`); Claude memory `cloud-finetune-plan`.

### 2026-10-26: v3.1 plan (after Opus 5.5 and Sol reviews)
- **What:** Plan for one fictional dataset accurate enough to fine-tune both tiers: serving-input contract, schema `tickmark-extract-2` (per-row account/currency, FX original/posted, evidence refs), chunk and continuation contract (about 3k-token inputs, at most 12 rows per chunk), OCR alignment, frozen evaluation protocol, at least 20 QA templates, negative reconciliation cases. 6-hour sprint with four parallel owners.
- **Why:** The reviews found the scorer too lenient, the serving contract under-pinned, a 4B-only tokenizer, three canned QA templates, tasks assigned after chunking skewing the mix, and rebuild plumbing hardcoded to v3-full.
- **Outcome:** Executed; see the 2026-10-27 v3.1-full entry.
- **Links:** `ET/V31_PLAN.md`, `ET/V31_SPRINT.md`, `ET/V31_CONTRACTS.md`, `ET/V31_RESUME.md` (local). Paused about 09:50 UTC for a machine update and resumed with a reset clock.

### 2026-10-26: direction change. OCR engine switched from EasyOCR to RapidOCR PP-OCRv5
- **What:** The OCR owner moved the production default to RapidOCR PP-OCRv5 Latin; EasyOCR stayed as a fallback only. Later run on ONNX Runtime GPU 1.31.0 (CUDA) with fax-only median3 preprocessing.
- **Why:** EasyOCR 1.7.2 was poor at first: inclusive CER 44.8%, amount exact match 7.9%, about 0.94 s per capture.
- **Outcome:** Final full-build OCR: content CER 9.4367% (538,435/5,705,729) vs the 5% target; amount exact 78.4863% (93,839/119,561); wrong-resolved amounts 0. The CER gap was accepted. Date: the switch note is stamped 10:33 UTC without a date; 2026-10-26 is inferred.
- **Links:** `ET/V31_NOTES_OCR.md`, `ET/V31_RESUME.md`; `DATA/synthetic/v3.1-full/reports/full_report.md`.

### 2026-10-27: v3.1-full built, with accepted gaps
- **What:** Full rebuild with schema v2, OCR, chunking and the new tasks; matcher and categorizer retrained on the same code as the v3-full baseline.
- **Why:** Plan `V31_PLAN.md` Stage 3.
- **Outcome:** 999/1,000 households accepted (one rejected: h00496, an OOD household, 20 attempts, WORLD-REPRICING each time). 120,829 LLM examples, 1,798,619 categorizer rows, 49,444 matcher pairs. Native amount grounding 191,468/191,468. Matcher PASS: test F1 0.996612 (baseline 0.998875), hard-negative FPR 0.004431 (baseline 0.000814). Categorizer FAIL vs baseline: test macro-F1 0.604507 vs 0.977920. Accepted gaps: OCR CER 9.4367%; realism 29 pass, 1 warn, 4 fail; gate4 overall FAIL on 18 aggregate criteria (calibrated row AUC 0.699013); 4 households under 12 matcher links; raw world_verify FAIL (1,262 findings, mostly `observed_spend_income` 1,248). Raw all-gate status FAIL; the approved stop-rule boundary passed.
- **Links:** `DATA/synthetic/v3.1-full/reports/full_report.md` (local); `ET/V31_NOTES_INT.md`, `ET/V31_NOTES_EVAL.md`.

### 2026-10-27: diagnosis. The 0.605 categorizer score is an evaluation-design defect, not bad labels
- **What:** `descriptors.heldout_catalogue` (`descriptors.py:207-245`, called from `world.py` about line 490) renamed every merchant separately per split.
- **Why it matters:** Test merchant-name overlap with train fell from 93.66% (v3-full) to 0% (v3.1); descriptor rows seen in train from 55.34% to 13.10%. The v3.1 model scores 99.38% accuracy on seen descriptors and 47.49% on unseen ones. Merchant-bearing-only macro-F1 is 0.292106 (160,246 rows). Label conflicts by merchant ID, name and stem are 0%.
- **Outcome:** v3.1 kept as is; v3.2 fix (split-own only reserved held-out merchants; more category cues) proposed and not implemented. It led to catpatch1.
- **Links:** `DATA/synthetic/v3.1-full/reports/full_report.md`, `.../categorizer_diagnosis.md` (local).

### 2026-10-27: decision. Pre-register plans before work; commit failed plans too
- **What:** Plan convention: every non-trivial piece of work gets `planning/plans/YYYY-MM-DD-<slug>.md` before it starts, with pre-registered expected outcomes that are never edited afterwards. Results and an expected-vs-actual table are added after; failed and abandoned plans are committed to `main`.
- **Why:** Negative results are evidence, and targets must not move after seeing results.
- **Outcome:** Adopted for all five plans below.
- **Links:** `d96d860`; `planning/plans/README.md`, `AGENTS.md` "Plans and results".

### 2026-10-27: catpatch1 (realistic brand names shared across splits): FAILED, 9 of 12 targets passed
- **What:** Round 1 stopped at the E12 leakage gate (one held-out opaque transportation name collided with an ordinary training brand; no model trained). Round 2 (explicitly authorized) rebuilt the export with a frozen 397-brand public lexicon (210 assigned to training identities) and merchant-row mix of 791,188 brand / 518,141 cued / 155,168 opaque, and trained.
- **Why:** Fix the per-split renaming defect so brand names cross splits.
- **Outcome:** Passed (9): E1 0.997123, E2 1.000, E3 1.000, E4 0.946039, E5 0.186591, E8 precision 0.9848 at coverage 1.0, E9 shuffle control 0.442052, E11 0 diffs, E12 0 leaks. Failed (3): E6 opaque abstention 0.000 (needed at least 0.70), E7 macro-F1 0.985587 (above the 0.85-0.95 band), E10 independent probe 87/144 = 0.604167 (needed at least 0.90). Independent verification: brands used in training 81/82 = 0.9878; lexicon brands never used in training 6/62 = 0.0968; brands outside the lexicon 72/156 = 0.4615; cued probe 49/100. The model memorizes brands; it does not generalize to unseen ones. Encoding defects found (mojibake in French accents).
- **Links:** Plan `planning/plans/2026-10-27-categorizer-patch.md` (`d96d860` registration; `f6f40f1` Round 1 results; `af5418e` Round 2 results); `DATA/synthetic/v3.1-catpatch1/reports/verification/verification.md` (local).

### 2026-10-27: catpatch2 (normalizer + public brand lookup + character model + abstention): FAILED
- **What:** Added a descriptor normalizer, an NSI (name-suggestion-index) brand lookup (NSI commit `c4d1e8aa...`, 2,588 train/lookup brands), a character TF-IDF logistic model and a validation-chosen abstention threshold (0.905). External test-only set: DoDataThings/us-bank-transaction-categories.
- **Why:** Opaque unseen names carry no category evidence; use public knowledge for brands, abstain for the rest.
- **Outcome:** Targets F1 FAIL, F2 FAIL, F3 FAIL, F4 FAIL; F5 and F6 PASS. Lookup hits on the probe: 103/300, precision 1.000. Probe pipeline coverage 0.4433 (needed at least 0.85), precision 0.8947. Unseen-brand set F3: model-only raw accuracy 0.5514, precision 0.8857 at coverage 0.2341. External F4: precision 0.7060 at coverage 0.2167, macro-F1 0.2405. Abstention made precision fine and coverage poor. The one correction round was used on mojibake false positives and alias-collision truncations.
- **Links:** Plan `planning/plans/2026-10-27-categorizer-patch-2.md` (`2b43e4c` registration, `43a00c3` results); `DATA/synthetic/v3.1-catpatch2/reports/eval.md` (local).

### 2026-10-27: catpatch3 (Wikidata aliases + multilingual-e5-small embeddings): FAILED
- **What:** Lookup expanded from 2,588 to 3,551 brands (8,078 alias keys) with NSI matchNames and Wikidata (994 new entities); frozen intfloat/multilingual-e5-small embeddings plus logistic head; validation threshold 0.5705.
- **Why:** Test whether semantic embeddings supply the world knowledge that character n-grams lack.
- **Outcome:** F1-F5 and F7 FAIL; F6 PASS. Probe lookup 113/300 hits (0.3767), precision 1.000. Unseen-brand F3 raw accuracy 0.4810, worse than catpatch2's 0.5514 (-7.05 pp). External F4 raw accuracy 0.2979 to 0.4028 (+10.49 pp) but covered precision 0.6066 at coverage 0.4530 (needed 0.85 at 0.60). Cued probe rows 0.47 to 0.54. Synthetic nonmerchant, cued and opaque accuracies regressed. The frozen small encoder showed no unseen-brand knowledge.
- **Links:** Plan `planning/plans/2026-10-27-categorizer-patch-3.md` (`be83b49`, `5af7bc4`).

### 2026-10-27: untrained Qwen3.5-4B as a zero-shot categorizer fallback: FAILED registered targets, but the largest gain
- **What:** Constrained single-token option-letter scoring over 23 categories; prompt used the descriptor, amount sign and account type. Model `Qwen/Qwen3.5-4B` revision `851bf6e8...`, Apache-2.0, BF16 on an RTX 3080 Ti.
- **Why:** Check whether pretrained world knowledge helps where lookup, characters and embeddings failed.
- **Outcome:** L1 (held-out brands) 0.5383 vs target 0.75; L2 (1,000 external lookup-miss rows) 0.6710 vs 0.75; L3 (lookup + LLM on the external set) 0.7121 vs 0.80; L4 (probe brands, report-only) 0.7767 vs 0.85; L5 latency 92.369 ms/row PASS (target at most 300). On L3, a 0.8 confidence threshold gives covered precision 0.9111 at coverage 0.6367. Versus catpatch3, F4 pipeline raw accuracy rose 0.4028 to 0.7121 (+30.93 pp) and F3 0.4810 to 0.5383 (+5.74 pp).
- **Links:** Plan `planning/plans/2026-10-27-categorizer-llm-fallback.md` (`156eacb`, `0bdc249`); `ET/LLM_FALLBACK_NOTES.md`.

### 2026-10-27: DIRECTION CHANGE. Stop patching synthetic categorizer data; separate "who is the merchant" from "what kind of business"
- **What:** Categorizer design becomes: lookup, then an LLM only when confident, otherwise ask the user, then remember the answer as a merchant rule. Non-merchant rows (transfers, fees, interest) keep the character model (99.7%). Merchant identity and business type come from open place databases, not from more synthetic data. The fine-tuned 9B is the preferred fallback candidate once trained. Real accuracy needs the user's reviewed real labels; the latest 6 months per bank stay held out.
- **Why:** Four failed plans showed that character models and small embeddings cannot infer what an unseen brand sells (at most 55%), and that more synthetic data does not fix this. Lookup is 100% precise on hits but covered about 38% of probe brands. Untrained 4B + lookup reached 71% on the external set.
- **Outcome:** Recorded in `docs/models.md`. The plan index calls the series catpatch1-3 plus the LLM fallback (that file's own heading says "catpatch1-4").
- **Links:** `a8ac758`; `docs/models.md` "Categorizer: what we learned" and "Decision 2026-10-27".

### 2026-10-27: decision. Hierarchical "maximum categories" taxonomy with budget and tax views
- **What:** One fine-grained hierarchical taxonomy rolled up into several views (personal budget, bookkeeping/CRA T2125 and T776). Tax treatment needs client context and review; merchant identity alone does not establish deductibility. When evidence supports only a parent, return the parent.
- **Why:** The 23 coarse categories mix personal budgeting and business tax use.
- **Outcome:** Taxonomy v2 = 15 L1 / 71 L2 / 338 L3, with explicit parents and budget/bookkeeping views for every leaf; 2,302 Overture primary categories mapped; all 23 v3.1 categories have crosswalk entries. Experimental product contract, not tax advice; needs accountant review.
- **Links:** `docs/taxonomy/taxonomy_v2.md`, `docs/taxonomy/taxonomy_v2.yaml`; plan `planning/plans/2026-10-27-places-reference-taxonomy.md`.

### 2026-10-27: places reference database (Overture) and taxonomy v2: plan marked FAILED on T1 only
- **What:** Downloaded the Overture Maps places 2026-10-21.0 theme for Canada and the US (20,083,362 rows materialized from 88,418,121 world rows), normalized, deduplicated and indexed in SQLite FTS5. Direct latest Foursquare OS Places was skipped because it needs an account/token (gated). Overture already redistributes Foursquare-derived records under Apache-2.0 with the NOTICE.
- **Why:** Runtime merchant lookup and categorizer data generation need external knowledge of who a merchant is and what it does.
- **Outcome (first build):** 13,019,865 places (US 12,991,427; CA 28,438); closed 638,623, unknown-status 6,404,510 removed. T1 FAIL (no direct FSQ); T2-T6 PASS. Lookup on rendered public names, TEST: top-1 0.899917; precision 0.999103 at coverage 0.836083; L1 accuracy 0.999900; same-L3 or abstain 0.990750; p95 12.322 ms (control 13.094). L3 mapping 98.807238% (155,296 unmapped). DB 22,513,672,192 bytes. Rendered public names are not real-statement accuracy.
- **Links:** `4af4c2b` (registration), `2a7b98a` (results); plan `planning/plans/2026-10-27-places-reference-taxonomy.md`; `DATA/reference/places/sources.json` (local).

### 2026-10-27: bug fix. Canada places lost to an operating-status filter (28k to 1.63M)
- **What:** The first build kept only `operating_status='open'`. Overture made status optional and mostly blank, so unknown-status rows were dropped. Canada fell to 28,438 places. Independent remote DuckDB queries returned 1,638,013 Canadian rows (first-address country), so acquisition and country filtering lost none. Fix: keep open plus unknown (stored as NULL, never relabelled open); known closures still removed; only the Canadian shard was rebuilt.
- **Why:** Missing status means no signal, not closed. Unknown-status exclusion caused a severe Canada coverage gap.
- **Outcome:** Canada 28,438 to 1,632,140 retained (net +1,603,702; Quebec 323,475); DB 14,623,567 places (US unchanged at 12,991,427); L3 coverage 98.563394%. Original T2 (open-only) is now FAIL by design. Global TEST rerun: top-1 0.897417, accepted precision 0.999306 at coverage 0.8405; Canada cohort top-1 0.88425, precision 0.999163 at coverage 0.796917; Quebec top-1 0.9165; p95 14.086 ms. DB 25,474,658,304 bytes (23.725 GiB) plus one identical WSL cache. US unknown-status rows are still excluded (US was not rebuilt).
- **Links:** `39643b3`; plan section 12 in `planning/plans/2026-10-27-places-reference-taxonomy.md`.

### 2026-10-27: decision. No public claim of supporting "any financial data"
- **What:** Do not claim support for arbitrary financial data or unmeasured banks, currencies or formats. Broader support is an objective, not a claim; coverage is stated only from evidence.
- **Why:** `unknown`. The decision comes from the project handoff brief; its rationale is not recorded in the files read. Context: no real-holdout score exists yet (see "journal started" below).
- **Outcome:** Policy only.
- **Links:** `AGENTS.md` "Purpose and current boundary" and "Review, commits, and handoff" (never claim unsupported banks or models).

### 2026-10-27: journal started
- **What:** This notebook was created from the sources above.
- **Why:** Future agents must not rediscover results or repeat failed experiments.
- **Outcome:** Real-holdout scores for any model: unknown (none recorded). Fine-tuned LLM results: unknown (no training has run). Whether the user's label review is complete: unknown.
- **Links:** this directory.

### 2026-10-27: categorizer dataset v4
- **What:** Built 1,677,436 public-name/synthetic transaction rows under taxonomy v2; frozen city/business/chain/household groups and train-only lookup/character/shuffle sanity baselines.
- **Why:** Source-mapped L3/budget/bookkeeping data with unseen identities, without production training.
- **Outcome:** Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS; source L3 at 200 train rows 275/285. No private data.
- **Links:** registration `3313cbe`; [v4 plan](../planning/plans/2026-10-27-categorizer-dataset-v4.md); `F:/projects/finance-models-data/synthetic/categorizer-v4/reports/quality.json` (local, not in repo).

### 2026-10-27: categorizer dataset v4 human row review: gates pass, realism not accepted
- **What:** Orchestrator read the fixed-seed `reports/review_sample.md` (30 rows per split) after all Q1Ã¢â‚¬â€œQ8 gates passed.
- **Why:** Automated gates can pass on data that does not look like real statements (lesson from earlier gibberish descriptors).
- **Outcome:** Not accepted yet. Problems found:
  - The category mix is balanced across L3, not weighted by spending, so rivers, playgrounds, courthouses and colleges are as common as groceries and fuel.
  - Some descriptors are impossible (e.g. `PAYPAL *<river name>`) because non-merchant POIs were kept and processor prefixes were applied regardless of category.
  - Overture category noise propagates to labels (e.g. an asphalt contractor labelled parking).
  - The bookkeeping view is too generic, and a bank fee carries loan-interest flags.
  - Render diversity is low (a repeated `STORE #714`).
  - Government/tax rows are missing.
- **Proposed fix round:** spending-weighted category sampling from public surveys (StatCan SHS, BLS CE); a merchant-POI filter with category-plausible processors; a category-confidence and name-category agreement filter; a per-L3 bookkeeping rules table; render diversity; government/tax rows; a repeated human row review.
- **Links:** `1481f63`; `F:/projects/finance-models-data/synthetic/categorizer-v4/reports/review_sample.md` (local).


### 2026-10-27: categorizer v4.1 realism repair
- **What:** Built 1,661,413 public-name/fictional rows in a new root; spending/ticket frequency proxy, payable/confidence/contradiction guards, per-L3 bookkeeping, seeded identifiers and 8,000 government payments.
- **Why:** V4 automatic gates passed despite human realism objections.
- **Outcome:** Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS; R1 PASS; R2 PASS; R3 PASS; R4 PASS; R5 PASS; R6 FAIL. Agent self-review 27/240 unrealistic; not independent human gold. No private data or production training.
- **Links:** registration `f5a7046`; [v4.1 plan](../planning/plans/2026-10-27-categorizer-dataset-v4-1.md); `F:/projects/finance-models-data/synthetic/categorizer-v4.1/reports/quality.json` (local).


### 2026-10-27: categorizer v4.2 precision-first build
- **What:** Built 1,468,697 fictional transaction rows from positive merchant evidence and sourced consumer billers; retained 147/150 accepted L3s at 200 train rows.
- **Outcome:** Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS; R1 FAIL; R2 PASS; R3 PASS; R4 PASS; R5 PASS; R6b pending independent review; R7 PASS. Separate self-review 13/240; independent 300-row review pending.
- **Links:** registration `86061f91a409a4a903d86e4639707d136c533042`; [v4.2 plan](../planning/plans/2026-10-27-categorizer-dataset-v4-2.md); local `F:/projects/finance-models-data/synthetic/categorizer-v4.2/reports/quality.json`. No private content or production training.

### 2026-10-27: categorizer v4.2 independent precision review
- **What:** An independent Claude Sonnet reviewer read all 300 rows of the fixed-seed precision sample (read-only). The orchestrator also spot-checked 15 rows.
- **Outcome:** R6b PASS: 7/300 = 2.3% wrong (target Ã¢â€°Â¤5%), plus 18 MINOR (right L2, debatable L3). The brand path had 0 errors. v4.2 overall: R1 FAIL only (ground transport 5.64% vs 9.59%). Follow-ups: same chain gets different L3s across acceptance paths; the "FOODS" keyword catches wholesalers; amounts ignore merchant type (judged irrelevant to the descriptor-based categorizer).
- **Status:** v4.2 is the current full-scale categorizer dataset, not a pilot.
- **Links:** `7594d15`; [v4.2 plan](../planning/plans/2026-10-27-categorizer-dataset-v4-2.md).


### 2026-10-28: categorizer v4.3 known-flaw corrections
- **What:** Built 1,465,422 fictional transaction rows; 147/150 accepted-source L3s reach 200 train rows. Added sourced transport, consistent chain L3s, specificity/veto rules, exact subscription points and safe truncation.
- **Outcome:** Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS; R1 PASS; R10 PASS; R2 PASS; R3 PASS; R4 PASS; R5 PASS; R6b pending independent review; R7 PASS; R8 PASS; R9 PASS. Independent 300-row precision verdict pending (<=3% wrong required); separate self-review 3/240.
- **Links:** registration `457b5158f18679b5466f1baee09a5355778a831d`; [v4.3 plan](../planning/plans/2026-10-28-categorizer-dataset-v4-3.md); local `F:/projects/finance-models-data/synthetic/categorizer-v4.3/reports/quality.json`. V4.2 untouched; no private content or production model.


### 2026-10-28: categorizer v4.4 precision and chain diversity
- **What:** Built 1,335,881 fictional rows; 60 held-out chains, <=200 events/chain; universal non-consumer, artifact, region, sibling and amount contracts.
- **Outcome:** Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 FAIL; Q7 PASS; Q8 PASS; R1 PASS; R10 PASS; R11 PASS; R12 PASS; R13 PASS; R14 PASS; R15 PASS; R2 PASS; R3 PASS; R4 PASS; R5 PASS; R6b FAIL (independent review pending); R7 PASS; R8 PASS; R9 PASS. Independent 300-row WRONG/MINOR review remains with parent; sample includes amounts. Separate informational Q6 final judgments missing (240-row draw exists; count/rate unmeasured).
- **Links:** registration `92b7d7f590e3b29f7e703fac0db2c2f103a9f3f2`; [v4.4 plan](../planning/plans/2026-10-28-categorizer-dataset-v4-4.md); local `F:/projects/finance-models-data/synthetic/categorizer-v4.4/reports/quality.json`. V4.3 preserved; no private inputs or production model.

### 2026-10-28: v3.2 full dataset measured results
- **What:** 1,000 households; 111,784 LLM examples; 1,615,717 categorizer rows; 62,710 matcher pairs; 10,000 PDFs; 2,986 captures. v3.1-full untouched.
- **Outcome:** G1-G8 automated PASS. CER 3.004911%; amount exact 105328/110314 (95.480175%); realism 34 PASS / 0 WARN / 0 FAIL; minimum eligible/emitted matcher links 16/12; zero split leakage/export forbidden matches; capture flags 874/2986, dropped 0. Both existing Qwen tokenizers meet the 8192-token gate. Independent parent review of 30 fixed-seed LLM examples and checker correction pending.
- **Links:** registration `7006f3c`; [v3.2 plan](../planning/plans/2026-10-28-llm-dataset-v3-2.md); local `DATA/synthetic/v3.2-full/reports/full_report.md` and `reports/review_sample.md`. No private originals/holdout, training or data uploads; experiment code uncommitted.


## 2026-10-28: bench-v1 frozen synthetic baseline scaffold

Implemented provider-neutral local benchmark CLI and froze 1000 extraction, nested 300 core, and 5000 categorizer examples. Gold/empty endpoint sanity passed; three echo examples completed without provider calls. No production leaderboard scores exist. Model registry remains unverified pending the separate verification agent. Source label limitations and same-generator dependence remain explicit. See [plan](../planning/plans/2026-10-28-bench-v1.md), [manifest](../bench/bench-v1.manifest.json), and [operator guide](../bench/README.md). Parent review/publication pending; no push.


## 2026-10-28: bench-v1 independent review fixes

Re-froze bench-v1 before any model/API run; archived previous echo-only artifacts. Added complete categorizer contract taxonomy/enums, no categorizer shots, uniform output extraction, strict JSON/finish diagnostics, retryable-error handling, actual-prompt budget bounds, split-macro leaderboard and null baseline. Gold/empty success endpoints passed, revised three-example echo completed at zero USD, report regenerated. Null field baseline full 0.4%, core 0.33%, cat 0%. Awaiting parent re-review; no push.

## 2026-10-29: fictional categorization SFT extension

Built Desktop-only llm-v5-cat-sft: 1,497 train chats / 5,988 labeled rows / 16,998,123 added Qwen tokens; 187 val chats / 748 rows / 2,123,315 tokens. Connected source-group closure excludes cat-1k; zero asserted row/group overlap. Read 20 random chats for plausibility. Required training sequence length 16384; no truncation. Original v4 unchanged. No tests, training or model evaluation. Parent review pending. See planning/reports/2026-10-29-llm-cat-sft-export.md.
### 2026-10-29: Local FT evaluation tooling
- **What:** Added guarded dry-run adapter conversion, disabled FT registry templates,
  local LoRA server launcher, headline CI and matched paired comparison command.
- **Outcome:** Existing synthetic core300 4B vs 9B extraction delta +0.256577
  (clustered 95% CI +0.204257 to +0.314393); cat-1k L3 delta +0.114000
  (+0.069540 to +0.172032). Both 9B must targets fail. No inference, private
  reads, new tests or full suites. Converter execution remains unverified.
- **Links:** [commands and limitations](../bench/FT_EVAL.md),
  [core300 output](../bench/ft-eval-core300-example.md),
  [cat output](../bench/ft-eval-cat-example.md),
  [spec](../planning/plans/2026-10-29-local-eval-plan.md).

2026-10-29: Local CPU categorizer fit and exact cat-1k evaluation completed on Humza-Desktop. 120k TRAIN sample after 118,488 exclusions; zero retained declared ID/group overlap. L3 .702 (95% clustered CI .651140-.758097), below .79. Single fixed fit; no private reads, tests or holdout tuning. See planning/plans/2026-10-29-local-categorizer-checkpoint.md and bench/reports/local-categorizer-cat-1k.json. READY label review uses relaxed 10% minor bar; fictional evidence only.
## 2026-10-29: multi-turn SFT documentation gate blocked

Together's reasoning fine-tuning docs list Qwen3.5-4B/9B and state that only the last assistant message trains by default. Stopped before modifying the exporter or producing data, per the user's explicit gate. No new runtime, leakage or sample-inspection results. See planning/reports/2026-10-29-llm-cat-sft-multiturn-blocker.md.


## 2026-10-29: single-turn categorization SFT round 3

Parent authorized desktop export/tokenizer execution. Built fictional llm-v5.1-cat-sft: 28,000 compact + 300 full training chats, 7,464,904 added train tokens; 3,531 validation chats, 927,277 added val tokens. Added leakage assertions passed after five closure passes. Base and added data have zero multi-assistant examples (0% estimated assistant-content token loss). Completed turns render an empty think block under both settings; Together missing-reasoning templating remains undocumented. No tests, suites, inference or private reads. Independent parent review pending; FIRE AND FLOWER source-label concern retained. See [round-3 report](../planning/reports/2026-10-29-llm-cat-sft-export.md).

## 2026-10-29: Together v5.1 preflight

Added explicit v4/v5.1 source choice, live v4 lineage and shuffled message-hash binding,
bounded combined exports and proportional deterministic cat pilot. Desktop offline
preflight: 39,409,053 train / 4,907,696 val tokens; context 16,384, max 11,045.
Pilot 2,220 rows / 3,336,633 tokens (222 cat, two full). Quote USD4 pilot,
USD45.20308398/full model. Pilot-4b and full-9b launch dry-runs completed.
No tests/suites, key or private reads, paid calls or uploads. Parent review pending.
See [evidence and configs](../planning/reports/2026-10-29-together-v51.md).

## 2026-10-29 â€” Multilingual encoder experiment started

On explicitly authorized Humza-Desktop, trained only fictional v4.5 descriptors.
The experiment reuses the v0 reservoir and exclusions; sampled-ID SHA256 matches
`c7b7d8ca81444d37c6c607ded8c9115635f6498cd5cabae333fdbb403bb9c6d1`.
Pre-registration: [encoder plan](../planning/plans/2026-10-29-categorizer-encoder.md).
The targeted [gas/apparel audit](../bench/reports/categorizer-encoder-gas-audit.md)
finds incidental char features, a Tom Thumb gold ambiguity, and incomplete
semantic alias isolation; no demonstrated train-side label repair was made.
Final measured outcomes will be appended after the single frozen cat-1k score.

## 2026-10-29 â€” Encoder cat-1k outcome: below target

The validation-selected 75% multilingual-e5-small / 25% v0 blend scored .7450
L3, clustered CI [.6905,.7948], versus v0 .7020; target >=.79 failed. CPU
58.79 rows/s, GPU 2787.50 rows/s. Fit 365.71 seconds; wall 434.67 seconds;
energy estimated 42.65 Wh, not metered. Fictional data only. No tests/full suites.
Source: [report](../bench/reports/categorizer-encoder-cat-1k.md), adjacent JSON,
and [completed plan](../planning/plans/2026-10-29-categorizer-encoder.md).
The held-out score was not used for subsequent tuning. Private accuracy and
independent Claude review remain unverified.


## 2026-10-29 - Categorizer v2 and cascade
One authorized local GPU round: e5-base L3 .753 [.7039,.7992], below .79. Validation retained v1 (.8285 vs .816833). Frozen threshold .5106868147850037 yields 86.8% holdout coverage, 82.8341% covered accuracy, 132 deferred IDs. Fictional only; no tests/full suites. See [report](../bench/reports/categorizer-encoder-v2-cat-1k.md) and [plan](../planning/plans/2026-10-29-categorizer-v2.md).
## 2026-10-29 â€” v5.2 local task rebalance

Built a fictional Together candidate from the full 48,304-row v5.1 training pool:
16,400 train rows (400 full-taxonomy cats, 4,000 compact cats, 6,400 scalars,
5,600 field maps) and 1,000 validation rows. Local train/val tokens: 26,115,114 /
1,802,138. Two-epoch USD0.34/M projection: USD18.98373136 per model; pilot-ratio
projection USD15.81068483. Exact quotes deferred; uploads prohibited. Two
read-only Opus reviews caught token-count and provenance issues before final
publication. CPU assembly only; no model-quality claim. Source, limitations,
hashes and failed authoring attempts: [v5.2 report](../planning/reports/2026-10-29-v52-rebalance.md).
### 2026-10-29: CPU-only fictional categorizer/matcher status

- Fresh CPU evaluation found the v4.5 logistic artifact and newer v3-lite encoder. Latest encoder cat-1k L3 0.770 (95% clustered CI 0.7188–0.8193); full 5k L3 0.7812 has unverified training-overlap caveats.
- Saved v3.1 LightGBM matcher reproduced test F1 0.996612 and OOD F1 1.0; its existing scorer provides no CI. No training, GPU, private/real statement access or cloud inference in this task.
- Evidence, commands, hashes and limitations: [status report](../planning/reports/2026-10-29-cat-matcher-status.md) and adjacent JSON.


### 2026-10-29 - Saved v5.2 continuation diagnosis

Windows CPU-only review of saved fictional outputs found 6/24 missing answer wrappers, 9/24 outputs with recovered descriptions at wrong transaction indices, and 14/24 with no recovered descriptions. The 700 continuation and 700 full-extraction pilot-2 user/target records match their v5.1 source records. No continuation answer cap was found; cat_full grew from 0.66% to 22.91% of chat tokens. Mix interference is a causal hypothesis, not an ablation result. Proposed next-build ablation: omit cat_full for extractor-only scope. No inference, Together calls, GPU, private reads or tests. Evidence and hashes: [diagnosis](../planning/reports/2026-10-29-v52-continuation-diagnosis.md).

## 2026-10-29 — v5.3-full preflight only

Built fictional v5.3-full: 16,800 train / 960 val, no cat_full, 2,400 continuation and full-extraction training rows each. All17,760 rows passed static checks; all42 Together token/mask previews passed. Uploaded once per split; live estimate USD13.283421312, reservation cap20. No training launched or GPU used. Source: [preflight report](../planning/reports/2026-10-29-v53-full-preflight.md). Packed step schedule remains estimated; synthetic labels unadjudicated.

## 2026-10-29 â€” One authorized v5.3-full 4B run launched

On the Windows desktop, launched Together job `ft-1c366916-c561` from the preflighted fictional v5.3-full files. Refreshed estimate USD13.283421312 against a USD20 cap. Exact launch config file SHA256 `463d1582c2f22fda6dfd96a425ce51435cefe43cf7487c88c7f82754da061089`. At 121/362 steps, provider total_price was 16812574464 nanodollars (USD16.812574464), provisional until terminal state. No replacement job, 9B, private-data access, merge or force push. Results pending; see [run report](../planning/reports/2026-10-29-v53-full-4b.md). Runtime evidence: `F:/projects/finance-models-data/training/v53-full-20261029/events.jsonl`, `launch-estimate.json`, `status.json`.


## 2026-10-29 - v5.3-full 4B completed; stopped after benchmark

One job `ft-1c366916-c561` completed at provider-reported USD16.812574464. Core300 headline 0.98094 [0.96896,0.99095] passes >=0.81; row recall 0.93007 and precision 0.92699 fail >=0.98. Scalar QA 338/340; all 640 requests strict JSON, zero errors/length finishes. Peak sampled GPU 98%, 6,973 MiB; server stopped and process absence confirmed. Epoch-1 downloaded without evaluation. No further training or inference. Synthetic benchmark only; no private holdout opened. Evidence and full intervals: [final report](../planning/reports/2026-10-29-v53-full-4b.md), runtime comparison.json and score-snapshot.json under the report's runtime root.

## 2026-10-30 â€” Local work-statement comparison

Completed the user-authorized Windows comparison of the full 4B adapter against
its base on the frozen work split. Each arm attempted 33 PDFs; 20 Amex PDFs had
bank-export CSV gold. FT emitted null transaction fields and matched no rows;
base matched 11. Both had zero exactly reconciled statements. One controlled
server restart corrected adapter-cache handling before FT inference; the server
is stopped. Only aggregate results and code enter this checkout; all row-level
artifacts remain private, with holdout artifacts excluded. Source:
[content-free report](../planning/reports/2026-10-30-real-eval-4b.md).

## 2026-10-30 â€” Pause and reorganisation around real-data goals

The user paused all work after the v5.3 4B scored 0.981 on fictional core300
but matched 0 of 1,112 real Amex rows ([real eval](../planning/reports/2026-10-30-real-eval-4b.md)).
A cancelled follow-up (branch `t3/fix-real-eval-harness`, unmerged) found the
real scorer reproduces the fictional bench exactly, so the failure is the model
on raw statement text, not the scorer. Added [GOAL.md](../GOAL.md),
[STATUS.md](../STATUS.md), [INDEX.md](../INDEX.md), [decisions](../docs/decisions.md)
and [benchmark index](../docs/benchmarks.md) so agents judge work by real-data
results. Decision D-005: real statements are the only test that decides.

## 2026-10-30 â€” Public benchmark and dataset survey

Researched publisher pages for statement extraction, document KIE, categorization,
matching and bank specimens. Added the source/permission matrix and qualitative
top five to [benchmarks](../docs/benchmarks.md#4-public-benchmarks-and-datasets).
Bankstatemently offers released Canadian FR and US card synthetic layouts;
RecBench offers labeled synthetic matching. Real Canadian EN/FR statement gold
with verified reuse terms remains a gap. Published Qwen vision scores are not
Tickmark raw-text extraction results. Metadata research only: no data downloads,
private-file access, model runs, GPU use or spend. Source review only, no runtime
validation. Work began from origin/main fd2c4b7 on a separate research branch.

## 2026-10-30: real-data playbook and pipeline skills

Authored [playbook](../docs/playbook.md) and real-eval, real-labels, train-mix and release-gate skills. Recorded D-009 (private real-trained derivatives) and D-010 (evaluation tiers). Source inspection found missing dev-only label guards, unified real-dev scoring/CIs, mixed-recipe trainers and a once-only release gate. No private files opened, jobs run, or money spent.

### 2026-10-30 â€” local category review interface

Authored stdlib loopback merchant review UI and stats CLI; see
[plan](../planning/plans/2026-10-30-lab-review-tool.md). Python 3.12.14 syntax
parsing and temporary fictional fixture checks passed: HTTP decision, byte
preservation, first-write backup, apply-review import, holdout-path refusal,
stale-write refusal, quoted multiline CSV, group saves and stats CLI. No private
inputs or review_holdout.csv were opened; no suites or new test files. This is
fictional smoke evidence only, not real-label correctness or browser visual QA.
## 2026-10-30 — Work evaluation harness (fictional verification only)

Added `src/finlab/lab/evaluate/` with work guards, component adapters, paired
statement bootstrap, baseline comparisons, slices and k>=5 error shapes.
Fictional categorizer callable and CLI smoke: 18 rows, 6 groups, 2,000 seeded
resamples; holdout split/path refusal confirmed without opening holdout files.
Aggregate artifacts: `planning/reports/fictional-lab-eval-harness/`.
No real-data/model evaluation; other component runtimes remain unverified.

### 2026-10-30: Product categorizer replay
- **What:** Added work-only chronological replay with immediate answer memory,
  rules/model thresholds, silent-error accounting and aggregate cycle bootstrap.
- **Why:** Component accuracy does not measure the user's repeated questions.
- **Outcome:** Fictional smoke only: 18 reviewed rows / 19 total, 3 cycles,
  five stacks; CLI/callable parity and work guards checked. No real-data run.
- **Links:** [Plan, exact results and report hash](../planning/plans/2026-10-30-lab-replay.md),
  [replay contracts](../src/finlab/lab/replay/README.md).

## 2026-10-30 ? Local recipe training and bounded release decisions

Implemented weighted TF-IDF/E5/LightGBM recipe adapters, hashed model manifests,
serialized run ledger, plan stopping rules and guarded once-per-artifact holdout
receipt. Only fictional temporary TF-IDF plumbing was executed (80 train / 24
eval rows, 12 groups); real evidence still decides and none was produced here.
Gate blocked fictional release and self-comparison; duplicate dummy receipt and
group leakage were refused. See planning/plans/2026-10-30-lab-train-gate.md and
src/finlab/lab/train/README.md. No E5, LightGBM or holdout workload was run.
# 2026-10-30: Authored bounded work-only autolabel with independent cached label roles, blind category audits and immutable tiered registry publication. Fictional smoke evidence is recorded in planning/plans/2026-10-30-lab-autolabel.md; no real data or network labeler inspected/run.

## 2026-10-30: Local aggregate transaction profiling

Authored finlab.lab.profile build/compare/realism with k=5 suppression, bounded
JSONL intake and merchant-grouped char-ngram adversarial scoring. Temporary
fictional smoke: 240 rows, two profiles, 16 comparable features, AUC 1.0
[1.0, 1.0] on deliberately separable sources. Initial attempts corrected Windows
encoding and installed the existing lab-train extra. No real/private/holdout data,
network LLM, new test suite or Claude review; no real-data conclusions. See
[contracts](../src/finlab/lab/profile/README.md).
- 2026-10-30: Added immutable real-gold statement splits, private weighted categorizer recipes, gold-only real-dev and secondary silver agreement. Temporary fictional end-to-end verification passed (28 train, 9 dev gold, 3 dev silver); real data and existing e5 inference unrun.

- 2026-10-31: Implemented synth5 fictional generator, pinned public lexicon and local gate/adversary/blind-sample CLI. Windows fictional smoke: 93,052 rows, 19,200 pairs; hard gates clean, strict overlap 5 flags, JS realism failed. No private data or hosted model calls. See planning/reports/2026-10-31-synth5-handoff.md for exact commands, caveats and profile duplicate-contract gap.


### 2026-10-31 ? synth5 per-account descriptor targets

Optional aggregate-only profile extension and bounded field formatting authored. Fictional Windows smoke: 2765 rows, 400 pairs, zero gate flags; token fit remains approximate. [Evidence](../planning/reports/2026-10-31-synth5-iter2.md). No private input or real realism measurement.


### 2026-11-02 · v5 realfull categorizer + matcher dataset

All 1,770 non-holdout work rows were double-labelled: pass A by Sonnet, pass B by Opus. Agreement 0.90–0.92; Opus adjudicated the disagreements. Train Other share fell from 25% to 7.7%.
- Categorizer: lookup + TF-IDF scored dev precision 0.996 at coverage 0.58, with unseen merchants at only 4% coverage. This is agreement with the Claude policy; the user audit is pending.
- Matcher: real dev has 10 positives. The rule catches all 10 with 1 false positive. LightGBM needs real-train pairs; trained on synthetic only, its precision is 0.10.

[Plan](../planning/plans/2026-11-02-v5-real-full-dataset.md)

## 2026-11-02: v7 ledger dataset built; stage-2 S not adopted

- Built `v7/full` (seed 7): 5,049,391 rows, 4,783 ledger records (3,822 business, 961 individual), 7,476,774 candidate pairs; G3 integrity passed. Source: `F:/projects/finance-models-data/v7/full/check_report.json` (local, not in repo).
- Fidelity vs one real household (93 payee groups): held-out gap-CV KS 0.392 before fixes, 0.195 after; fingerprint digit share 0.258 vs 0.369 real.
- Shortcut gap (cadence/amount-only probe, individual profiles): +58% before the single re-mix, +38% after (0.520 vs real 0.376): falsified.
- Real dev, stage-2 S vs PM coverage: unseen -0.167 [-0.248, -0.089], all rows -0.216 [-0.281, -0.159]. Independent business set: +0.315 [+0.240, +0.400]. S not adopted.
- Decision: added `internal_transfer` as a 23rd `biz_class`. Direction: S+R calibration on real train is the next candidate.

[Plan](../planning/plans/2026-11-02-v7-ledger-dataset.md); [report](../reports/v7-ledger-dataset.md)

### 2026-11-02: public business ledgers built; M2 not adopted
- **What:** built v7-format ledgers from two public US p-card sources (Delaware, 574,920 rows; DC, 107,104 rows; 951 ledgers) with a frozen category-level MCC map (audit non-U error 5.3% then 1.9%), then compared M0 (current categorizer), M1 (plus Delaware lookup/tier), M2 (ledger-aware HGB) and M2-L (no ledger features).
- **Why:** no real business statements exist; the stage-2 S result on real household and the synthetic business set disagreed, so a real, external business-vendor test was needed.
- **Outcome:** DC unseen coverage at the 0.95 target: M0 0.009 (precision 0.662), M2 0.377 (0.889); post hoc, thresholds tuned on A-dev unseen: M2 0.274 (0.9295). Ledger features: M2 minus M2-L +0.176 [0.094, 0.270] on DC unseen. Rows 4, 5, 6, 6b, 9 are calibration fails; household dev M2 minus M0 coverage -0.158 unseen, -0.099 all rows (row 7 fails). M2 not adopted. Data: public US government p-cards (USD), not bank statements.
- **Links:** [plan](../planning/plans/2026-11-02-public-business-ledgers.md); [report](../reports/public-business-ledgers.md); local evidence `F:/projects/finance-models-data/v7/public_ledgers/eval-public.json` (local, not in repo).

### 2026-11-02: M0-first cascade on fresh Delaware years; not adopted
- **What:** cascade (M0 lookup -> M2 above t_fill -> M0 LR) with t_fill tuned on unseen lookup-miss rows (A-dev and household train CV, stricter wins = 0.955), scored once on fresh Delaware 2019-10..2023-09 vendors never seen in 2023-10+ or DC data.
- **Outcome:** F-new unseen coverage 0.072 -> 0.303 (+0.231 [0.206, 0.255]) but precision 0.874 [0.822, 0.915] (G1 fail); household dev unchanged (+0.002, precision 0.955); G2 insufficient. Not adopted.
- **Links:** [plan](../planning/plans/2026-11-02-cascade-calibration.md); local evidence `F:/projects/finance-models-data/v7/public_ledgers/fresh/eval-cascade.json`.

### 2026-11-02: multi-source calibration of M2; early stop (G0 fail)
- **What:** confidence model K (M2 top-1, margin, category, payee/ledger counts) fit across three unseen-vendor slices (Delaware 2023+, Delaware 2019-23, DC), leave-one-source-out check before spending fresh Delaware 2014-2019 test (F2).
- **Outcome:** held-out precision 0.917 / 0.893 / 0.641 (need >= 0.93): no portable threshold. F2 not scored (still fresh). M2 top-3 accuracy on not-auto-filed rows 0.72-0.87.
- **Links:** [plan](../planning/plans/2026-11-02-multisource-calibration.md); local evidence `F:/projects/finance-models-data/v7/public_ledgers/fresh2/eval-calib.json`.

### 2026-11-02: per-client three-tier categorizer simulated; tier 3 not adopted
- **What:** each public ledger simulated as a client in month order: memory of confirmed answers -> M0 lookup -> per-client M2 threshold -> review (M2 >= 0.90) -> ask with top-3; settings chosen on F+DC, confirmed once on fresh Delaware 2014-2019 (F2).
- **Outcome (F2, months 7-12):** silent 0.837 of rows at 0.964 precision (memory 0.549 at 0.999 upper bound; lookup 0.073 at 0.784; per-client M2 0.215 at 0.935); review 0.064 at 0.961; ask 0.099 with top-3 0.863; questions 57% lower with memory. G1 fails on tier 3; G2, G3 pass.
- **Links:** [plan](../planning/plans/2026-11-02-per-client-tiers.md); local evidence `F:/projects/finance-models-data/v7/public_ledgers/fresh2/tiers-test.json`.

### 2026-11-02: matcher proof on the work split; business lookup gate
- **What:** two independent Claude passes labelled every work row's links (exhaustive gold, 26 card-payment/transfer pairs, agreement 1.0); scored the exact rule and matcher-v6. Business clients lose household/synthetic lookup for silent filing (B0); public business lookup as review suggestions (B1), checked on spent F2.
- **Outcome:** rule + one-to-one 26/26, 0 FP, 0 FN (CP lower bound 0.868), too few pairs to prove 0.99, so links ship as confirm-suggestions (D-012). B0 silent 0.623 of rows at 0.9987 (upper bound), from 0.647 at 0.9745; B1 review 0.063 at 0.988.
- **Links:** [plan](../planning/plans/2026-11-02-matcher-proof.md).

### 2026-11-02: household answer memory tested; training release rc1 built
- **What:** statement-level causal simulation of per-merchant answer memory on the work split; frozen hashed release rc1 for categorizer and matcher training (public/fictional and private parts).
- **Outcome:** memory gain -0.015 [-0.047] (coverage 0.565 vs 0.580, precision 0.996): 200 of 209 unseen dev rows are first occurrences. rc1 builds deterministically (84 hashes identical), 0 holdout rows, permission state per source.
- **Links:** [plan](../planning/plans/2026-11-02-household-memory-and-release.md), [datasheet](../docs/datasets/rc1.md).

### 2026-11-02: rc1 model artifacts and not-fresh bench; holdout review pack ready
- **What:** trained/packaged hashed artifacts from release rc1 (household categorizer train-only and train+dev, business D-011 stack, exact-amount matcher with tiebreak and abstain variants); not-fresh bench on dev and spent public F2; built a blind holdout review pack (no suggestions) and a user-only holdout review mode.
- **Outcome:** equivalence passed (household dev 0.580 / 0.996; business F2 B0 silent 0.623 @ 0.9987). The earlier matcher 26/26 was row-order-dependent: order-independent tiebreak 22 TP / 4 FP, abstain-on-ties 22 TP / 0 FP. Holdout scoring waits for the user's review.
- **Links:** [plan](../planning/plans/2026-11-02-rc1-train-and-bench.md), [report](../reports/rc1-not-fresh.md).

### 2026-11-03: first blind holdout result (rc1)
- **What:** Claude Opus 5.5 labelled the 678 holdout rows and 90 candidate pairs blind on the user's behalf (user-authorized); gold frozen, rc1 artifacts (hashed before labelling) scored once.
- **Outcome:** household categorizer silent 0.552 of rows at 0.979 precision (lowest bound 0.944); train+dev refit 0.574 at 0.974. Matcher tiebreak 18/18, 0 FP; abstain 17/18, 0 FP. Precision holds on unseen statements; coverage is the gap to 0.70. Measures agreement with the Claude labelling policy, not the user.
- **Links:** [plan](../planning/plans/2026-11-02-rc1-train-and-bench.md).

### 2026-11-03: rc2 categorizer and matcher (frozen plan, executed)
- **What:** Release rc2 (hard links to rc1 plus hashed folds, places features, v7 text corpus); six categorizer arms compared on mk2-grouped nested CV (unseen-merchant scale) and a once-scored not-fresh dev check; LightGBM ranking of matcher candidates by leave-component-out CV. No holdout row or label was read.
- **Outcome:** v6 PM tiers reach 0.500 unseen-merchant CV coverage at CP lower 0.982 vs 0.108 for the rc1 model; dev 0.710 @ 0.985 (unseen 0.340 @ 0.944). The places database (5.6% of real keys match) and v7 text added at most +0.005 and failed dev gates, so PM is the household artifact. Matcher ranking gets 4/4 equal-lag tie pairs right vs 0/4, with 0 preselected FP (n tiny).
- **Links:** [plan](../planning/plans/2026-11-03-rc2-categorizer-matcher.md), [report](../reports/rc2-cv.md), [datasheet](../docs/datasets/rc2.md).

### 2026-11-15: rc3 v3 (precision + 9B reranker): gates missed, interim rc2.1
- **What:** H0 memory provenance with confirmed-only calibration; H1 memory hygiene (dropped on tune); H2 k=10 candidates with a chain prior; H3 local Qwen3.5-9B reranker over asked rows (suggest-only, prompt frozen on tune). One assembled confirm ticket, paired against rc2 under H0.
- **Outcome:** confirm precision 0.967 (lb 0.949) and burden −5.6% passed; top-1 incl. suggestions 0.873 (gain +1.74, gate +3) and coverage 0.765 (guard 0.78) failed. Reranker asked top-1 +7.4 on confirm vs +19.2 on tune. All values inside pre-registered ranges. Checkpoint B (Opus 5.5 high, Fable 5.2) chose to ship rc2 + H0 + H3 as interim rc2.1, not rc3; fresh-1 waits for scorer support and new statements.
- **Links:** [plan](../planning/plans/2026-11-15-rc3-v3.md), [confirm](../reports/rc3/confirm-03.md), [H3](../reports/rc3/h3.md).

## 2026-11-16 — OpenCat S2b draft maps and NSI keys

Authored versioned guide23, IRS Schedule C (fetched 2026 form), CRA T2125
(independently worded, publisher verification pending after timeout), and five
native label lists. Built draft exact-label maps and preserved frozen
public-map-1 unchanged for Delaware/DC guide23. Fetched BSD-3 NSI at commit
2b446b3215e0736ce86f935e927533f43eaced64 with source/archive/license hashes.
Coverage and row-weighted NSI rates: [S2b report](../reports/opencat/s2b-maps.md).
Prepared 300 unsealed public rows for Opus audit; no freeze or episodes.
Toronto access was restricted to a label-only projection and distinct counts;
its NSI rate remains unavailable because vendor reading was prohibited.
Ran data aggregation and minimal syntax/shape/hash checks, no models or tests.
No commit/push; no private or fresh inputs opened.


## 2026-11-16 - S2c desktop owner follow-up

Accepted NSI vendor migration, added disk-backed ledger processing and periodic checkpoints. GPU smokes/resume, adapter scoring and 0.6B merge/GGUF conversion completed. Fifteen-minute measured rates: 9,690.27 pairs/hour on 0.6B and 6,352.25 on 4B (short k=0 prefixes). Full CT processing peaked at 2,999,898,112 RSS bytes; largest ledger 1,054,293 rows. Edev-v0 shakedown used eligible-ID scoring and shared-ID comparisons; it is not final Day-0. No private/sealed/fresh data, final releases, commits or pushes. Sources: [code](../reports/opencat/s2c-code.md), [throughput](../reports/opencat/s2c-throughput.md), [shakedown](../reports/opencat/s0d-day0.md).


## 2026-11-16 ? S2c parity, batching and frozen v1 data

Official downloaded-card formatting/token audit and the complete fixed300 diagnostic matrix found no prompt/scoring-format bug. Stock0.6B full edev-v0 rescore reproduced11.8976% top1 (14339); matched4B scored44.3333% on300 guide23 k0 episodes versus0% for0.6B A. Prompt/orientation A frozen. Shared formatting and batched pointwise/listwise support authored; optional listwise and accumulation>1 remain unexercised. Accepted five-minute timings:0.6B9690.27?183648.90 pairs/hour;4B6352.25?37203.78, short k0 scope and9 GiB allocator cap. Rejected/overlapping attempts are documented separately.

Final local releases built: edev select5120/calib5100, sealed etest3200 plus600 canonical k0 baseline,41994042 full-source train episodes,300582774 mined pairs in30059 gzip shards (12562750582 total file bytes). All training episode bytes/rows and reserved-key exclusions checked; reserved v1 violations0. Toronto was read only by its builder, emitting counts/hashes; no sealed inference or v1 Day-0. No private/Statements/v7 fresh sources, no eval/map/taxonomy edits, no pilots, commits or pushes. Hashes and source/taxonomy/k counts: [data report](../reports/opencat/s2c-data.md). Implementation/evidence: [code](../reports/opencat/s2c-code.md), [throughput](../reports/opencat/s2c-throughput.md), [shakedown](../reports/opencat/s0d-day0.md). Source review, syntax authoring checks, bounded byte checks and requested runtime diagnostics are distinct from a full validation suite; no tests were added.

## 2026-11-16 — S3 batch 1 blocked by mixed-context GPU memory

Public mix-pilot-v1 (`affa0dd2`) P0 on the Windows RTX 3080 Ti failed with CUDA OOM
at batch 16, accumulation 1, checkpointing off, allocator cap 9 GiB. Initial run
completed 384/275000 pairs (24 steps); one resume failed before another update.
Trainer-loop receipts total 12.781 seconds including checkpoint saves, excluding
load/input verification. Last successful batch loss 0.385824. Both adapter generations
retained under external `opencat/runs/s3-p0/`; L1/L2a/L2b not started. No E-dev scores
or keep/drop claims; no sealed/calibration/private reads. Smaller microbatch with
accumulation or checkpointing needs an orchestrator settings decision for all arms.
Evidence: [S3 report](../reports/opencat/s3-pilots.md), external receipts/logs listed there.
No tests added, full suite, commits or pushes. Trainer adds final-loss receipts and
an exact pointwise pair-budget tail; frozen input/prompt files remain unchanged.

### 2026-11-16 OpenCat prompt-v2 and S3 restart

Public-only direction fix: negative amounts mean money out, positive money in,
zero no money movement. Frozen inputs remain untouched. E-dev-select direction
counts are 4,998 money out / 122 money in / 0 zero (5,120 total). The requested
1,000-pair comparison, Day-0 rescoring, and CPU negative derivation were launched.
A sequential driver gates calibration and fresh 275,000-pair pilots behind
verification/Day-0 completion. No training or score success is claimed here.
Source HEAD is 26f05d9 rather than the brief's 540b5f8; prior round-2 edits retained.
No stale experiments.opencat process was present at startup; no commits/pushes,
new tests or full suite. See reports/opencat/s3-pilots.md and
reports/opencat/s0d-day0-v2prompt.md for execution status/results.

### 2026-11-16 Day-0 prompt-v2 completed

Stock 0.6B top-1 all/k0: 18.203125/10.3515625%; stock 4B:
39.39453125/33.28125%; stock 9B same 512 IDs: 46.6796875/38.28125%.
TF-IDF unchanged. Inference seconds: 858.374 (0.6B), 4319.765 (4B),
369.266 (9B including local server startup). Select directions: 4998 out,
122 in, zero neutral. All 1000 first mix pairs matched source-episode
re-rendering after exactly one swap each. Example-field correction now
preserves non-direction JSON bytes; source snapshots and implementation
hashes are retained outside Git. Ten-minute calibration launched fresh;
no completed pilot is claimed. See reports/opencat/s0d-day0-v2prompt.md.

### 2026-11-16 S3 calibration passed; P0 started

Fresh prompt-v2 calibration consumed 7296 pairs in 601.657 loop seconds
(623.125 process-wall seconds), without OOM. Torch peak allocated/reserved:
2370993152 / 2799697920 bytes. Settings frozen at 4096 padded tokens,
16-pair optimizer steps, checkpointing on, 9 GiB allocator cap and 512 tokens.
Calibration adapters discarded. P0 is running fresh toward 275000 pairs;
measured rate 43655.44 pairs/hour estimates about 6.3 hours per pilot.
No pilot success or keep/drop verdict is claimed yet.

### 2026-11-17 S3 prompt-v2 pilot P0

Completed 275,000 public mix pairs and full 5,120-episode E-dev-select scoring. Verdict: comparator. See reports/opencat/s3-pilots.md; independent R1-dev veto pending.

### 2026-11-17 S3 prompt-v2 pilot L1

Completed 275,000 public mix pairs and full 5,120-episode E-dev-select scoring. Verdict: provisional keep. See reports/opencat/s3-pilots.md; independent R1-dev veto pending.

### 2026-11-17 S3 prompt-v2 pilot L2a

Completed 275,000 public mix pairs and full 5,120-episode E-dev-select scoring. Verdict: provisional keep. See reports/opencat/s3-pilots.md; independent R1-dev veto pending.

### 2026-11-18 S3 prompt-v2 pilot L2b

Completed 275,000 public mix pairs and full 5,120-episode E-dev-select scoring. Verdict: drop. See reports/opencat/s3-pilots.md; independent R1-dev veto pending.

### 2026-11-18 S3 batch 1 completed

All four local public prompt-v2 pilots trained exactly 275,000 pairs and scored all 5,120 E-dev-select episodes. P0 top-1 all/k0: 48.05/46.88%; L1: 59.71/48.87%, delta +11.66 pp [CI90 +5.57,+16.45]; L2a: 61.33/51.84%, +13.28 [+6.61,+18.71]; L2b: 54.71/48.67%, +6.66 [-3.38,+13.58]. L1 and L2a are provisional keeps; L2b drops because its lower confidence bound crosses zero. Rename-drop changes meet the one-point bound. Independent R1-dev veto remains pending. Adapters retained under runs/s3-v2-{p0,l1,l2a,l2b}/checkpoint outside Git.

Public prompt checks: 4,998 negative/money-out and 122 positive/money-in select episodes; the first 1,000 mix pairs (140 source episodes) each swapped exactly one anchored direction phrase and matched episode re-rendering. Zero amounts render as no money movement. Day-0 v2 all top-1: 0.6B 18.20%, 4B 39.39%, 9B 46.68% on its unchanged 512-ID subset. TF-IDF reused unchanged. Reports: reports/opencat/s3-pilots.md (108 lines) and reports/opencat/s0d-day0-v2prompt.md.

Final evidence inspection checked pair/prediction counts, matching prompt hashes, retained adapter files and token-budget receipts. Narrow source review, syntax parsing and git diff --check were performed; no new tests or full validation suite. No experiments.opencat or llama-server process remained at handoff. No commit/push; protected data and frozen artifacts were not edited, and E-test/E-dev-calib were not scored.

## 2026-11-19 - Recipe C local retraining prepared

User authorized local 135,000-pair recipe C hardware reproducibility run; no cloud calls. Launcher adapted from ddf8105; six-hour deadline and final adapter retained. Results pending; see [plan](../planning/plans/2026-11-19-opencat-c-local.md) and [report](../reports/opencat/s3-c-local.md).

### 2026-11-17 Beam cloud GPU: rounds 1-3 (catch-up entry, written 2026-11-19)

Moved public-data GPU work to Beam (serverless, $20 plan). Round 1 smoke: RTX 5090 at 90.3k pairs/h, about 2x the local 3080 Ti. Round 2 (single-GPU on-demand reservations) never got a machine online; reservations were released (commitments up to $13.51, unverified). Round 3 ran 5 serverless arms in parallel until the account was disabled mid-run; no arm finished (metered about $2.33). Lesson: no reservations, no parallel containers, few API calls. Source: [STATUS](../reports/opencat/STATUS.md), [Beam report](../reports/opencat/s3b-beam.md).

### 2026-11-18 S3 batch 2 on Beam (one container at a time) and lever stop

After the account was restored, round 4 ran one RTX4090 container at a time, 135k pairs each. Reference C (L1 descriptions off + mix-pilot-v1 as-is): E-dev-select top-1 all 61.74%, k0 56.64%, R@3 k0 83.98%. Levers vs C (paired, ledger-clustered CI90): L3-k0 -6.07 pp; L4-r60 -2.58; L4-r0 -8.63; L3-no-k8 -0.29; L1+L2a stack -1.52 [-7.18, +2.71]; L7-r32 (LoRA r32) collapsed to 4.98% top-1 (label-blind scores). Stop rule (2 failed levers in a row) ended the lever search; **recipe = C**. R1-dev veto batch 1 (Claude Haiku, local, aggregates only): L1 and L2a pass. Round-4 Beam spend about $12 metered. Source: [Beam report](../reports/opencat/s3b-beam.md), [plan §9/§11](../planning/plans/2026-11-16-open-cat-line.md).

### 2026-11-18 S3 4B transfer check: FAIL

Recipe C on Qwen3-Reranker-4B (QLoRA r16, 135k pairs). Trained local 0-48k pairs (about 9.2k pairs/h), Beam RTX4090 48k-114k (about 19.2k pairs/h, user-requested move), then local again after Beam ran out of credits mid-container. E-dev-select top-1 all 62.21% vs C 61.74%: +0.47 pp, CI90 [-4.08, +4.79], gate is +2. k0 53.28% (C 56.64%). The 4B full run is off; the line continues as 0.6B only. Source: [report](../reports/opencat/s3-4b-transfer.md).

### 2026-11-19 S3 data-scale check: use 135k pairs

Recipe C on 0.6B at 405k pairs (3x), local 3080 Ti, 10.5 h at 38.4k pairs/h. Top-1 all 60.86% vs C 61.74%: -0.88 pp, CI90 [-3.44, +1.48]; k0 +0.70, R@3 k0 -4.84. Gate (+1 pp, CI90 lb > 0) not met, so the full run uses 135k pairs. **S3 complete.** C's adapter is only on the Beam volume (no credits), so C is being retrained locally (`runs/s3-c-local`) for the R1-dev veto and a Beam-vs-local reproducibility check. Next: R1-dev veto vs zero-shot 4B, then S4 go/no-go. Source: [report](../reports/opencat/s3-data-scale.md).

### 2026-11-19 Local C retrain: reproducible within noise

Recipe C retrained on the local 3080 Ti (135k pairs, 3.48 h, peak 2.68 GiB reserved). E-dev-select top-1 all 59.49% vs Beam C 61.74%: -2.25 pp, CI90 [-10.73, +4.09]; k0 55.94% (-0.70); R@3 k0 84.10% (+0.12). Treated as the same recipe within noise (one seed). The local adapter is now the R1-dev veto candidate (vs zero-shot 4B, Claude Haiku, local, counts only). Source: [report](../reports/opencat/s3-c-local.md).

### 2026-11-19 North star set: Tickmark Open v0

User decision: release what was trained on public and fictional data as **Tickmark Open v0**. The package is tm-reader-9b (flagship Qwen3.5-9B LoRA agent: read statements, answer spending-history questions via tools, route), tm-cat-0.6b, tm-gate, benchmarks (na-txcat + a reading bench), and the offline harness. The matcher is out of v0 (26 labelled pairs). "Number one" = bench-v1 extraction ≥ 0.87 (best open model 0.867) and a win on real statements, scored locally. Added [NORTHSTAR.md](../NORTHSTAR.md), [docs/northstar/](../docs/northstar/03-acceptance.md) and [ROADMAP.md](../ROADMAP.md) (M1-M8). GOAL.md is retired to a pointer. AGENTS/CLAUDE/README/INDEX/skills now send every agent to NORTHSTAR first.

### 2026-11-19 Direction: lock the classifiers, 9B next; running ledger added

- **Who:** Claude Opus 5.5, orchestrator.
- **What:** User decision: stop improving the classifiers and lock them; the 9B reader is the next thing to train and test. tm-cat-0.6b keeps recipe C (no further levers or pilots); remaining M1 steps are the R1-dev veto, S4, tm-gate calibration and one E-test score. Added a live **Now** board to ROADMAP.md and a running-ledger rule in AGENTS.md: every agent keeps its own board row current and appends a notebook entry with a **Next** line.
- **Why:** The classifiers are good enough to freeze (silent precision is high; plain E-dev top-1 is 56-62%, so "90%+" refers to precision on filed rows, not accuracy). The 9B has never been fine-tuned or tested on real text, and the v5.3 4B scored 0.98 on fictional data but 0/1,112 real Amex rows, so the reader eval (M3) is built before any 9B training.
- **Outcome:** in progress.
- **Next:** M3 reader-eval plan and M4 9B-data plan (Claude Opus, then Sol builds); M5 pilot waits for the user's spend OK.
- **Links:** [ROADMAP Now board](../ROADMAP.md#now-live-board-edit-in-place), [AGENTS running ledger](../AGENTS.md#running-ledger-every-agent-every-session).

### 2026-11-19 M4 reader-data plan drafted

- **Who:** Sol (gpt-6.1-sol, medium), delegate task 6ab7e635.
- **What:** Drafted the pre-registered M4 plan: raw PDF/OCR reading data from fictional statements, fictional history Q&A and tool traces, generator audit, licence closure, frozen M3 layout exclusions; proposes 20,000 episodes; technique stance SFT, then rejection sampling, then GRPO only if needed.
- **Why:** Fix the v5.3 mismatch (training inputs did not look like real extracted text) and keep released weights public/fictional only.
- **Outcome:** Draft only (245 lines), uncommitted; no data generated, nothing run.
- **Next:** Joint Opus-high review with the M3 plan (Claude Opus), then Sol builds.
- **Links:** `planning/plans/2026-11-19-m4-reader-data.md` (draft, not yet in repo).

### 2026-11-19 M3 reading-bench plan drafted; joint review started

- **Who:** Sol (gpt-6.1-sol, medium), delegate task 3de393e9; review by Claude Opus 5.5 (high), task c183ac0a.
- **What:** Drafted the pre-registered M3 plan: fictional raw-text extraction split with held-out layouts, history Q&A with code-computed answers, a counts-only interface for a local fresh real set, frozen manifests and seeds, paired CI90 scoring, baselines, auto-scoring after every checkpoint. Joint Opus-high review of M3 and M4 launched.
- **Why:** The 9B needs a reader eval before any training; bench-v1 alone missed the v5.3 failure.
- **Outcome:** Draft only, uncommitted; nothing run. Open: sealed-test custodian, fresh-real scoring owner, comparator endpoint (~$18 estimate, needs user spend OK).
- **Next:** Apply review fixes, commit both plans, then Sol builds M3 and M4.
- **Links:** `planning/plans/2026-11-19-m3-reading-bench.md` (draft, not yet in repo).

### 2026-11-19 M3/M4 plan review: approve with fixes; halt before cloud

- **Who:** Claude Opus 5.5 (high), review task c183ac0a; fixes by Sol (gpt-6.2-sol, medium), task 248b925d.
- **What:** Both plans approved with fixes, no redesign. Main fixes: one shared exclusion file (`configs/reader/m3-exclusions-v1.json`), one tool schema and one intake/rows contract owned by M3, a truly sealed test (seed and unseen templates outside Git, separate builder, Opus custodian), bench-v1 protected, and predictiveness checks (2 out-of-generator unseen families, real local OCR on the noise slice, a phenomena checklist, a v5.3 4B negative control at ≤ 0.30, a public-vs-real gap falsifier > 0.15). User decisions: GPT agents (gpt-6.2-sol, medium/high) do the grunt work; all local work proceeds; everything cloud (comparator ~$18 cap $25, M5 GPU) halts until the user sets a budget and grants access.
- **Why:** The two plans disagreed on seen families, tools and windowing, and the sealed seed was printed in the plan.
- **Outcome:** Fixes in progress.
- **Next:** Commit both plans; launch the M3 builders, then the M4 builder.
- **Links:** `planning/plans/2026-11-19-m3-reading-bench.md`, `planning/plans/2026-11-19-m4-reader-data.md` (drafts).

### 2026-11-19 M3 and M4 plans committed; builds started (local only)

- **Who:** Claude Opus 5.5 (orchestrator); builders Sol (gpt-6.2-sol, high), tasks 387af8b6 (M3 public) and 06eef1b7 (M4 phase A).
- **What:** Committed both plans with the review fixes (13681e5). Started the M3 public build (shared schemas and exclusion file first, then cohorts, scorer and local baselines) and M4 phase A (generator audit, licence ledger, layout families; no bulk generation).
- **Why:** User decision: finish all local work first; halt before any cloud step.
- **Outcome:** in progress.
- **Next:** Sealed/unseen builder (separate GPT context) after M3 schemas; M4 phase B after the exclusion file is frozen; then one summary to the user with cloud costs.
- **Links:** [M3 plan](../planning/plans/2026-11-19-m3-reading-bench.md), [M4 plan](../planning/plans/2026-11-19-m4-reader-data.md).

### 2026-11-19 M4 phase A: generator audit, licence ledger, 12 training layouts

- **Who:** Sol (gpt-6.2-sol, high), task 06eef1b7.
- **What:** Audited the generator lineage, recorded licence evidence and built 12 M4 training layouts (f01-f04 seen_shared, f09-f16 train-only).
- **Why:** Released weights need auditable fictional inputs; the layouts are needed before the reader-data pilot.
- **Outcome:** 86 items over 315 paths: 49 hand-set, 9 public, **10 real-derived, 18 unknown, all blocked** from released weights (includes v3 calibration, Synth5 real-profile fitting, v4 capture/OCR presets, bench-v1 source bundles as unknown). Smoke: 12 fictional PDFs, 15 pages, 103 transactions, all reopened with extractable text.
- **Next:** Phase B waits for the M3 exclusion-file freeze and the custodian overlap receipt; then a 160-statement pilot before bulk generation.
- **Links:** af0ccf3, [audit](../reports/m4/generator-audit.md), [licence ledger](../reports/m4/licence-ledger.md), [smoke receipts](../reports/m4/phase-a-smoke.jsonl).

### 2026-11-19 M3 public reading bench built

- **Who:** Sol (gpt-6.2-sol, high), task 387af8b6.
- **What:** Built the shared contracts (tools, intake, rows), the exclusion file, the bench-v1 adapter (1,250 bench-v1 test parents excluded), public PDF and real-local-OCR cohorts, code-gold history questions, the scorer with statement-clustered paired CI90, a checkpoint hook and the counts-only local scorer CLI.
- **Why:** Measure reading on actually extracted statement text before any 9B training.
- **Outcome:** Dev 120 statements (native + OCR inputs, 2,621 truth rows) plus a 120-statement seen-family diagnostic, both EN/FR × CAD/USD across f01-f04; 40 ledgers, 200 history questions. The first dev render was archived after OCR dropped placeholders (rebuilt). NBSP, narrow NBSP and ligature phenomena have zero coverage so far. Stock-9B and v5.3-4B control scores: pending (queued behind the GPU veto run). The counts-only scorer has not run on real data.
- **Next:** Separate GPT context builds sealed f05-f08 + sealed test; independent gold review of dev; collect queued scores.
- **Links:** 52a28d2, a1f61f1, c60a985, 8902401, 3283349, fcdd2e1, 4fd6aa5; [public results](../reports/m3/public-results.md).

### 2026-11-19 M3 dev gold review 1: approved with fixes

- **Who:** GPT 6.2 Sol (medium), task ff98c2c0; fixes by Sol task 3d19e7b8.
- **What:** Independent review of 32 stratified fictional dev parents (native + OCR, 1,400 row instances) and 30 history questions recomputed from ledgers.
- **Why:** Gold must be checked before any model is scored against it.
- **Outcome:** Extraction: 10 OCR descriptions across 9 parents wrongly marked illegible (ligature splits like "Offi ce"); parent defect rate 28.1% (95% upper 49.2%); 3 genuine OCR corruptions correctly left unresolved; 0 missing/extra/sign/amount/date/currency/FX defects. History: 30/30 correct (95% upper 9.5%). Scorer issue: a null-description gold row cannot match, so a faithful prediction counts as miss + extra (13 OCR rows).
- **Next:** Sol fixes labels, ligature join rule and scorer pairing, refreshes pins; then a focused re-review before the dev gold is accepted.
- **Links:** review `F:/projects/finance-models-data/bench/reading-v1/public/reviews/gold-review-1.md` (local, outside repo), manifest d1596f14.

### 2026-11-19 M3 public gold fixes applied

- **Who:** GPT 6.2 Sol (medium), task 3d19e7b8.
- **What:** Rebuilt public OCR descriptions from pinned text with a ligature within-word join rule, and changed the scorer to pair null-description gold rows by account + transaction date only when one gold row and one prediction remain (exactness needs the matching null reason).
- **Why:** Gold review 1 found recoverable descriptions marked illegible and genuine nulls counting as miss + extra.
- **Outcome:** All 240 public OCR targets scanned; 58 descriptions recovered (dev 30 across 25 parents; seen-family 28 across 23); 14 nulls remain (8 OCR substitutions, 6 deletions). New manifests: dev 1233e5c1, seen-family f3e3ec33. Model scores against the revised gold: pending.
- **Next:** Focused re-review (Sol e7d21f8e); then refresh the public pins in the exclusion inventory.
- **Links:** decb7b5; [public results](../reports/m3/public-results.md).

### 2026-11-19 M3 gold re-review 2: accept with fixes

- **Who:** GPT 6.2 Sol (medium), task e7d21f8e.
- **What:** Focused re-review of decb7b5.
- **Why:** Confirm the recovered OCR labels and the new scorer pairing before accepting the dev gold.
- **Outcome:** Labels accepted: all 58 recovered spans verified, 20 visually checked (incl. all 10 from review 1), all 14 remaining nulls are real OCR losses, non-description fields unchanged across 480 targets. Findings: (medium) a duplicate prediction can take credit for another null-description row in a shared account/date scope (no current case); (medium) blanking a wrong description raised field exactness 215/233 to 215/232; (medium) exclusion inventory lacks the revised manifests, indexes and 48 target hashes; (low) aligner not pinned.
- **Next:** Sol 980aab79 closes the two scorer exploits and pins the aligner; the exclusion inventory refresh follows the sealed build.
- **Links:** review `F:/projects/finance-models-data/bench/reading-v1/public/reviews/gold-review-2.md` (local), decb7b5.

### 2026-11-19 M3 scorer exploits closed; public dev gold accepted

- **Who:** GPT 6.2 Sol (medium), task 980aab79; accepted by Claude Opus 5.5 (orchestrator).
- **What:** Null-description pairing is now strictly 1:1 after keyed matching; a blanked description on a gold row with text counts as a wrong field; the aligner is pinned to decb7b5; plan §11 deviation recorded.
- **Why:** Gold re-review 2 found duplicate-credit and blank-to-gain exploits.
- **Outcome:** Synthetic checks: duplicate prediction 2/2 matched before, 1/2 after; blanking a wrong description 5/15 to 5/14 before (score rose), 5/25 to 5/25 after (no gain). New manifests: dev 908f6167, seen-family 61a1ee6c. Public dev gold accepted without a third review (scorer-only fixes with explicit checks). Model replays: pending.
- **Next:** After the sealed build, refresh the exclusion inventory from the hash handoff, then the M4 overlap check; queued stock-9B and v5.3 scores run against the revised gold.
- **Links:** 12c026e, decb7b5; handoff `F:/projects/finance-models-data/bench/reading-v1/public/reviews/gold-review-2-exclusion-hashes.json` (local).

### 2026-11-19 M3 sealed build

- **Who:** GPT 6.2 Sol (high), task 23524ea9.
- **What:** Built and pinned the sealed reader test outside Git: 240 parents (120 seen f01-f04, 120 unseen f05-f08; 30 per EN/FR x CAD/USD cell), 480 native/OCR inputs, 80 ledgers with 400 Decimal-gold history questions (all replayed through the tool contract). Ran the M4 Phase A overlap check (12 layouts, 12 smoke fixtures).
- **Why:** Sealed holdout for the 9B reader, and proof that M4 training data does not overlap it.
- **Outcome:** 11 of 14 phenomena present in both input types and both cohorts. NBSP, narrow NBSP and the fi ligature are in the source PDFs (NBSP 32 seen / 60 unseen parents; narrow NBSP 28/60; ligature 117/120) but normalize away at intake (zero literal intake hits). Overlap: 0 content, 0 exact layout, 1 structural-relative layout match, so M4 admission is blocked pending adjudication. Six font resource-name failures on first attempt; retry with fixed designs completed all 240. Sealed root manifest 034e8b76.
- **Next:** Custodian helper (Sol b28f2276) adjudicates the match, applies the public pin handoff and freezes the exclusion file; independent sealed gold review (Sol 70423d80).
- **Links:** ba330db; [sealed build](../reports/m3/sealed-build.md); [overlap receipt](../reports/m3/sealed-overlap-receipt.json).

### 2026-11-19 M3 exclusions frozen; M4 layout f09 retired

- **Who:** GPT 6.2 Sol (high) custodian helper, task b28f2276; M4 builder task f6ac30a2.
- **What:** Adjudicated the structural-relative finding, applied the public pin handoff (2 manifest pins, 56 hashes incl. 48 revised targets) and froze `configs/reader/m3-exclusions-v1.json`.
- **Why:** Keep unseen reserved families out of M4 training.
- **Outcome:** The match was a prohibited unseen_reserved relative: M4 admission BLOCKED until M4 train layout f09 (activity-day register blocks) is retired; no M4 layout may group the register into activity-day blocks. All other overlap counts 0. Frozen exclusion SHA-256 32506ac7. Smoke PDFs are not byte-reproducible (0/12).
- **Next:** M4 phase B1 (Sol f6ac30a2): replace f09, freeze recipe and dev layouts, deterministic PDFs if feasible, admission request; then custodian recheck.
- **Links:** 9b0694e; [overlap receipt](../reports/m3/sealed-overlap-receipt.json).

### 2026-11-19 tm-cat R1-dev veto: FAIL

- **Who:** Claude Haiku (local, counts only), veto part 2; decision by Claude Opus high, task a9878b5c.
- **What:** Scored recipe C (local retrain, descriptions off) and the zero-shot stock 4B on private R1-dev.
- **Why:** S4 gate: no R1-dev drop > 1 pt vs the zero-shot 4B.
- **Outcome:** Top-1 all: C 32.84%, stock 4B 39.30%, delta −6.47 pts (limit −1.0): FAIL. Wall time: C predict 3,887 s, stock 4B 6,048 s. Caveat: the wrapper does not forward `--descriptions-off`; the runner was invoked directly with it and scored via `--pred` (no scoring code changed). GPU hit 95-100% during the 4B run.
- **Next:** S4 go/no-go (Opus high) checks the comparison is like-for-like and records the decision; plan rule on fail: stop, record, release the benchmark only.
- **Links:** private result `private/lab/opencat/r1dev-veto-c.json` (local, counts only); [open-cat plan](../planning/plans/2026-11-16-open-cat-line.md).

### 2026-11-19 M3 sealed gold review 1: approved with fixes

- **Who:** GPT 6.2 Sol (medium), task 70423d80; fixes by Sol (high), task da23d524.
- **What:** Independent review of 32 sealed parents (64 inputs, 1,640 row instances) and 30 recomputed history answers. Review stays in the sealed root.
- **Why:** Gold must be checked before any model is scored on the sealed test.
- **Outcome:** 7 recoverable OCR description nulls across 4 parents (0.85% of OCR rows; parent 95% upper 26.4%). Scorer gap: an exact copy of the gold misses 26 of 820 sampled OCR rows (null date, null account or null-description collisions); all 820 native rows pair. History 30/30 correct (95% upper 9.5%). The public aligner cannot be replayed on sealed gold (it would break 193 correct wrapped values).
- **Next:** Sol da23d524 repairs the 7 labels in the sealed wrapping logic, makes the scorer self-match 100% of exact gold on sealed and public inputs, and refreezes the exclusion file.
- **Links:** sealed review (local, sealed root only); ba330db.

### 2026-11-19 Open-cat S4: NO-GO; tm-cat-0.6b and tm-gate leave v0

- **Who:** Claude Opus 5.5 high (S4 owner), task a9878b5c; re-scope by Claude Opus 5.5 orchestrator.
- **What:** S4 go/no-go for the open categorizer line; NORTHSTAR and ROADMAP M1/M2 re-scoped.
- **Why:** Two S4 gates failed: 4B transfer +0.47 pp (CI90 [−4.08, +4.79], needs +2) and R1-dev veto (C 32.84 vs zero-shot stock 4B 39.30 top-1, −6.47 pts, limit −1.0; every slice lower). The veto is valid despite the input-format difference (stock 4B descriptions on/1,024 tokens; C descriptions off/512 as trained); the best descriptions-on 0.6B arm (37.08) also misses. The E-dev bar vs TF-IDF+LR and stock 9B was never given a paired CI.
- **Outcome:** NO-GO. No S5/S6; E-test stays sealed, no ticket spent; recipe C adapters stay unreleased. tm-cat-0.6b is out of Open v0; tm-gate deferred; v0 categorization is suggest-only, with the suggester chosen at M7 from stock, untrained candidates. Only the na-txcat-v0 benchmark may be released, after its own gates.
- **Next:** M1 closes as benchmark-only S7, parked behind the 9B reader (M3/M4). Optional diagnosis: stock 4B on R1-dev with descriptions off at 512 tokens (Claude-only, counts only).
- **Links:** f0e70cc; [open-cat plan §9/§11](../planning/plans/2026-11-16-open-cat-line.md); [STATUS](../reports/opencat/STATUS.md); [NORTHSTAR](../NORTHSTAR.md).

### 2026-11-19 M3 sealed gold repaired; scorer self-match 100%

- **Who:** GPT 6.2 Sol (high), task da23d524; accepted by Claude Opus 5.5 orchestrator.
- **What:** Scanned all 240 sealed OCR parents and repaired descriptions inside the sealed wrapping logic (custody receipt keeps original aligner provenance). Generalized scorer fallback pairing for rows with null key fields.
- **Why:** Sealed gold review 1 found recoverable OCR nulls and exact gold not self-matching.
- **Outcome:** 32 descriptions repaired across 28 parents (incl. all 7 flagged); 54 stay null. Exact-gold self-match 100%: 480 sealed inputs (12,608 rows), 240 public dev (5,242), 240 seen-family (5,304). Exploit checks hold (no duplicate credit; selective abstention penalized). Scorer fab347a1; sealed root manifest d6c8f576; exclusions refrozen 853dc4e9. Sealed and public gold accepted without a further review round (verified self-match + exploit checks).
- **Next:** Re-score the cached stock-9B / v5.3 dev predictions with the new scorer; M4 re-pins 853dc4e9 before the custodian admission recheck.
- **Links:** cdeb52f; sealed review and receipt (local, sealed root).

### 2026-11-19 User pause after current checks; classifier training to be rethought

- **Who:** User decision; recorded by Claude Opus 5.5 orchestrator.
- **What:** Finish the checks already running (M4 phase B1, stock-9B M3 dev run, re-scores, M4 admission recheck), then pause. No new launches (M4 pilot/bulk, comparator, cloud) until further instruction. Hourly auto-launch cron removed. User note: the classifiers need a better training approach and better data.
- **Why:** User direction.
- **Outcome:** in progress (checks finishing).
- **Next:** Await user instruction; open topic: a better classifier training method and data source.
- **Links:** ROADMAP Now board.

### 2026-11-19 M4 phase B1 done: recipe frozen, f09 replaced

- **Who:** GPT 6.2 Sol (high), task f6ac30a2.
- **What:** Froze the M4 recipe (12 train + 4 disjoint dev layouts). f17 replaces retired f09 with separate debit and credit registers; f18 replaces the date-cell calendar with one tile per transaction. Prepared the admission request and smoke fingerprints.
- **Why:** The custodian found f09 was a structural relative of an unseen_reserved family.
- **Outcome:** Recipe SHA-256 1faad36c. WSL reproduced 12/12 smoke PDF byte hashes and 12/12 normalized intake fingerprints (144 rows, 17 pages). The request still pinned the old exclusions 32506ac7, so admission stays blocked until the custodian rechecks against 853dc4e9. Still open: OCR permissions, the shared rows-v1 prompt, and pilot inputs.
- **Next:** Custodian recheck (Sol high, dd2a9b1f). Then pause: no pilot until the user says so.
- **Links:** fd01ed1; configs/reader/m4-data-v1.yaml; reports/m4/admission-request.json.

### 2026-11-19 M4 B1 admitted by custodian

- **Who:** GPT 6.2 Sol (high), custodian helper, task dd2a9b1f.
- **What:** Rechecked 12 train + 4 dev layouts and 12 smoke fixtures against exclusions 853dc4e9 and the sealed bench (aggregates only).
- **Why:** The B1 request pinned the older exclusions 32506ac7; the refreeze added 60 content hashes.
- **Outcome:** PASS. 0 exact-content, fingerprint or normalized-intake overlaps; layout hashes 4 expected shared, 0 unexpected; structural relatives 0/64 reserved comparisons (positive control from the prior checker reproduced).
- **Next:** Paused per user. Before the pilot: reconcile the recipe's exclusion pin to 853dc4e9 and approve training inputs and the OCR bundle.
- **Links:** 3c53d07; reports/m3/sealed-overlap-receipt-m4-b1.json.

### 2026-11-19 M3 public dev scored: stock 9B and v5.3 control

- **Who:** GPT 6.2 Sol (medium), task cd76d59d; spot-check by Claude Opus 5.5 orchestrator.
- **What:** Re-scored the completed stock Qwen3.5-9B dev run (440/440) with scorer fab347a1 against dev manifest 908f6167; ran and scored the v5.3 4B negative control; paired comparison.
- **Why:** M3 needs a stock baseline and a negative control before any 9B training.
- **Outcome:** Stock 9B extraction headline 0.0666 (CI90 0.038 to 0.096); history exact-supported 0.000. v5.3 headline 0.0014 (CI90 0.0006 to 0.0023), so the control passes (≤ 0.30); 186 history call-budget errors. Paired v5.3 − stock −0.065 (CI90 −0.095 to −0.036). Spot-check: stock schema-valid 9.6%, strict JSON 10.4%, row recall 0.092, row precision 0.822, signed amount exact 0.938 on matched rows; all 240 windows finished with `stop`, 215 end with a code-fence character; history made 35 tool calls for 200 questions. The low stock score is likely dominated by output-format or harness loss, not reading. Not yet a trustworthy baseline.
- **Next:** Paused per user. When resumed: diagnose fence/cleanup parsing and the history call loop, then re-score (no rerun needed if parsing alone).
- **Links:** runs/stock/192482c83efd935fd3d8/rescore-fab347a1, runs/v53/155cce1ca24cf7431124 (local, public bench).

### 2026-11-24 Handoff written; north-star rethink open

- **Who:** Claude Opus 5.5 orchestrator, at the user's request.
- **What:** Wrote a handoff prompt covering project state, the M3 scoring/harness bug (fix #1), why the classifiers look worse (private vs open line, different metric), and the proposed north-star rethink (offline toolkit: reading bench, generator, exact-money harness, conditional tm-reader-9b, categorizer as a local recipe).
- **Why:** User asked to capture everything discussed; real financial data is scarce publicly, so the north star may change.
- **Outcome:** Handoff committed. Project still paused.
- **Next:** User decides on the north-star rewrite; recommended first action on resume is fix #1 (Sol medium).
- **Links:** [handoff](../planning/handoffs/2026-11-24-handoff.md).
