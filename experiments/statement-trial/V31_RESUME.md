# v3.1 sprint: RESUME POINTER

**RESUMED 2026-10-26, after the machine update. All 4 owners were restarted in their existing threads, and the clock was reset to a new T+0.**
- Pilot by T+1:40.
- Full build by T+2:40.
- DESC and OCR deadline: T+1:00.

Orchestrator note: the gate4b baseline on v3-full has a calibrated AUC of about 0.96.
- It compares only 4 real accounts (2 banks) against 746 synthetic households, so character n-grams partly learn the descriptor style of those two banks.
- Use it as a relative before/after diagnostic for DESC: lower is better. It is not a hard gate at 0.75.
- It must not get worse in v3.1.

Paused on 2026-10-26, about 09:50 UTC (T+0:23 of a 6-hour budget), for the user's machine-wide update.

## To resume

1. Read `V31_PLAN.md`, `V31_SPRINT.md` and `V31_CONTRACTS.md`. All three are binding and unchanged.
2. Read the `## CHECKPOINT` section at the top of each owner's notes:
   `V31_NOTES_INT.md`, `V31_NOTES_OCR.md`, `V31_NOTES_EVAL.md`, `V31_NOTES_DESC.md`.
3. Discard any partial output a checkpoint lists as incomplete.
4. Reset the clock: the remaining budget is about 5h35m. New T+0 = resume time.
   - Pilot ready at about T+1:40.
   - Full build starts at about T+2:40.
5. Resume each owner by sending a follow-up in its existing T3 thread. Use mode auto, with the execution-context paragraph: Humza-Desktop, not OVH, runs authorized.

| Owner | Model | T3 child thread id | Notes file |
| --- | --- | --- | --- |
| INT | gpt-6.1-sol high | `thread:delegated-task:command%3Amcp%3Aff03e304-f20c-437a-896f-9ec3e42ff286%3Adelegate-task%3Av31-sprint-int` | V31_NOTES_INT.md |
| OCR | gpt-6.1-sol high | `thread:delegated-task:command%3Amcp%3Aff03e304-f20c-437a-896f-9ec3e42ff286%3Adelegate-task%3Av31-sprint-ocr` | V31_NOTES_OCR.md |
| EVAL | gpt-6.1-sol medium | `thread:delegated-task:command%3Amcp%3Aff03e304-f20c-437a-896f-9ec3e42ff286%3Adelegate-task%3Av31-sprint-eval` | V31_NOTES_EVAL.md |
| DESC | gpt-6-luna high | `thread:delegated-task:command%3Amcp%3Aff03e304-f20c-437a-896f-9ec3e42ff286%3Adelegate-task%3Av31-sprint-desc` | V31_NOTES_DESC.md |

If a thread is gone after the update, start a new `delegate_task` with the same brief and point it to its notes CHECKPOINT. Briefs are in the orchestrator transcript; SPRINT plus PLAN plus CONTRACTS plus notes are sufficient.

## State at pause (orchestrator view)

### INT
- Contracts and schema v2 published. The 9B tokenizer was fetched and is identical to the 4B one (vocabulary and chat template).
- Implementing serialization, chunking and tasks.
- Decisions on record:
  - stratified bounded pilot render, with at least 150 captures and the full coverage list;
  - pilot-only deterministic injection rescheduling is approved (identity, seed, months, accounts and splits are kept);
  - the full-1000 schedule is unchanged.

### OCR
- EasyOCR 1.7.2 on GPU at about 0.94 s per capture, so about 47 minutes of OCR for 3,000 captures.
- Quality is poor at first: inclusive CER 44.8%, amount exact match 7.9%.
- Steered to:
  - define the headline CER over content characters, excluding dot leaders and rule lines (inclusive CER stays secondary);
  - try pixel-only fixes: deskew, upscale to about 300 dpi, contrast, EasyOCR parameters;
  - target amount exact match above 80% on legible captures, and report honestly by about T+1:10 if not reached.

### EVAL
- Export guard, bounded loader, eval_protocol, gate4 exit code and gate4b in progress.
- Gate4b results go only to `synthetic/_orchestrator_only/gate4b/`.

### DESC
- First pass done.
- Rejected by the orchestrator. Five fixes are pending:
  1. Amazon order-code format, with Amazon kept to a few percent;
  2. processor prefix matched to merchant type;
  3. stem diversity, with any single stem at about 1% or less (ALDER was 8 of 30);
  4. no truncation orphans;
  5. opaque share unchanged.
- Then 40 examples and a like-for-like gate4 calibrated before/after on a train-split sample.

## Constraints reminder

- Fictional only; private stays local; the holdout is never read.
- At most 4 heavy processes, and GPU work runs one job at a time.
- No commits, no uploads, no LLM training.
- `v3-full` is a read-only backup.
- The orchestrator reviews the pilot before the full build is approved.
