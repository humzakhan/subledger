# Fresh tests: how to measure on statements the models have never seen

A fresh test answers one question: how well do the frozen final models
(`private/lab/models/final/`, see [models](models.md)) work on statements that
arrive after everything else was fixed? Each set is used **once**. Tooling lives
in `experiments/fresh/`; all outputs stay under `private/lab/fresh/<set>/`
(outside the repo). Printed output is counts only.

## The five steps

1. **Register by date.** Add the new statements to `real-v1/manifest.jsonl`
   with manifest split `fresh` (reserved: it is gated like `holdout`; work tools
   skip it), then extract them with `extract.py --split fresh` (exclusive
   receipt per manifest hash) and run `ledger.py`. Then
   `python experiments/fresh/register.py --set fresh-1 [--after-date YYYY-MM-DD]`.
   It picks only `fresh` statements by period end, bank and file hash and never
   reads rows. The default date is the latest period end among the rc1 holdout and
   every earlier fresh set; a statement that starts on or before it is refused.
   It also refuses if the set exists, nothing is selected, a statement is in an
   earlier fresh set, or its file hash matches a work/holdout statement. It
   records the sha256 of `FINAL.json` and of every repo module the final models
   execute (static import closure); pack, freeze and score refuse if either
   changed. CSV-only cycles are tracked by their `<bank>-<account>:<cycle>` ledger
   key as well as the manifest id.
2. **Label blind.** `python experiments/fresh/pack.py --set fresh-1` builds a
   review queue with no suggestions (category blank, confidence and reason
   constant); it refuses a registered statement with no rows. Opus or the accountant labels every row, including `unsure`, and
   every candidate transfer pair, with the review UI:
   `python -m finlab.lab.review --holdout-queue <fresh-1>/category-queue.csv`
   (and `--holdout-links`). The UI gate accepts only the rc1 pack and
   `private/lab/fresh/fresh-N/`. Nobody else opens the files.
3. **Freeze.** `python experiments/fresh/freeze.py --set fresh-1 --models final`
   writes `gold-freeze.json` only at 100% reviewed. It stores hashes of the gold
   and of every final model file (checked against `FINAL.json`), and checks that
   no id, descriptor, amount, date or link leg was edited since the pack (only
   labels may change).
4. **Score once.** `python experiments/fresh/score.py --set fresh-1 --models final`
   verifies all hashes, then reports aggregates only: household categorizer
   (silent coverage and precision, Clopper-Pearson, cluster bootstrap by
   statement and merchant, unseen-merchant slice) and matcher (preselected
   TP/FP, recall, tie groups). It writes `score.json`, `score.started` and
   `SPENT`. A second run is refused. `score.json` records the seeds (categorizer
   intervals 20261103, matcher intervals 20261201) and the meaning of "unseen":
   merchant key not in the household-cat-rc2 lookup/conflict keys, that is not
   among its real train+dev fit rows. The business categorizer is hash-verified
   only; it is scored by its per-client protocol.
5. **Only then train.** A spent set may join training for a **new** release
   (rc3 or later) and never for the frozen final. Unspent sets are never used for
   training. Builders call `common.training_blocked_statements(lab,
   release_is_new=...)` (in `finlab.lab.fresh`) to get the statement ids they
   must exclude, or `refuse_blocked(rows, release_is_new=...)` to fail on a hit.
   The rc2 builder inputs (`experiments/rc2/prep.py`, `cat_arms.py`) already call
   it with `release_is_new=False`; an rc3 builder must call it with `True`. The next
   test needs a new set: `fresh-2`, from statements that arrived later.

## rc2.1 (interim release) <a id="rc21"></a>

`--models rc2.1` on `register.py`, `pack.py`, `freeze.py` and `score.py` pins and scores the interim
release in `private/lab/models/rc2.1/` (rc2 household categorizer + H0 harness + H3 9B reranker, suggest-only;
see [models](models.md)) instead of `final`. `--models final` is unchanged, and a register without a `models`
field is `final`. A set is bound to one model set: the register records `models` and `rc21_json_sha256`
(the sha256 of `RC21.json`) and pack, freeze and score refuse a different `--models`. `RC21.json` is verified
before every step like `FINAL.json`: every file's sha256/size, the Qwen3.5-9B GGUF and llama-server by path
under the data root, the replay inputs (`pool.jsonl`, `split.json`, the rc2 fit rows and synthetic inputs),
the git blob and sha256 of the rc3 modules, the packaged chain list and category guide against the repo, and the
confirm-03 ticket sha256. The register also pins the import closure of `harness`, `candidates`, `rerank`,
`build_chain_list` and `pool` (24 files for rc2.1, 16 for final); `experiments/fresh/rc21.py` joins the pinned tooling.
The package is built once by `experiments/fresh/package_rc21.py`.

`score.py --models rc2.1` writes the same two blocks as `final` (household-cat-rc2 cold-start model: silent
coverage and precision; matcher) plus `household-rc2.1-h0-h3`, the household categorizer under the **H0 warm
replay** as in confirm-03 (`experiments/fresh/rc21.py`):

- One full-timeline replay: each month is fitted on earlier months only, with the labels the app would hold
  (gold for asked rows, its own output for silent rows). The base is rc2.1 **without** the reranker; the candidate
  reranks every asked fresh row with the frozen H3 v2 prompt (temperature 0, seed 0). Silent rows do not change.
- Reported: top-1 including suggestions (base vs with rerank, paired, merchant-cluster bootstrap CI90 with the
  harness seed 20261114, 1,000 draws), asked-row top-1 and top-3 (pick first), burden per 100 rows (paired delta,
  also relative), silent coverage and precision by source, and the parse-fallback count (invalid 9B picks fall back
  to the H0 list). The plan section 7 gates are not applied; compare with the pre-registered fresh-1 expectations.
- **Warm-up rows**: all usable rows of `private/lab/rc3/pool.jsonl`: the rc2 fit rows (train + dev) and the
  **spent** rc1 holdout (cleared for rc3+ use by plan D6; the same rows confirm-03 replayed). The scorer asserts that
  every pool source is `work`, `dev` or `holdout`, that the rc1 holdout has its `score.json`, that no pool statement
  belongs to any registered fresh set, and that every fresh row is dated after the latest pool row and is not in the
  pool. Earlier spent fresh sets are not added as warm-up. The replay is initialised with the pool rows only.
- Fresh rows with gold `unsure` are left out of the replay (the pool convention) and counted; the cold-start
  block still scores a silent prediction on them as wrong. Replay artifacts with row ids go to
  `private/lab/fresh/<set>/rc21/`, never into stdout.

Dry run without a set (spends nothing, writes under `private/lab/rc3/h3/rc21-dryrun/` only, never under `fresh/`):
`uv run --extra lab-train python experiments/fresh/score.py --models rc2.1 --dry-run-scope tune` verifies
`RC21.json`, runs the same replay, rerank and report code on the tune rows, and checks it reproduces the stored
H0 records, top-10, candidate lists, measured 9B prompts and picks, and the h3.md paired numbers.

## Guarantees and limits

- The final models are pinned by sha256 in `FINAL.json` (exactly the three
  expected models, no unlisted folders or files; `matcher-rc2` must also match
  the current `matcher_rule.py`). The model code is pinned by the register. A
  change to either fails the pack, freeze or score. The folder files should be
  read-only; score reports the count that are not.
- If a model is retrained after seeing a set, that set stops being fresh for the
  new model. Register a new set for it.
- The fixture smoke test covered the tooling only; it says nothing about
  accuracy. No real statement has gone through these scripts yet.
