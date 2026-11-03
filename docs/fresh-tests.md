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
