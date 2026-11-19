# 05 · Release

Back to [NORTHSTAR.md](../../NORTHSTAR.md). **Prepared only: nothing is
published, uploaded or announced without the user's explicit go.**

## Package: Tickmark Open v0 (preview)

| Artifact | Where (proposed) | Ships if |
| --- | --- | --- |
| `tm-reader-9b` LoRA (+ merged 4-bit GGUF) | Hugging Face model repo | Its [acceptance](03-acceptance.md) bars hold |
| `tm-cat-0.6b` LoRA | Hugging Face model repo | Model gate holds |
| `tm-gate` | Inside the tm-cat repo | Gate gate holds; else suggest-only |
| `na-txcat` | Hugging Face dataset repo | PII review + licence gate hold; ships even if models fail |
| Reading bench (public split) | Hugging Face dataset repo | Same |
| Harness | GitHub repo (subset of `src/finlab`) | Privacy scan holds |

## Every model card states

Intended use; data sources with licences; E-test/bench numbers with CIs;
limits (preview; Canada/US only; domain gaps; calibration under real memory
not yet measured); that no user data was used in training.

## Versioning

`v0` = first public preview. Each artifact records its input hashes, base
model revision and recipe. Later releases bump the version and keep the old
numbers.

## Release checklist (M8)

1. All gates in [03-acceptance](03-acceptance.md) recorded.
2. Licence ledger + NOTICE.
3. Privacy string scan + PII review counts.
4. Opus-high review of cards and claims.
5. User go. Only then publish.
