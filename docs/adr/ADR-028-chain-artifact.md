# ADR-028 A frozen chain is one artifact

- Status: proposed (the owner asked for the build on 2026-12-28; acceptance is pending)
- Date: 2026-12-28
- Deciders: project owner
- Serves: OUT-03, OUT-04
- Related: ADR-006, ADR-017, SPEC-009, SPEC-015
- Extends: ADR-006

## Context

The receipt binds the hash of one serving artifact. A pipeline can serve several models and steps.

## Options considered

| Option | For | Against |
|---|---|---|
| A. One artifact that holds its members and their hashes | The scorer, receipt and promotion do not change | Members are copied |
| B. Teach the scorer to run graphs | No copies | A graph engine in the trusted code, and a new receipt |

## Decision

Take option A.

1. The chain artifact has its own manifest with `predictor: chain`. The manifest lists each member and
   the SHA-256 of that member's manifest. `verify_manifest` checks members too.
2. The chain runs the same block code at prediction time as it ran on the train and dev rows.
3. Until the scorer checks every member's predictor (S-M3-13), a chain may hold built-in blocks and
   built-in predictors only. `chain.freeze` refuses any other.
4. The scorer now checks them (S-M3-13), so a chain may also serve plugin blocks and plugin predictors (S-M3-04). It then has the
   predictor `chain-unvetted`, which the scorer refuses on a real holdout.

## Consequences

- Changing any member after the evaluation breaks the receipt, so promotion and use refuse.
- Below tier T2 this does not stop code that runs as the same user (ADR-017).
