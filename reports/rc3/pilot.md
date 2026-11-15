# rc3 pilot (S0): counts only

## S0 baselines

Counts and rates only; no descriptions, merchants, amounts or row ids. Source: `private/lab/rc3/pilot/baselines.json`.

- G1 (1,294 rc2 rows, frozen folds): **PASS**, unseen coverage 0.5, precision 0.9923.
- Split: cut 2026-06-01, split sha256 `26cb1b1b0d862313863a39176d143ef1fb84a189b6195691fc664da7b9942554`; matcher pairs crossing the cut moved to confirm: 0 of 49 found.

### Tune: grouped-by-mk2 CV (all held-out rows unseen)

| method | rows | coverage (CI95) | precision (CI95) | CP lb95 | top-1 incl. sugg. |
| --- | --- | --- | --- | --- | --- |
| rc2 | 1697 | 0.469 (0.357-0.589) | 0.990 (0.974-0.999) | 0.980 | 0.722 |
| memory-only | 1697 | 0.000 | - | - | - |

### Tune: forward-chained warm replay

| population | rows | s | seen cov | unseen u | silent cov (CI95) | silent precision | top-1 incl. sugg. | top-1 unseen | top-3 asked | burden/100 (CI95) | asks |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rc2 overall | 1697 | 0.690 | 1.000 | 0.346 | 0.797 (0.746-0.841) | 0.980 (cp lb 0.971) | 0.876 | 0.627 | 0.701 | 75.07 (52.368-105.335) | 344 |
| rc2 month 3+ | 1392 | 0.721 | 1.000 | 0.357 | 0.820 (0.760-0.864) | 0.979 (cp lb 0.969) | 0.886 | 0.627 | 0.696 | 73.06 (47.413-110.866) | 250 |
| memory overall | 1697 | 0.690 | 1.000 | 0.000 | 0.690 (0.616-0.756) | 0.997 (cp lb 0.993) | 0.688 | 0.000 | 0.000 | 127.52 (100.458-159.207) | 526 |
| memory month 3+ | 1392 | 0.721 | 1.000 | 0.000 | 0.721 (0.631-0.787) | 0.997 (cp lb 0.991) | 0.718 | 0.000 | 0.000 | 116.09 (87.442-152.602) | 389 |

### Tune: month-1 cold start (first statement per account, empty memory, grouped-CV model)

| rows | silent coverage | precision (cp lb95) | top-1 incl. sugg. |
| --- | --- | --- | --- |
| 142 | 0.669 | 0.990 (0.943) | 0.866 |

### Confirm use 1 of 6 (baseline, rc2 method, aggregates only)

Ticket sha256 `5ecfc02694505348b2df2f0b9fc30edd82a0fe3c8b61843240d236d0e654a439`.

| population | rows | s | seen cov | unseen u | silent cov (CI95) | silent precision | top-1 incl. sugg. | top-1 unseen | top-3 asked | burden/100 (CI95) | asks |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| confirm overall | 749 | 0.705 | 1.000 | 0.321 | 0.800 (0.748-0.841) | 0.948 (cp lb 0.927) | 0.848 | 0.588 | 0.640 | 128.3 (75.996-191.919) | 150 |
| confirm month 3+ | 749 | 0.705 | 1.000 | 0.321 | 0.800 (0.748-0.841) | 0.948 (cp lb 0.927) | 0.848 | 0.588 | 0.640 | 128.3 (75.996-191.919) | 150 |

### Tune: levers hook (paired base vs levers, same folds and replay; levers.py as authored, not re-tuned)

| view | base | levers | delta pts (CI90) |
| --- | --- | --- | --- |
| grouped-CV unseen coverage | 0.469 | 0.478 | 0.94 ([-3.53, 6.05]) |
| replay overall silent coverage | 0.797 | 0.803 | 0.59 ([0.0, 1.26]) |
| replay month 3+ silent coverage | 0.820 | 0.825 | 0.43 ([-0.18, 1.07]) |
| replay overall silent precision | 0.980 | 0.974 | |
| replay overall burden/100 | 75.07 | 83.26 | |

Rule fires (correct/fires): CV R2 45/45, R3 5/5; replay R2 2/2, R3 1/1. Memory preempts most rule hits in replay.

## Ceiling and label-noise tagging (Opus medium, single annotator)

Unfiled tune-replay sample (n=150): A descriptor-sufficient 50.0%, B needs amount/context/other leg 8.7%,
C user-only knowledge 26.7%, D policy-ambiguous 14.7%; **C+D 41.3%** (pilot rule 3 threshold 45%: not triggered).
Blind second pass vs gold (300 rows, 44 unsure): disagreement 3.9% overall, 2.9% silent (n=140), 5.2% unfiled (n=116).
Implied realistic silent-precision ceiling ≈ 97%.

## Harness review caveats (Opus medium, verdict TRUST WITH CAVEATS)

- No forward leakage in replay or confirm; confirm use 1 ran on code identical to the ticketed blob for all confirm paths.
- Seen coverage 1.000 is **by construction**: silent rows write back the label memory already holds, so the
  conflict branch never fires and a wrong first label stays silent. This is the main precision risk (memory hygiene).
- Replay thresholds are tuned on app labels that include the model's own silent outputs, which flatters tune
  precision (tune 0.980 vs confirm 0.948).
- "Cold start" uses grouped-CV models trained on later-dated tune rows and (account, mk2) memory; treat it as indicative.
- Levers CI90 lower bound is exactly 0.00 (not "above 0"). The CP bound labelled lb95 is one-sided 97.5% (conservative).
- Post-review code fixes (no reruns; confirm use 1 unaffected): CV class weights from fold-train rows only; rule-category
  guard checks the mapped name; pool report prints an account count, not account keys; tickets copy the harness source.
