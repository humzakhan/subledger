# Release candidate rc1: datasheet

Counts, schema and permission states only. No descriptions, merchants, amounts or dates appear here.
Builder: `experiments/release/build_rc1.py` (rc1-builder-1); plan `planning/plans/2026-11-02-household-memory-and-release.md`.
Source commit: `29c2fa1dccf3b2e728a842c79f1466544f2589eb`. Rows are JSONL UTF-8, `\n` endings, sort_keys; amounts are strings.
Large source shards are hard links to the unmodified source file (same volume); files written by the builder are sorted by id.

## Parts

| part | location | content |
| --- | --- | --- |
| public/fictional | `F:/projects/finance-models-data/release/rc1/` | v7 full synthetic, public ledgers (A/DC, F, F2), v5 synthetic pairs, label map, taxonomy |
| private | `F:/projects/finance-models-data/private/lab/release/rc1/` | household rows, real pairs and gold, real-derived targets (local only, D-009) |

## Categorizer, private (household)

- Rows 1770 in 36 statements; by split {'dev': 476, 'train': 1294}; needs_user 75; categories 22; label items 832.
- Tiers (split:tier): {'dev:claude-adjudicated': 71, 'dev:claude-double': 311, 'dev:user-confirmed': 94, 'train:claude-adjudicated': 4, 'train:claude-double': 887, 'train:user-confirmed': 134, 'train:user-gold': 269}.
- `merchant_key_v2` recomputed against stored `mk2`: 0 mismatches.
- Schema: `id`, `statement_id`, `split`, `account`, `account_type`, `direction`, `date`, `txn_date`, `posted_date`, `amount`, `raw_amount`, `currency`, `raw_description`, `merchant_key`, `mk2`, `item`, `gold`, `tier`, `needs_user`.
- Labelled file `labelled-v2.jsonl` sha256 `9357c2ead02045356e4b29e9d3d0eb60f2b7cb61a1aa57f0d66e61e0ec09cf9a` (morning answers applied; receipt-v2 verified).
- `merchant_key_v2` code hashes: {'NEVER_MERGE': '6bfffa7c408a7797282ae2a9afcd5b24590c2f4d723d332b08de69e9c8514354', 'merchant_key_v2': '36fedc891807bf46641ca298f177528e66aa6bf552654922c46298e3367398a3', 'review.merchant_key': '921ab9c646b76d6cfd17a530bcaa06265de0dab1b3d3da316bc82b49f3afe9a3'}.

## Categorizer, public/fictional

- v7 full: 4783 ledgers (783 dropout copies), by split {'test_archetype': 756, 'test_vendor': 472, 'train': 3315, 'val': 240}, by kind {'business': 3822, 'individual': 961}; 5049391 rows, by split {'test_archetype': 1236006, 'test_vendor': 460090, 'train': 3134630, 'val': 218665}. Ledger features are recomputable (`experiments/v7/ledger_features.py`, v7-features-2) and not shipped.
- v7 row schema: `account_id, account_type, amount, archetype, biz_class, category, currency, decoy_of, ev, guide_mappable, ledger_id, pair_delta, pair_group_id, pair_legs, pair_type, payee_id, personal, posted_date, profile, raw_description, refund_of, reversal_of, row_id, split, stream_id`.
- Public ledgers A_DC: 951 ledgers, 677492 rows. Source/split/mappable: A/dev/unmappable=8722; A/dev/mappable=51191; A/test/unmappable=10220; A/test/mappable=65891; A/train/unmappable=84342; A/train/mappable=350902; B/dc_audit1/unmappable=968; B/dc_audit1/mappable=3843; B/dc_audit2/unmappable=969; B/dc_audit2/mappable=5765; B/test_dc/unmappable=24759; B/test_dc/mappable=69920.
- Public ledgers F: 989 ledgers, 668562 rows. Source/split/mappable: A/F/unmappable=129201; A/F/mappable=539361.
- Public ledgers F2: 1599 ledgers, 994634 rows. Source/split/mappable: A/F2/unmappable=195485; A/F2/mappable=799149.
- Public row schema: `account_id, account_type, amount, biz_class, category, currency, guide_mappable, label_source, ledger_id, licence, mk2, payee_group, posted_date, raw_description, row_id, seen*, source, split, src_label, src_row_hash, unit, window` (+ `f_new` in F and F2).
- Label map `public-map-1` sha256 `6314e252ae2c287ef70aef82589996ee9df7aad7fb8749cbbbf4df5be183df4f` (frozen). Spent tests: F2 and DC (test_dc, dc_audit1, dc_audit2).
- Taxonomy: `category-guide.md` (sha256 `16c33e58a09d432645a79c6737830d6535522688c1c5cd7628c001ace306156d`), `taxonomy_v2.yaml`, `taxonomy_v2.md`.

## Matcher, private (household)

