# LLM dataset v3.4 incremental repair

Authorized 2026-10-28 on Humza-Desktop. Implementation stays uncommitted on
experiment/statement-trial. Publish this plan and aggregate results only through
a temporary checkout from origin/main; each commit has the requested Claude
Opus 5.5 co-author trailer. No data uploads or hosted inference.

## Frozen inputs and repair scope

Keep v3.3b-full's 15,996 accepted examples byte-for-byte unchanged. Record hashes
before work and verify them before handoff. Source affected fictional statements
and household checkpoints from v3.2-full without modifying either parent.
Output: F:/projects/finance-models-data/synthetic/v3.4-full.

Fix complete merchant names at descriptor generation (no fusion, repetition or
partial tokens); mask rendered cards; apply card-term interest; use Canadian
mailing addresses for Canadian statements; enforce one sign dialect per file
and explicit credit markers. Reset section/account state at every header,
exclude boilerplate from institution detection, separate column type words from
descriptions, fix the account QA wording, and keep installments rare and spaced.
Period labels require printed evidence. Fill every printed field; use null only
for genuinely unevidenced values. Never invent values or matcher links.

## Batches and review stop

Register 50 households deterministically, stratified over frozen splits and
prioritizing missing/shortfall households. Regenerate only affected statement
artifacts, then run capture OCR locally, rebuild affected examples and genuine
matcher links, and run all gates. Keep unchanged examples in the frozen parent
layer, with explicit lineage for additions. Write reports/review_sample.md with
30 complete examples, at least 15 PDF/capture/package, and stop for independent
review. Do not grade the implementation's own sample.

Only after independent approval, continue with approximately 200 households per
batch. Freeze passing batches, repair failing batches in isolation, and preserve
household splits. Record template changes as holdout design contamination.

## Acceptance

Retain every v3.3b zero-violation gate. Require CER <=5%, 1000/1000 households,
at least 12 genuine matcher links per household, at least 99% of complete chats
<=8192 tokens, and a non-CSV share at least the measured v3.2 share. Report pilot
and cumulative denominators separately. Independent acceptance requires <=3/30
WRONG and no arithmetic, hallucination or amount-class WRONG. Missing evidence
or unexecuted gates stay unresolved, never pass by inheritance.

## Runtime and privacy

At most two heavy processes and one GPU OCR process; native threads bounded to
one. Use prefetched local dependencies/models and offline environment settings.
No private inputs may be opened. The existing PROFILE-FIT checker alone may
read the four aggregate profile JSONs without emitting their bounds. Do not run
other code paths that read those files. No new tests or project-wide validation;
the authorized pilot's dataset gates are required.

## Handoff

Record source/code hashes, selected households, changed statement IDs, actual
render/OCR/task counts, gate results and failures, sample hash, frozen parent
verification and independent-review status. Publish aggregate results using the
same main-only publication procedure. Stop after the pilot sample pending review.
