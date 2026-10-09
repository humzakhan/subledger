# Scale recipes and scenario truth

Status: source-authored, **not executed**. No recipe has been loaded and no truth
generated. Nothing here claims generated-data quality, bank coverage, or throughput.

## Recipe (`src/finlab/synth/recipe.py`)

- `DatasetRecipe`: bounded list of 1-64 families, each fixed to one split, group and
  reviewed layout, plus `case_count` (<=1e6 per family, <=1e7 total) and
  `ScenarioParams` ranges (recipe default, optional per-family override).
- `load_recipe(path)` reads at most 256 KiB of UTF-8 JSON; unknown keys fail.
- `recipe_identity(recipe)` is the SHA-256 of the canonical recipe. Any edit,
  including `case_count`, yields new IDs; freeze the recipe before generating.
- `iter_cases(recipe, start=0, stop=None)` lazily yields `RecipeCase` (O(families)
  setup, no case list). `case_at` and `total_cases` are conveniences.
- Case/parent IDs: `c-`/`p-` + 56 hex of SHA-256(recipe identity, family, ordinal).
  One parent per case; variants reuse the parent ID and inherit family/group/split.
- Seeds: `derive_seed("<namespace>:<recipe id>", case_id)`; scenario choices use a
  separate stream so changing truth code does not reshuffle settings.
- `ScenarioParams`: `products`, `languages`, `currencies` (repeat a value to weight),
  row range (1-400), period length 5-93 days, period start range,
  `rollover_permille` (period ends in January), `duplicate_permille`,
  `fee_permille`, `credit_permille`. Integers are strict (no bool/float).
  Defaults equal the pilot's ranges.

Each family also has optional `template_options` (allowlisted margin/font/density
presets and header repetition) and `profile_approval_artifact_id`. The registered
format receipt must match the exact family/layout/group and current source access.
`synth recipe-from-profile` derives horizontal margins from actual profile boxes,
snaps them to a trusted preset, and registers a new recipe. It does not infer fonts,
copy content or reproduce an arbitrary bank layout. All options and the receipt SHA
are frozen in recipe identity and recorded in each render manifest.

## Scenario truth (`scenarios.generate_scenario`)

`generate_scenario(case, *, currency_snapshot: dict, wording: WordingPool | None)`
returns `SyntheticTruth` with `truth_version="synth-truth-2"`.

- Snapshot id must equal the recipe's. Currency scale (0-6) comes from the one
  snapshot entry whose validity covers the **whole** statement period; otherwise
  generation fails. Currency list in the recipe is a request, not a claim.
- Amounts are integer minor units, scaled for >2 places, serialized as exact
  decimal strings. Fees are debit rows (`kind="fee"`). Deposits never go negative;
  card payments never exceed the balance owed. `verify_truth` recomputes all.
- Difficulty tags: `repeated_row`, `wrapped_description`, `multi_page_expected`,
  `many_rows`, `period_year_rollover`, `zero_minor_unit_currency`,
  `high_precision_currency`, `fr_number_grouping`.
- Not supported: multiple accounts per statement (truth contract has one account).
- Pilot `generate_truth` and `synth-truth-1` are unchanged (limits widened only:
  currency any 3-letter code, `minor_units<=6`, amount strings <=6 decimals,
  rows <=400). v1 still checks the fixed four-currency table.

## Wording (`src/finlab/synth/wording.py`)

Built-in EN/FR pools work with no model. An optional **accepted artifact** (JSON)
carries descriptions plus model, model version, prompt id/hash, seed and an
operator-written `permission_note`. `load_wording_pool` is offline and bounded;
`wording_id` is the file's SHA-256 and must equal the recipe's `wording_id`.
Descriptions with long digit runs, URLs, e-mail or markup are rejected. Model
output is not assumed releasable: permission stays an operator-recorded state.
No endpoint client exists here; produce the artifact outside this module. Root
registration requires the exact accepted artifact. Generated documents using
that artifact retain unknown training/redistribution permission until a separate
rights attestation workflow exists; `permission_note` grants neither.

## Unexecuted checks

Syntax-only parsing. Not run: recipe load, iteration, generation, type or lint checks.

## Variant names

`DatasetRecipe.variants` (default empty, at most four distinct) lists scan presets:
`clean-scan`, `compressed-scan`, `rotated-scan`, `cropped-scan`. It is a declaration
only; the recipe and `iter_cases` produce no variant cases. Variants derived later
keep the canonical case's parent, group and split. Adding the field changes
`recipe_identity` for every recipe, so freeze recipes after this commit.
