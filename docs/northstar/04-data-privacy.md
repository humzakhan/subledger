# 04 · Data and privacy

Back to [NORTHSTAR.md](../../NORTHSTAR.md). Permanent rules are in
[AGENTS.md](../../AGENTS.md); this page applies them to Open v0.

## What may go into released weights

| Data | Weights? | Notes |
| --- | --- | --- |
| Public datasets with licence evidence (opencat sources, licence ledger) | Yes | Licence row + sha256 required |
| Fictional synthetic statements and ledgers made from public inputs only | Yes, after the generator audit | Generator, seed and audit recorded |
| Any generator, template, vocabulary, noise rule, prompt or parameter calibrated to the user's real statements, **including aggregates** (lengths, casing, prefixes, truncation, digit noise) | **No**: that makes its output real-derived | The [playbook](../playbook.md) calibration rule applies only to the private line. Open v0 calibrates to public sample statements or hand-set values |
| v7 ledger simulator outputs | Not yet | Covered by the generator audit |
| User's real statements, OCR, labels, profiles, or anything derived | **Never** | Eval only, local, counts only |
| rc1 / rc2 / rc2.1 / business-cat-rc1 / matcher weights | **Never** | Real-trained; private, D-009 |
| E-test, R1-dev, holdout | Never trained on | E-test sealed until S6; holdout spent |

## Who may see what

| Agent | Public + fictional | Real work split | Fresh sets | Holdout / private originals |
| --- | --- | --- | --- | --- |
| GPT workers (Sol, Luna) | Yes | No | No | No |
| Claude Opus/Haiku (not Sonnet), local | Yes | Label rows; counts-only scoring | Opus labels blind ([fresh-tests](../fresh-tests.md)); scoring counts only | No (holdout spent) |
| Cloud training (Together etc.) | Yes, with spend approval | No | No | No |

**Generator audit (before M4 data feeds any released weights):** list every
generator, template, vocabulary, noise rule and prompt, and record each input's
source as public, hand-set or real-derived. Any real-derived input blocks that
data from released weights.

## Evaluation on real data

Run locally on the user's machine, stdout counts only, reports aggregate only.
Follow [fresh-tests](../fresh-tests.md); a test set used for tuning is no longer fresh.
