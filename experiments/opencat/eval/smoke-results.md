# Fictional smoke checks ? 2026-11-16 revision

Executed on the user's Windows desktop with Python 3.12.14, numpy 2.5.3 and
scipy 1.18.1. All reads and generated artifacts stayed in eval, aside from Python
runtime/package imports. No private input, model run, commit or push.

## Fixture equivalence

Compared the saved original bootstrap implementation with the new implementation:
all **60 paired point estimates** (six metrics ? ten fixture slices) were exactly
identical. Full per-system metric dictionaries were also identical.

| System / metric | Before | After |
| --- | ---: | ---: |
| fake-a all top1 (n=40) | 0.8 | 0.8 |
| fake-b all top1 (n=40) | 0.65 | 0.65 |
| fake-a headline top1 (n=26) | 0.8461538461538461 | 0.8461538461538461 |
| fake-b headline top1 (n=26) | 0.8846153846153846 | 0.8846153846153846 |

Missing prediction counts remain 0 and 1. Additionally, all six metric draw arrays
and three frozen-threshold gate draw arrays matched a row-expansion oracle for
20 paired replicates at rtol/atol 1e-14; gate point estimates matched exactly.
This checks weighted statistics, paired multiplicity, rename context and gate CP.

## CLI and privacy checks

- Sealed invocation without a ticket refused (exit 2); private refusal emitted `0`.
- A fresh temporary copy of the three fictional JSONL inputs was frozen and its
  use-1 ticket accepted: exit 0, stdout `40 2`. This was repeated after final edits.
- Adding the requested generator changes the fixture inventory. The fictional
  manifest and example ticket were updated, preserving all episode/prediction
  bytes and old operational ticket history. The revised example accepted once
  (exit 0, `40 2`); reuse refused (exit 2, `0`). Manifest verified afterwards.
- Private JSON retains named allowlisted fields and indexed names. Unknown keys
  refuse; JSON contains no unrounded_values. `--keep-replicates` produced NPZ
  float arrays loadable with allow_pickle=False and indexed keys only.
- An injected RuntimeError containing a sentinel string emitted only `0`, exit 2.
  A malformed private command also emitted only `0` without argument details.

## Scale timing

Command from repository root:

```powershell
.venv/Scripts/python.exe experiments/opencat/eval/fixtures/make_scale.py
```

Final full score subprocess wall time: **14.298351800069213 seconds**, exit 0,
including startup, manifest verification, input loading, all reports and bootstrap.
20,000 randomly generated fictional episodes, 400 ledgers, three systems, three
system pairs, 12 slices, six metrics, B=2000. Seed 20261116 generates the data;
bootstrap seed is 1729. Thresholds were absent in scale timing. Target <180s met.
Earlier run: 14.635200200136751 seconds. Generation time is outside scorer timing.
Artifacts are ignored under smoke-output/scale-uujcqg8y/.

No product-performance or release claim follows from these fictional checks.
Open questions: none.
