# Local category review

Run `python -m finlab.lab.review` in the installed project environment. It opens
an ephemeral loopback URL. `--no-browser` prints that local URL for manual use;
`--queue PATH` overrides `real_root()/labels/review.csv`. Stop with Ctrl+C.
`--stats` prints only reviewed/total row and group counts and starts no server.
Console output contains counts and the local session URL, never row content.

Groups sort by their lowest confidence, then pending row count descending.
Accept all keeps each row's existing correction or suggestion; a chosen category
applies to all pending rows. Individual review pages show 25 rows at a time.
A focuses Accept all (click or press Enter to confirm), C focuses the category,
I toggles individual review, S skips. Skip changes no labels; skipped groups can
be revisited after the session queue is exhausted or by restarting.

Only explicit decisions set corrected_category, reviewed=yes and reviewer=user.
Previously approved rows are excluded. Other bytes, columns and row order remain
unchanged, including quoting, BOM and line endings. First save creates a UTC
microsecond timestamped `.bak` beside the queue; writes use fsync and os.replace.
External edits cause refusal; restart to reload. Use one reviewer session per
queue (the comparison guard is not a cross-process filesystem lock).

The stdlib server binds only 127.0.0.1, checks Host/Origin, uses an unguessable
session URL, sends no-store headers, renders text safely and loads no external
assets. Do not share the URL. Work-only rows and shared check_path guards refuse
holdout. This is a local user interface, not permission for agents to inspect real
queues. It does not refresh proposals or apply labels to categories.jsonl; use
the separately documented user-operated apply_review.py workflow afterwards.

Development verification uses fictional_step4.fixture in a temporary root only;
no private queues or holdout queue are read.

## Holdout mode (rc1 pack, user-operated only)

`python -m finlab.lab.review --holdout-queue PATH [--holdout-links PATH]` reviews
the blind pack built by `experiments/release/holdout_pack.py`. Both paths must be
files directly inside `private/lab/holdout/rc1/` (under `FINLAB_DATA_ROOT`);
every other holdout path (including `review_holdout.csv`) is still refused, and
`gate=True` is used for those pack files only. `--queue` cannot be combined with
the holdout flags. In this mode the queue must have `split=holdout`, a blank
`category` (no suggestions) and a `labelled_as` column; the work-split check does
not apply. Labels are the guide categories plus `unsure`; there is no preselected
category and no Accept all. Groups (same `mk2`) with more than one distinct
description open in individual review and offer no group action; each saved row
records `labelled_as` = `group` or `individual`. The link page (printed URL +
`links/`) records yes / no / unsure per candidate pair in the `label` column.

Agents must never start this server on the real pack, open the pack files, or
read the reviewed queues. Code cannot tell who typed the flag; this is a written
rule. Verification used a fictional fixture in a temporary data root only.
