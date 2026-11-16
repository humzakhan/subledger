# Open-category evaluation

Python 3.12; dependencies: numpy and scipy only. Run from the repository root.
All included merchants, ledgers, categories and predictions are fictional.

```powershell
python -m experiments.opencat.eval.score --set experiments/opencat/eval/fixtures --pred experiments/opencat/eval/fixtures/fake-a.jsonl experiments/opencat/eval/fixtures/fake-b.jsonl --ticket experiments/opencat/eval/fixture-ticket.json --private --out experiments/opencat/eval/smoke-output
```

The included set is sealed. Its example ticket permits one scoring invocation
containing both systems. Repeating it refuses. The append-only `fixtures/tickets.jsonl`
records the completed smoke use, so the example ticket is already exhausted.
The ledger
is operational state, excluded from the manifest. Never clear a real sealed-set
ledger to rerun scoring. Tickets are trusted operator authorizations, not signed
credentials; filesystem permissions must prevent unauthorized ticket issuance,
manifest replacement or ledger modification. Failed scoring after consumption
still spends the ticket. Concurrent consumption fails closed via an exclusive
lock; a crash may require an operator to inspect and remove the stale lock.

## Contracts and freezing

`episodes.jsonl` contains UTF-8 episode objects: `episode_id`, `ledger_id`, `source`,
`jurisdiction`, `taxonomy_id`, `taxonomy_kind` (canonical/native/renamed/unseen),
nonnegative integer `k`, nullable `rename_of`, `vendor_key`, boolean `unseen_vendor`,
`candidates` (unique `cat_id`, `label`, `description`), `gold_cat_id`, and `tags`.
Additional fields are ignored. Amount strings are never parsed or converted.
Rename copies retain taxonomy, ledger, category IDs and gold; `rename_of` names
the original episode. Originals and twins must occupy the same ledger cluster.

Each prediction has `episode_id`, `system`, a complete `scores` mapping over the
episode candidates with finite numeric values, and nullable `p_correct` in [0,1].
One file may contain several systems. Duplicate predictions and unknown episode
IDs refuse. Missing predictions count as wrong (also counted separately), and
have no calibration probability. Entirely absent systems cannot be inferred.

Call `manifest.freeze(set_dir, seed, note, sealed=True)` once after preparing a
set. `manifest.verify(set_dir)` checks the exact recursive inventory, hashes and
nonblank JSONL row counts. Freeze refuses to overwrite a manifest; symlinks are
rejected. Keep reports and tickets outside the frozen directory. Operational
`tickets.jsonl` and `.tickets.lock` are reserved filenames. The manifest SHA is
the SHA256 of its exact bytes, available through `manifest.sha256(path)`.

Ticket fields: `set_manifest_sha`, `allowed_systems` (list of system strings),
`use_number` (starting at 1), `max_uses`, and ISO `created_time`. Use numbers are
global to the set manifest, not per ticket, and must increase consecutively.

## Thresholds

`gate.fit_threshold(probabilities, correctness, calibration_set_sha=...)` returns
a frozen dataclass; serialize it with `dataclasses.asdict`. It selects the smallest
observed probability threshold whose empirical precision meets the target,
including all tied probabilities. No feasible threshold uses a finite sentinel
just above 1 and zero coverage. Null probabilities abstain but stay in the coverage
denominator. Fitting does not promise the target will hold on another set.

For `--gate-threshold-from FILE`, use `{"systems": {"system-name": {...dataclass fields...}}}`.
Each system must have a threshold with `fitted_on: "calibration"`,
`calibration_set_sha`, `threshold`, `coverage`, and `target_precision`.
`apply_threshold(..., frozen, evaluation_set_sha=...)` rejects the calibration
set itself. The scoring CLI never fits thresholds. The caller must supply honest
calibration provenance; metadata cannot prove which data an external caller used.
The CP bound is one-sided 95% (beta quantile at .05); zero successes or no silent
rows yields lower bound 0, and undefined precision is null.

## Reports and method

Top-1 and top-3 use descending score with ascending category ID for ties. Macro-F1
averages over the union of observed gold and predicted `(taxonomy_id, cat_id)`
classes; missing predictions add false negatives. Every metric has its eligible
row count `n`; rename `n` counts twins/pairs. Rename drop is original accuracy
minus twin accuracy, restricted to pairs; slices select twins and use originals
as context. ECE uses 10 equal-width bins, [0,.1), ... [.9,1], over non-null
probabilities only. Reports cover all rows, the **headline k=0**, each taxonomy
kind, tag and source. Paired differences are first system minus second on shared
predicted IDs only (separate from the full-set missing-as-wrong scores). Ledger
clusters are sampled with replacement 2,000 times using seed 1729; duplicates
retain their multiplicity. CI90 uses percentile quantiles; undefined replicates
are omitted with their count reported. Point estimates, bounds and bootstrap
draws retain unrounded values. Four fictional clusters establish smoke behavior,
not statistical or product performance evidence. Latency is outside this harness.

`--private` keeps readable keys from a fixed report vocabulary, with numeric/null
leaves only. Systems become `system_1..N` in CLI `--pred` order (first occurrence
within each file); sources and tags become `source_1..N` and `tag_1..N` in sorted
input-name order. Comparisons become `system_i minus system_j`. Fixed slice keys
include `all`, `headline_k0` and `taxonomy:canonical/native/renamed/unseen`.
Any other key or string value raises. Markdown/stdout contain counts only;
private errors, including unexpected exceptions and argument errors, emit only
`0` and exit 2.

`run(args)` returns the full report including `unrounded_values`. JSON excludes
these arrays by default and with `--keep-replicates`. That flag writes a separate
compressed `replicates.npz`: numeric arrays only, keys
`comparison_I_slice_J_metric_K` (one-based report insertion order). Interpret the
indexes through report.json: comparison, slice, then metric order. The same indexed
NPZ format is used in public and private modes; load with `allow_pickle=False`.

Bootstrap rankings, hit flags, class indexes, probability bins and rename drops
are cached once per system. Each slice/pair aggregates ledger numerator/denominator,
class tp/fp/fn and calibration-bin count/probability/correctness statistics. Each
replicate uses one RNG draw plus bincount to obtain ledger multiplicities; both
systems and every metric use those same weights. Weighted sums compute all six
metrics and, when thresholds are supplied, all three gate fields together.
Point estimates retain the original metric implementation. Seed 1729 remains
fixed; CI samples should not be treated as a bitwise compatibility contract when
RNG consumption changes. Aggregated floating-point sums can differ from row-order
sums at machine precision; fixture point estimates are exactly unchanged.

Run the fictional scale generator directly (avoids writing Python bytecode into
the sealed fixture inventory):

```powershell
.venv/Scripts/python.exe experiments/opencat/eval/fixtures/make_scale.py
```

It creates a temporary directory under ignored `eval/smoke-output/`, generates
20,000 episodes, 400 ledgers, three systems and 12 slices, freezes the set, runs
the full scoring CLI with B=2000 and prints wall time and the artifact location.
Generated data is not committed. No thresholds are included in this timing;
gate sufficient statistics were separately checked on fictional fixtures.

The fictional fixture manifest was revised to inventory `make_scale.py`; episode
and prediction bytes are unchanged. The example ticket references the revised
manifest and has been consumed once. The operational ledger retains both the
original and revised manifest history. Do not reset it to repeat the example;
copy the three JSONL inputs to a temporary directory and freeze that copy.

No release gate is declared passed by the scorer. Apply the plan's model,
precision-bound, sample-size, coverage and provenance gates to the unrounded
results separately.
