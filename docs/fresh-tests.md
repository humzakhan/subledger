# Fresh tests: how to measure on statements the models have never seen

A fresh test answers one question: how well do the frozen final models
(`private/lab/models/final/`, see [models](models.md)) work on statements that
arrive after everything else was fixed? Each set is used **once**. Tooling lives
in `experiments/fresh/`; all outputs stay under `private/lab/fresh/<set>/`
(outside the repo). Printed output is counts only.

## The five steps

1. **Register by date.** When new statements are in `real-v1/manifest.jsonl`:
   `python experiments/fresh/register.py --set fresh-1 [--after-date YYYY-MM-DD]`.
   It picks statements by period end, bank and file hash only and never reads
   rows. The default date is the latest statement in the rc1 holdout. It refuses
   if the set exists, nothing is selected, or any chosen statement is already in
   work, the holdout, or an earlier fresh set (also by file hash).
   `--exclude-known` drops work/holdout statements instead of refusing.
2. **Label blind.** `python experiments/fresh/pack.py --set fresh-1` builds a
   review queue with no suggestions (category blank, confidence and reason
   constant). Opus or the accountant labels every row, including `unsure`, and
   every candidate transfer pair, with the review UI:
   `python -m finlab.lab.review --holdout-queue <fresh-1>/category-queue.csv`
   (and `--holdout-links`). The UI gate accepts only the rc1 pack and
   `private/lab/fresh/fresh-N/`. Nobody else opens the files.
3. **Freeze.** `python experiments/fresh/freeze.py --set fresh-1 --models final`
   writes `gold-freeze.json` only at 100% reviewed. It stores hashes of the gold
   and of every final model file (checked against `FINAL.json`).
4. **Score once.** `python experiments/fresh/score.py --set fresh-1 --models final`
   verifies all hashes, then reports aggregates only: household categorizer
   (silent coverage and precision, Clopper-Pearson, cluster bootstrap by
   statement and merchant, unseen-merchant slice) and matcher (preselected
   TP/FP, recall, tie groups). It writes `score.json`, `score.started` and
   `SPENT`. A second run is refused. The business categorizer is hash-verified
   only; it is scored by its per-client protocol.
5. **Only then train.** A spent set may join training for a **new** release
   (rc3 or later) and never for the frozen final. Unspent sets are never used for
   training. Builders call `common.training_blocked_statements(lab,
   release_is_new=...)` to get the statement ids they must exclude. The next
   test needs a new set: `fresh-2`, from statements that arrived later.

## Guarantees and limits

- The final models are pinned by sha256 in `FINAL.json`; a changed file fails
  the freeze or the score.
- If a model is retrained after seeing a set, that set stops being fresh for the
  new model. Register a new set for it.
- The fixture smoke test covered the tooling only; it says nothing about
  accuracy. No real statement has gone through these scripts yet.
