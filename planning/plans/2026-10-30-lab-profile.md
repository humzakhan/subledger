# Local aggregate dataset profile

## Status
done

## Goal
Author bounded aggregate profiling, comparison and grouped descriptor realism scoring.

## Inputs and constraints
Only temporary fictional rows in this run. No private paths, holdout, Claude,
network LLM, new test suite, merge or main push. Local Python explicitly authorized.

## Procedure
Implement package and CLI; review diff; run one fictional smoke; commit and push branch.

## Expected outcomes
One fictional run exercises build, suppression, comparison and grouped AUC/CI.
No real-data validity or privacy certification is expected.

## Results
One completed temporary fictional smoke: 240 rows, two CLI builds, suppression
checks, self-comparison zero distances, cross-comparison 16 features, grouped
realism AUC 1.0 with cluster CI [1.0, 1.0]. Sources deliberately separable.
Command: uv run --quiet --extra lab-train python <temporary smoke script>.
An earlier attempt found Windows encoding; next found absent scikit-learn.
Both corrected before successful completion. No real-data execution or Claude review.

## Expected vs actual
| Expected | Actual | Verdict |
| --- | --- | --- |
| One fictional run exercises all three operations and suppression | Completed smoke covers each | met |
| No real-data validity/privacy certification | None claimed | met |

## Deviations
Existing lab-train extra enabled locally; no dependency manifest changes.
No new tests or full suite. Small post-smoke source change strengthens supporting-
row suppression for uppercase/digit rates; reviewed but not rerun.
Plan delivered on requested branch, not main; user owns merge.
