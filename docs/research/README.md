# Research library

What published research says about how Subledger trains, tests and uses small models, and what we will change because of it.

- 150 sources with notes: [BIBLIOGRAPHY.md](BIBLIOGRAPHY.md)
- What each idea means for this repo: [CONCEPT-MAP.md](CONCEPT-MAP.md)
- What we recommend: [RECOMMENDATIONS.md](../../plans/training-research/RECOMMENDATIONS.md)
- How to build it: [BUILD-PLAN.md](../../plans/training-research/BUILD-PLAN.md)
- Our own toy test of accept rules: [SIMULATION.md](SIMULATION.md)

## What we can and cannot claim

Subledger's first design (M0 and M1) was decided **before** this library existed, and cited no papers. One library file then
compared that design with papers, and the others look at possible changes. So there are three different claims, and we keep them apart:

| Claim | True for | Where |
|---|---|---|
| **Compared with research** | The existing design. 14 decisions were compared with papers, including where support is mixed or missing | [09-existing-design.md](library/09-existing-design.md) |
| **Derived from research** | Changes that cite this library in their ADR, spec or slice. Replay, linear inputs, the small encoder, and neighbours and blend are built. The error bound, label review and honest comparison are specified only | [BUILD-PLAN.md](../../plans/training-research/BUILD-PLAN.md) |
| **Proven on real data** | Only what a sealed holdout report shows. A paper is never proof for our task | [SPEC-007](../spec/SPEC-007-scoring-gates-promotion.md) |

Do not write that the original design was derived from these papers. The commit history shows otherwise.

Research is evidence, not authority. The order in [AGENTS.md](../../AGENTS.md) still holds: an accepted ADR wins, then a
spec. A paper changes the tool only through one of those.

## Library files

| File | Question |
|---|---|
| [01-measurement.md](library/01-measurement.md) | How do we tell a real gain from luck on little data? |
| [02-accept-rule.md](library/02-accept-rule.md) | When should the model file a row, and when should it ask? |
| [03-transactions.md](library/03-transactions.md) | What works on bank transactions, invoices and similar text? |
| [04-small-classifiers.md](library/04-small-classifiers.md) | Which small models learn from a few thousand rows? |
| [05-fine-tuning.md](library/05-fine-tuning.md) | How should LoRA be tuned, and do distillation and merging help? |
| [06-data-and-labels.md](library/06-data-and-labels.md) | What about wrong labels, unlabelled rows and synthetic rows? |
| [07-frontier-pipelines.md](library/07-frontier-pipelines.md) | How do large labs train, stage by stage, and what transfers? |
| [08-pipelines-and-loops.md](library/08-pipelines-and-loops.md) | When to retrain, how to tune, and how do automatic loops go wrong? |
| [09-existing-design.md](library/09-existing-design.md) | Does research support the design we already have? |

## How it was made

1. AI research agents, one per file, opened the sources and wrote notes in a fixed format. No person has read the papers
   for this library yet.
2. Five other agents reopened all 159 notes (150 sources, 8 of them used in more than one file). They confirmed 101 and corrected 58. Their
   records are in [checks/](checks/).
3. The recommendations use the corrected notes.

## Limits

- Most sources were read in part, not end to end. 8 were read only as an abstract, or an abstract and introduction. The bibliography says which.
- The search was broad but not complete. "All papers" is not a claim we make.
- No source tests our exact case: about 1,700 short rows, 23 categories, and error among filed rows at about 3%.
- Many are preprints without peer review. A few are vendor pages.

## How to add a source

1. Add an entry in the fixed format to the right library file: link, date, licence, what was read, the finding with its
   table or section, its limits, and a verdict.
2. Have someone else reopen the source and fill the `Checked` line.
3. Add its row to the bibliography.
4. In an ADR, spec or slice, cite the source key and link the library file.
