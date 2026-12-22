# ADR-010 9B total-parameter cap; Qwen3.5 as the default generative family

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, section 3 constraint 1, and section 9)
- Serves: OUT-01, OUT-07
- Related: ADR-005, ADR-011, RISK-08, RISK-11

## Context

The models run on the user's own machine, often a laptop with limited memory,
sometimes without a discrete GPU. The product promise is "small and as good as
the big one on this narrow task". Mixture-of-experts models have small active
parameter counts but need all weights in memory, so active-parameter counts do
not describe their memory cost.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Cap every model at 9B total parameters (MoE counts total, not active). Default generative family: Qwen3.5 | Fits common laptops at 4-bit quantisation. Clear rule, easy to test. One family gives a consistent ladder (0.8B, 2B, 4B, 9B) | Excludes stronger larger models. One family concentrates licence and availability risk (RISK-11) |
| B. Cap at about 4B | Runs almost anywhere | Probably fails some Extract and Transform tasks |
| C. Cap by memory footprint only | Matches the real constraint | Depends on quantisation and runtime, so it is harder to state and test |
| D. Cap by active parameters | Admits big MoE models | Defeats the purpose. A 26B-total model needs the memory of a 26B model |
| E. No cap | Maximum quality | Breaks local-first on typical hardware |

## Decision

1. **Every model is at most 9B total parameters.** This includes rerankers and
   encoders. The cap applies to each model. A pipeline of several models is also
   bounded by the task's `limits.memory`. For MoE models, total parameters count.
   Inkling 2 Mini, at 26B total, is excluded.
2. A task spec can set `limits.max_params` lower than the cap. It cannot set it
   higher.
3. The **default generative family is Qwen3.5**: candidates at 0.8B, 2B, 4B and 9B
   for Extract, Classify, Transform, Detect (explanations) and Explain. Other
   families can be added to the registry.
4. The model ladders in `docs/architecture/overview.md` are December 2026
   candidates. Scores decide, not names. A model name is verified when it is
   added to the registry.
5. The registry records for each model: total parameters, licence, memory needed
   per quantisation, shapes served, source and revision.

## Consequences

- The cap is checked at three points: when a model is added to the registry, when
  a plan is made, and when a job is submitted.
- The registry needs honest memory numbers, measured on real hardware, per
  quantisation (RISK-08).
- Dependence on one family (Qwen3.5) is a risk, held in RISK-11. The ladder
  includes other families for Classify and Match (embedding and reranker
  models), and the registry makes a swap a data change.
- If the cap needs to rise or fall, supersede this ADR.