- Pair records 212 (212 candidates + 0 gold-only); by split {'dev': 44, 'train': 168}; by kind {'hard_lag': 2, 'hard_near': 10, 'hard_same_account': 170, 'rule': 30}; cross-split 16.
- Gold positives 26 (types {'card_payment': 18, 'transfer': 8}); prior positives 26; prior-vs-gold disagreements 0. Gold sha256 prefix `124f421c`; model-labelled, not human-reviewed.
- One-sided and refund records (type:split): {'one_sided:dev': 10, 'one_sided:train': 39, 'refund_agreed:train': 4, 'refund_disputed:train': 1}. Leg rows (union of all record legs): 331.
- Pair schema: `pair_id, txn_a, txn_b, kind, split, cross_split, source, label_prior, tier_prior, label_gold, gold_type`; other-record schema: `record_type, txn_a, txn_b, split`; leg-row schema: `id`, `split`, `statement_id`, `account`, `account_type`, `amount`, `raw_amount`, `currency`, `date`, `txn_date`, `posted_date`, `raw_description`.

## Matcher, fictional

- v5 synthetic pairs: 69040 (17260 positive, 800 groups, 86300 leg rows); split:label {'train:0': 41520, 'train:1': 13840, 'val:0': 10260, 'val:1': 3420}; by kind {'near_amount': 17260, 'owned_settlement': 17260, 'same_amount_wrong_purpose': 17260, 'wrong_accounts': 17260}. Schema `group, kind, label, left, right, split`.
- v7 full candidate pairs: 7476774 (schema `candidate_types, decoy, delta, hard_decoy, label, lag_days, ledger_id, left, pair_type, right, same_account, split`); pair groups live in the rows (`pair_group_id`, `pair_type`, `pair_legs`).
- v7 full pair-group leg rows by split/type: test_archetype/card_payment=33163; test_archetype/chargeback=13632; test_archetype/loc_draw=2639; test_archetype/loc_repay=2388; test_archetype/payout_fee=48334; test_archetype/refund=1683; test_archetype/transfer=1587; test_vendor/card_payment=19272; test_vendor/chargeback=657; test_vendor/loc_draw=993; test_vendor/loc_repay=760; test_vendor/payout_fee=19753; test_vendor/refund=1503; test_vendor/reversal=198; test_vendor/transfer=6415; train/card_payment=128328; train/chargeback=4758; train/loc_draw=6613; train/loc_repay=6520; train/payout_fee=100374; train/refund=9580; train/reversal=1281; train/transfer=45062; val/card_payment=9294; val/chargeback=290; val/loc_draw=486; val/loc_repay=380; val/payout_fee=2005; val/refund=793; val/reversal=142; val/transfer=4786.
- v7 full candidate pairs by split/label/hard_decoy: test_archetype/0/0=2580907; test_archetype/0/1=17141; test_archetype/1/0=43146; test_vendor/0/0=544920; test_vendor/0/1=6911; test_vendor/1/0=21051; train/0/0=3839675; train/0/1=48699; train/1/0=128787; val/0/0=233968; val/0/1=3748; val/1/0=7821.

## Private-only: real-derived fitting targets

- `targets/ledger-targets.json` sha256 `8061205608106a45fbbdf24dd501bf56ae47c95e4f984437fdb5b7c1cb0fb9ab`; `targets/receipt-targets-full.json` hash is in the private manifest.

## Permission states

| source | part | access | training | redistribution | basis |
| --- | --- | --- | --- | --- | --- |
| household_statements_and_derivatives | private | user-owned, local only (D-009) | local training only; never uploaded | no (separate decision required for any upload) | D-009; labels are Claude-policy labels, user-confirmed where the tier says so |
| real_pairs_and_gold | private | local only (D-009) | local only | no | model-labelled match gold (2 Sonnet passes), not human-reviewed; 4 prior pair labels user-confirmed |
| real_derived_v7_targets | private | local only (D-009) | consumed by the simulator only | no; sha256 recorded in the public manifest | aggregates derived from household statements |
| delaware_state_cards | public | public | allowed | allowed | Public Domain (data.delaware.gov); ledgers A, F, F2 |
| dc_purchase_cards | public | public | allowed | allowed with attribution | CC BY 4.0 (DC Office of Contracting and Procurement); attribution: "Contains data from the DC Office of Contracting and Procurement purchase card data, CC BY 4.0"; ledgers DC (test_dc, dc_audit1, dc_audit2) |
| overture_places | upstream of v7 full | public | per-theme licence of release 2026-10-21.0 | not redistributed as such; names enter v7 full only as merchant pools of fictional ledgers | Overture Maps release 2026-10-21.0 per-theme licence; terms not re-verified here |
| claude_written_lexicon | upstream of v7 full and v5 synthetic | project-authored | allowed | project decision | Claude-written merchant lexicon (experiments/v5/lexicon) |
| v7_full_synthetic | public/fictional | generated | allowed | project decision (D-009 covers private rows, not fictional ones) | fictional, informed by real aggregates (targets private); simulator v7-sim-1, seed 7 |
| v5_synthetic_pairs | public/fictional | generated | allowed | project decision | fictional (v5 synthetic-i2 generator) |

Access, training and redistribution are separate states. Anything marked project decision or not re-verified needs an explicit decision before use outside this machine. Nothing here authorizes an upload.

## Holdout check (B-D4)

- Holdout statement ids 19 (non-empty), work ids 59 (manifest 56 + CSV-derived 3); overlap 0.
- Real rows in work set 1770 of 1770; in holdout 0. Record-leg transactions checked 331, outside work set 0.

## Verification state

Built locally by the builder with hash comparison of two builds and the holdout assertions above. This is not a model result; label quality is as stated in the sections above.
