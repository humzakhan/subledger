# Lessons log

Mistake classes that cost time or trust, each with one line and its evidence.
No data and no client content belong here. The predecessor is the
finance-models-lab tree, retired in commit `7ddbef7`; read its files with
`git show 7ddbef7^:<path>`.

## Seed: predecessor (finance-models-lab)

1. **Checks configured but never run.** Gates and checks existed in config and
   passed nothing because nothing invoked them. Run every check in AGENTS section 11
   and quote its output. Evidence: owner report; no single commit.
2. **Money sign and field-convention bugs.** A sign was normalised the wrong way and
   printed money was parsed from the wrong lexeme. Make the sign an explicit field and
   test both signs. Evidence: `81b9a27` (fix matcher sign normalization), `a371e72`
   (align printed money lexemes before normalization).
3. **Normalisation dropped ambiguous and missing states.** Unresolved labels were
   folded into a default. Keep an explicit state for each. Evidence: `b2c8529`
   (preserve unresolved label states).
4. **Copy-versioned script sprawl and huge modules.** Versioned copies (`v32_world.py`,
   `v33_world.py`, `v34_world.py`, each 2,253 lines) and single modules of about 1,050
   lines or more. Split by responsibility and never copy-version a file. Evidence:
   `git show 7ddbef7^:experiments/statement-trial/v34_world.py`.
5. **An index rebuilt inside nested loops.** The same word index was rebuilt for every
   pair. Build lookups once, outside the loop. Evidence: `5ff99de` (reuse evidence
   word indexes while matching accounts).
6. **Order dependence.** Output changed with the order of input rows. Test under
   seeded row shuffles and give every query a total `ORDER BY`. Evidence: owner
   report; no single commit.
7. **A wrong measurement looked like a bad model.** An unparsed fenced-JSON reply was
   scored as a wrong answer. Test the scorer on known inputs before you judge the
   model. Evidence: owner report; planning brief section 4 (the scorer must check
   every output field).
8. **All gates passed while rows were wrong.** The checks agreed with each other and
   not with reality. Read real output rows before you hand back. Evidence: owner
   report; no single commit.
9. **Scripted patches corrupted regex `\b`.** A shell or heredoc patch turned `\b` into
   a backspace character. Use the Edit tool and raw-string regex. Evidence: owner
   report; no single commit.
10. **Escape hatches grew:** `pickle`, `Any` and `noqa`. Each is now banned or needs a
    reason (ruff `banned-api`, pyright strict, `RUF100`). Evidence: owner report;
    SPEC-001 section 1.2.

## Log (append below)

One line per entry: `date, slice, class, what happened, the check added or why none`.
Newest last.

- (empty: the first entry comes after the first slice review)

## How this log is maintained

- The coordinator appends one line after each slice review, from the review's
  findings. A builder does not edit this file (it is coordinator-owned).
- A mistake class seen **twice** becomes a check, not more prose: a ruff rule, an
  import-linter contract, a pyright setting or a test. The line then says which one.
- When a check replaces a lesson, keep the line and add "enforced by <check>".
  Do not delete history.
- Keep each line to one sentence and one evidence reference. No row data, amounts,
  names or document text.
