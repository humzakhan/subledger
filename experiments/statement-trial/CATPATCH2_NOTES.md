# Categorizer patch 2

Execution: Humza-Desktop, user-authorized WSL Python 3.12.14. Public NSI and
DoDataThings synthetic data only; no private statement roots accessed. At most
one task-owned heavy process at a time. No unit tests, PDF/OCR or project-wide
validation runs.

Pre-registration: main `2b43e4c` (pushed before sourcing/building). Section 5 is
immutable. Main worktree: `F:/projects/fml-catpatch2-main` (temporary). All
experiment code stays uncommitted; unrelated existing changes preserved.

Data: `F:/projects/finance-models-data/synthetic/v3.1-catpatch2/`.
NSI snapshot: c4d1e8aa2ecfff47a41bba346cfbfe69ba1f770d, BSD-3-Clause.
External snapshot: 52c743e136de9fe7749183541c8e1260786c6df7, MIT per card,
test only. Sources and download hashes: sources.json; category tables: mapping.md.
No Wikidata queries. Raw OSM tags/locationSet/Wikidata IDs are retained.

Catalog: 3,235 unambiguous groups, unioned by Wikidata or normalized aliases;
2,588 training/lookup, 323 validation, 324 F3 test. Seed 20261027; 647 held-out
brands (ceil 20%), frozen before training. Multi-category groups excluded and
blocked by lookup. NSI has no supported brands for some taxonomy categories;
these source merchant slots fall back to EN/FR cue identities.

Implementation decisions/deviations:
- Fixed-seed 300,000-row streaming train reservoir bounds memory/compute. Same
  row sample/settings for the shuffle control. Character TF-IDF 3-5 and the
  logistic family/settings remain as in smoke_train_cat.py.
- Brand identity is sampled per merchant row to expose the sourced list, with a
  corresponding public brand merchant ID. Original world merchant slot is
  retained as source_merchant_id. Fictional identities are split-owned. Frozen
  original descriptor_seen_in_train flags remain unchanged and are never model
  inputs. These categorizer-only descriptors DO NOT match the PDFs.
- Separate uniform rendered heldout_val.jsonl and f3_test.jsonl supplement the
  frozen export; they are not inserted into train or the frozen task rows.
- An initial source parse failed on NSI trailing commas; a later incomplete
  build exposed entries with empty usable aliases. Excluded those and re-froze
  the catalog. Static review then dropped ambiguous mobile-phone shops and added
  missing public format branches and a collision prevention guard. Interrupted
  incomplete export log is retained. All occurred before any training or metric
  evaluation; these are authoring corrections, not test-driven tuning.
- Nontrain normalized descriptor collisions with train are prevented by emitting
  the full authored merchant name in those rows, before any model evaluation.
- F1/F2 are explicitly a **previously seen probe**. Its registered SHA is
  14a95c814bea3899ab040da1cefd48174eb7e822f22374b0234718511c396760.
- External categories are mapped from the card before reading descriptions.
  Six mixed categories are excluded. External context is unavailable, so fixed
  negative/10_50/credit_card defaults are used; never infer missing context.

Status: FAILED. Final scoring completed once; no final error-driven tuning.


## Final measured results

F1: precision 0.894737; coverage 0.443333; accuracy 0.396667; 103 lookup hits (precision 1.000000; coverage 1.000000; accuracy 1.000000), 197 misses (precision 0.533333; coverage 0.152284; accuracy 0.081218) — FAIL
F2: precision 0.866667; coverage 0.150000; accuracy 0.130000; raw accuracy 0.470000 — FAIL
F3: model-only raw accuracy 0.551440; precision 0.885714; coverage 0.234053; accuracy 0.207305; macro-F1 0.258922 — FAIL
F4: precision 0.706045; coverage 0.216700; accuracy 0.153000; macro-F1 0.240472; raw macro-F1 0.205745 — FAIL
F5: opaque abstention 0.995221; overall covered precision 0.973025, coverage 0.474794; nonmerchant accuracy 0.988235 (raw 0.995236) — PASS
F6: label/feature diffs 0; nonmerchant byte diffs 0; identity/name/normalized descriptor overlaps 0/0/0; heldout IDs in train/lookup 0/0; heldout alias keys in train/lookup 0/0; mojibake {'train': 0, 'val': 0, 'test': 0, 'ood_test': 0}; shuffle accuracy 0.462458 — PASS

Threshold: 0.905 (validation only); validation coverage 0.464350. One integrity correction round consumed; no further fixes.

- reports/eval.json: 5067dc7aea35cf05ffb08962983ce3b15c1aa1f6f1ab28b2ac36d79c262da56b
- reports/eval.md: 28f07d1d11cb4cc67ca62b3d88c3282bc9a15bba3c5757591a69de396eb267a8
- reports/errors.json: fcdb86c60ffa1b8bc40153135f8871ed3914653917edf4e9eef9073c86a16e29
- reports/validation.json: 4a827196634d87cd150973d99f78119e3310413609c34eede555e4890269af05
- reports/frozen_evaluation.json: 2fafc7361622a36a3cff151c923be848b2e5e1ba8012395b917a3205343efda2
- reports/pretrain_integrity.json: f3bd80699c9078230892e99acc19252a37d4ab83e8ee854e74f13e6eaeaa04c2
- reports/correction.json: 747a5c9973d66a25023d264ff2494ce691f793252e4843f3024a39def8897cca
- sources.json: c8dd29ec26c431bf2fe4ac49e0f15d39d06688d8199e0afee9c86a1a0685fa15
- brands.json: 4c00785c1e129eb0a0f5c2ded9816a60e00fba37294c99cb8b20417b91bab7c5
- mapping.json: 1bc41047f6cb933613b0d82331fba1e29654f1354db69066a620337161277eb8
- manifest.json: 3ddc802b6a7d2907fab3ffa1bd2b71e06764184e131710e146b24bb3a75e279d
- models/categorizer-v2.joblib: 8be0714a4331ba0afaddbd085803fc7619dd2c11b1bd24dc16d481000355e373
- models/shuffle.joblib: c066963f09e596fa1d09158654fdc69a5b08b8adec4ccf53ade3196d92c646f7

Complete results and all caveats are recorded in the main plan sections 9–11. Final error samples remain saved for review, with no error-driven tuning.

## Publication and handoff

- Registration main SHA: 2b43e4c6e35e494a3d7529a833f73705fb5994b0.
- Results main SHA: 43a00c3a6f65b1a62528f49beaf646e1d3a184a8.
- Both pushed; origin/main matched the results SHA. Only plan/index committed.
- Section 5 compared directly with the registration commit and is unchanged.
- Final frozen code/model/data/probe hashes rechecked unchanged. Error bucket
  counts checked without opening descriptor/error contents: 20 each.
- Temporary main worktree removed. Experiment branch never committed or pushed;
  original layout.py, scan.py and family.html.j2 edits remain untouched.
- F1–F4 FAIL; F5/F6 PASS. One correction round consumed; no further tuning.
