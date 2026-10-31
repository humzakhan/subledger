# synth5 implementation handoff — 2026-10-31

Implemented in `src/finlab/lab/synth5/`. CLI commands and priors are in its
README; public/fictional counts for every category are in
`lexicon/counts.json` (909 public entries, 128 fictional; all 23 categories).
User explicitly authorized local Windows execution on fictional data and
prohibited Claude/hosted calls. No private directories were read, no Claude
review or test suite was run/authored. Existing `lab-train` extra was installed
through uv; no dependency manifest/lock changes.

Executed, from this worktree (`uv run --quiet --extra lab-train python` prefix):

```text
-m finlab.lab.synth5.author_lexicon
-m finlab.lab.profile build --rows tests/fixtures/lab/diagnose-rows.jsonl --name synth5-fictional --output .synth5-profile.json
-m finlab.lab.synth5 generate --profile .synth5-profile.json --persons 200 --months 12 --seed 20261031 --out .synth5-output
-m finlab.lab.synth5 gate --out .synth5-output
-m finlab.lab.synth5 gate --out .synth5-output --leak tests/fixtures/lab/diagnose-rows.jsonl
-m finlab.lab.synth5 realism --real tests/fixtures/lab/diagnose-rows.jsonl --out .synth5-output --seed 20261031 --report .synth5-output-realism.json
-m finlab.lab.synth5 blind-sample --real tests/fixtures/lab/diagnose-rows.jsonl --out .synth5-output --seed 20261031 --dest .synth5-output-blind
```

Fictional outputs remain worktree-local and untracked. The profile fixture has
40 rows / 4 statements. Final generated dataset: 93,052 rows, 19,200 pairs
(4,800 positives and 14,400 negatives). Gate: zero failures, exit 0. Strict leak:
5 substring flags, no token or recurring-amount flags, exit 1. Initial authoring
run caught missing refund markers on controlled negative shopping credits;
fixed before final run. An intermediate overbroad amount-repetition heuristic
was corrected to actual 25..35-day exact-amount recurrence.

Realism command completed and exited 1: masked AUC 1.000 [1.000,1.000],
real-vs-real .9925 [.970643,1.000], unmasked 1.000 [1.000,1.000]. Masked threshold
passes numerically but the nearly saturated baseline is weak evidence. JS gate
fails for direction, shape ngrams and token count; category and merchant-repeat
pass. Tiny-source balanced sample is 40 real + 40 synthetic. No realism success
or real-data relevance is claimed. Full metric artifact: `.synth5-output-realism.json`.
Blind sample: 100 rows plus separate answer key; real sampling with replacement
is explicitly reported because only 40 fixture rows exist. No human blind test
was conducted. A second generation had identical SHA256s for both categorizer
files and matcher pairs.

Remaining: profile v1 does not export per-category duplicates. Optional extension
uses reuse probabilities, and exact duplicate matching remains unimplemented.
Public amount medians are authored assumptions, not measured StatCan quantiles.
The public inventory has not received the requested independent Claude audit
because this task forbids Claude. The five strict overlap findings and failed JS
gate remain visible; do not treat the output as accepted v5 training data.
Future parent-run real-data evaluation must stay outside this agent's access.
