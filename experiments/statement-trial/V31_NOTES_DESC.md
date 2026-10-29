## CHECKPOINT

**STATUS:** Parent stopped the A77093EF render for one coordinated restart and will archive the old pilot/checkpoints/sample. DESC source corrections are ready; no DESC heavy job is running.

## Cash-flow follow-up — 2026-10-26

`world.py` schedules payments on the latest payroll date inside the card due window and pays statements in full when available chequing funds cover them. One recurring subscription series is assigned to chequing. Amount priors and gates are unchanged.

In-memory verification used the archived 50-household pilot plan, 20 attempts per household, and public fictional profile fixtures. Private profile files were not opened; these results are therefore not an exact replay of calibrated pilot profiles. **43/50 passed.**

| Failing household | Gate and violations | Root-cause aggregates |
|---|---|---|
| h00115 | SPEND-TO-INCOME: 1 | Spend/income 0.365; fixed obligations $47,660 / income $161,996 (29.4%). Purchase volume too low. |
| h00157 | SPEND-TO-INCOME: 1 | Spend/income 0.442; fixed obligations $174,585 / income $472,314 (37.0%). Purchase volume too low; the earlier card-limit failure cleared. |
| h00496 | SPEND-TO-INCOME: 1; CHQ-BALANCE-BOUND: 25 | Spend/income 0.500; fixed obligations $141,777 / income $457,770 (31.0%). Chequing exceeded its 12-month balance ceiling in 25 months; maximum excess $114,688. |
| h00515 | SPEND-TO-INCOME: 1; CHQ-BALANCE-BOUND: 4 | Spend/income 0.526; fixed obligations $43,897 / income $113,297 (38.7%). Chequing exceeded its ceiling in 4 months; maximum excess $6,191. |
| h00531 | SPEND-TO-INCOME: 1; CHQ-BALANCE-BOUND: 1 | Spend/income 0.360; fixed obligations $50,190 / income $170,623 (29.4%). Chequing exceeded its ceiling in 1 month; maximum excess $1,058. |
| h00793 | SPEND-TO-INCOME: 1; CHQ-BALANCE-BOUND: 19 | Spend/income 0.546; fixed obligations $225,930 / income $760,097 (29.7%). Chequing exceeded its ceiling in 19 months; maximum excess $141,628. |
| h00853 | SPEND-TO-INCOME: 1 | Spend/income 0.393; fixed obligations $58,496 / income $171,312 (34.1%). Purchase volume too low. |

None of these households has fixed obligations greater than income. The four chequing failures are accumulated excess cash, not payment-timing deficits. Residual SPEND-TO-INCOME failures need the permitted calibrated volume/profile inputs to determine whether the purchase prior is underproducing rows; the public fixture run cannot establish that for the pilot.

Rows per active account-month, with zero months included, from the same 50-household candidate run: **chequing** median 2, p10 1, p90 39 (2,394 account-months; 0 zero months); **credit card** median 17, p10 5, p90 60 (1,735 account-months; 3 zero months).

Producer hashes: `world.py` SHA256 `627520E9A0E48DB146B3F7458AEA4BAF24ED24E589B7AC74A919FE4DCA0FFC3D`; `world_calibration.py` SHA256 `99FB7415808EA3E55A50AB502704AC675B48D4B37FF0DE5AC6F8116856FE8033`.

**Previous bank-reference blocker fix (superseded):** ATM boilerplate no longer ends in a bare terminal number after location truncation; generated `REF` is kept whole only when at least six digits fit, otherwise the whole token is omitted. That implementation was hash `A77093EF9FAF04C963E0FFF6C7509272D452417C3DAD07F4F1380B270F59FD00`. Fast check at that stage: 5,000 generated strings for each account type, using the gate's exact boilerplate-plus-number and short-REF predicates; 0 hits for card and 0 for chequing.

**LATEST CONTRACT UPDATE 2026-10-26:** ATM-category rows now have `merchant_id: null` and cannot create refunds. ATM is excluded from held-out merchant selection. The default catalogue is 920 (5,890 authored stems) to address the measured >1% maximum stem share while preserving the 55% category-opaque rate and 15% held-out count. Final `descriptors.py` SHA256: `B0B397098FF1EB3CDF17612A2416B57A50FB37E134988D4C6A071BA3D0D71612`. The same ATM-wording check now applies by category with no merchant ID; hyphen share counts stems rather than city suffixes; card balance-transfer rows are distinct from chequing inter-account-transfer boilerplate. INT/EVAL handoff: continue strict collision/task/export checks on rows with merchant identity, no descriptor-string whitelists; reserved merchant strings must still have zero train collisions.

Small contract check only: catalogue 920, held-out 138, held-out nonmerchant categories 0, category-opaque share 0.55. Python syntax compilation passed for the changed Python files. No world, gate4, or realism-gates rerun was made on the old sample.

## Previous A77093EF train-only comparison (superseded; do not reuse after restart)

Gate4 used the same calibrated-only command for the recorded `v3-pilot` baseline and the old 30-household train-only sample. Before: row-shape/amount/timing AUC 0.721173 (95% CI 0.519903–1.000000); account-month AUC 0.752457 (95% CI 0.476480–0.996781). Old sample after: row-shape/amount/timing AUC 0.885051 (95% CI 0.780656–0.991593); account-month AUC 0.664956 (95% CI 0.491746–0.992428). The row AUC exceeded the 0.75 target.

Old sample realism result: 33 gates total, 32 pass, 1 fail (`DESCRIPTOR-SURFACE`). Aggregate counters: 42,494 merchant rows; Amazon share 0.024545; max stem share 0.014426; reported hyphen share 0.027463; 695 ATM-format violations; 4 card income/transfer violations; Square store share 0.004301. No household IDs or row-level examples were copied here. ATM label-only lines and city suffix hyphens were misclassified; the 4 card violations came from treating all `internal_transfer` category rows as checking-only, so the corrected rule checks actual payroll/deposit/inter-account-transfer kinds while allowing the explicit card balance-transfer edge case.

## Parent/INT/EVAL handoff for ATM identity contract

ATM-category rows render bank boilerplate and carry `merchant_id: null`; ATM is excluded from the reserved/held-out merchant-family pool. INT/EVAL should keep collision and task/export guards strict over rows with merchant identity (`merchant_id` present), without descriptor-string whitelists. Reserved merchants still require zero train collisions on their own descriptor strings. The DESC surface gate continues to validate ATM wording by category, independent of merchant identity.

Follow-up changes: compounds render as two words or fused names, with the deterministic hyphenated share below 2%; Square store-number output is about 1% of Square rows; ATM-category purchases render as bank ATM withdrawals with a reference and location; the `CARD` category suffix is removed; the descriptor-surface gate now checks hyphen share, ATM phrasing, Square store-number share, merchant `CARD` tokens, and payroll/deposit/transfer rows on cards.

### 20 fresh fictional examples from the final descriptor code (10 card, 10 chequing)

**Card**

1. SQ *BIRCHWOODCOMPASS FUE
2. CARTER THEATRE       LAVAL
3. SUMMIT THISTLE THEATRE
4. CEDARVALEBEAR LOC 9018
5. GRAND FALCON SERVICES #25
6. PRAIRIE SPOON ENERGY
7. REFUND COPPERFINCH BARREL FOUNDA
8. PAYMENT THANK YOU REF 583554
9. INTEREST CHARGE
10. MONTHLY ACCOUNT FEE

**Chequing**

1. HARBOURHERON SALON LOC 41 HALIFAX
2. ASHBRIDGE BIRCH CHARLOTTETOWN PE
3. BRIARVALE FOX ENERGY LOC 87173 HAMILTON ON
4. MEADOWBROOK REVENUE LOC 1520
5. BROOKFIELD HERON HAMILTON ON
6. RETRAIT GAB 797 CHARLOTTETO
7. DÉPÔT DE PAIE REF 1749303441
8. VIREMENT ENTRE COMPTES
9. RETRAIT GAB REF 620049
10. DEPOSIT REF 876758

DESC fixes 1–4 are implemented; category-opaque selection remains at the original 55% per category.

- Amazon uses only `AMZN MKTP CA*` plus a D-L-D-L-L-D-L-L-D nine-character code; generation probability is 2.5%, and the hard gate allows at most 5% of merchant rows.
- `TST*` is restaurant-only, `SQ *` cafe/small-shop-only, and `PAYPAL *` online-seller-only.
- Merchant names use an expanded authored stem pool, assigned independently of category order; `DESCRIPTOR-SURFACE` caps any one stem at 1% of merchant-identity purchase rows.
- Truncation removes incomplete store identifiers, short numeric orphans, partial province codes, and trailing punctuation. The dataset gate checks short nonprovince fragments after numbers.
- Fix 5: existing category-opaque share, reserved-merchant split, and merchant-family separation were left unchanged.

Files touched: `descriptors.py`, descriptor call in `world.py`, `realism_gates.py`, `realism_gates.yaml`, and this note. The checkout `.venv` created by the earlier offline attempt still exists because PowerShell rejected its removal; no alternate deletion route was attempted.

**Producer hashes for INT coordination (2026-10-26):**

- `descriptors.py`: `B0B397098FF1EB3CDF17612A2416B57A50FB37E134988D4C6A071BA3D0D71612`
- `world.py`: `A04774E130ECE93C9B4BA98B19C4637476F648A9158D20862D4228B9AC1CF44C`
- `realism_gates.py`: `A7A133FBB128AF25311C0D7E75A6934FDC1F3B106B3DE3C735A136350CA6D50A`
- `realism_gates.yaml`: `DE985B3BEC45DEBD9BC5144DC9066A2C4FCFFC449C7010C502CBB5DDFB4554C3`

## Gate4 calibrated baseline

Command used the existing WSL environment and `--profile-calibrated-only` on `v3-pilot`:

```bash
/home/humza/tickmark-train/.venv/bin/python /mnt/f/projects/finance-models-lab/experiments/statement-trial/gate4_realism.py --data-root /mnt/f/projects/finance-models-data --synthetic-root /mnt/f/projects/finance-models-data/synthetic/v3-pilot --profile-calibrated-only
```

Aggregate output: verdict fail; 1,862 WORK rows and 15,086 synthetic rows across four calibrated households; row AUC 0.721173 (95% CI 0.519903–1.000000); account-month AUC 0.752457 (95% CI 0.476480–0.996781). This is the pre-change comparison. After gate4 and realism-gate aggregates remain pending the INT 50-household pilot world/render. Use the same command, changing only `--synthetic-root` to the train-only sample. Do not start another heavy process while INT is rendering or running the pilot.

## Fictional final-generator examples

Generated with seed 31026 using only the shape-v1 aggregate account-type histograms. Exactly 20 card and 20 chequing strings; no private transaction strings were used.

### Card (20)

1. PAYPAL *GOLDEN-RIVER
2. SUNCREST PHARMACY LOC 25
3. TST* OLDMILL-LOON
4. RED-BIRCH  VICTORIA BC
5. RAVENWOOD THEATRE LOC 44 SASK
6. BLUE-RIDGE LAVAL, QC
7. SEQUOIA ATM       TROIS-RIVIÈ
8. LITTLE-THISTLE LOC 16    OTTAW
9. GRAND-LANTERN OTTAWA ON
10. STONEBRIDGE RETAIL VICTORIA BC
11. GRAND-RIVER STORE 20
12. MAPLE-THISTLE SHERBROOKE, QC
13. BLUE-MEADOW #7762
14. SQ *UNDERWOOD MARKET #85417
15. GOLDEN-HERON ADVISORY WINNI
16. AMZN MKTP CA*9W2LL5PT5
17. SILVER-BEAR         VANCOUVER BC
18. SQ *ROSEWOOD COFFEE #24203 VICTORI
19. PAIEMENT REÇU REF 183722
20. PAIE REF 433890

### Chequing (20)

1. GOLDEN-ORCHAR
2. GREYHAVEN SOFTWARE STORE 84992 SASKATOON SK
3. HARBOUR-LANTERN LOC 629 VICTO
4. SILVER-LEAF HAMILTON ON
5. BROOKFIELD SOFTWARE OTTAWA ON
6. WINDERMERE SALON STORE 7290
7. CORALBAY ATM STORE 9595 REGINA
8. TREMBLAY QUÉBEC QC
9. HEDGEROW STORE 1401 EDMONTON AB
10. IRVING HAMILTON ON
11. RIDGELINE VICTORIA BC
12. LUCIOLE CARD LOC 6243 CALGARY AB
13. BLUE-COMPASS ACADEMY #51414 EDM
14. SUMMIT-OWL TORONTO ON
15. BLUE-OWL STORE 6579 TROIS-RIVIÈRES QC
16. SUMMIT-KETTLE STORE 8822 VANCOUVER BC
17. RED-COMPASS HOMES STORE 87243
18. FARADAY HAMILTON ON
19. PAYMENT THANK YOU REF 849861
20. PAYROLL DEPOSIT REF 864347

## Exact next commands after the INT train-only sample is ready

```bash
/home/humza/tickmark-train/.venv/bin/python /mnt/f/projects/finance-models-lab/experiments/statement-trial/gate4_realism.py --data-root /mnt/f/projects/finance-models-data --synthetic-root /mnt/f/projects/finance-models-data/synthetic/v31-desc-train-20261026 --profile-calibrated-only
/home/humza/tickmark-train/.venv/bin/python /mnt/f/projects/finance-models-lab/experiments/statement-trial/realism_gates.py --root /mnt/f/projects/finance-models-data/synthetic/v31-desc-train-20261026 --profiles /mnt/f/projects/finance-models-data/private/real-v1/profiles --out /mnt/f/projects/finance-models-data/synthetic/v31-desc-train-20261026/reports/realism_gates.json
```

Retain only train-split household artifacts in that sample root. Summarize gate4 AUCs and realism gate pass/fail counts; do not inspect or copy any private profile contents into notes.

## Final B0B39709 train-only comparison (2026-10-26)

Ran sequentially on `synthetic/v31-desc-train-20261026` (30 train-only households), using the existing WSL environment. Gate4 was calibrated-only; realism gates used the exact same sample root. Aggregate results only:

- Gate4 baseline (`v3-pilot`, 1,862 WORK rows / 15,086 synthetic rows; 4 calibrated households): row-shape/amount/timing AUC 0.721173 (95% CI 0.519903–1.000000); account-month AUC 0.752457 (95% CI 0.476480–0.996781).
- Gate4 after (fresh train-only sample, 1,862 WORK rows / 29,883 synthetic rows): row-shape/amount/timing AUC 0.885037 (95% CI 0.779969–0.991284); account-month AUC 0.766150 (95% CI 0.630540–0.999835). Verdict: fail; both AUCs exceed the 0.75 threshold.
- Realism gates: 33 total, 32 pass, 1 fail. Failing gate: `DESCRIPTOR-SURFACE` (64 violations / 59,770 rows), all attributed to malformed ATM descriptors. `DESCRIPTOR-PLAUSIBLE` passed with zero violations. The realism command exited 1 because of the failing gate.

These are the first results on the final B0B39709 sample; earlier A77093EF sample aggregates are superseded and were not rerun.

## Regression diagnosis and descriptor corrections (2026-10-26)

Aggregate-only gate4 diagnosis used the same 30 train-household IDs from `v3-full` for the old-descriptor baseline and the fresh B0B39709 sample for the new-descriptor ablations. Only 8 of those households were calibrated for gate4; no household IDs or transaction rows were recorded here.

- Old descriptors (`v3-full` matched-household subset): 30,113 synthetic rows; row AUC 0.870442 (95% CI 0.795617–0.995567).
- New B0B39709 sample: 29,883 synthetic rows; row AUC 0.885037 (95% CI 0.779969–0.991284).
- Ablation on the new sample: without `descriptor_shape_*`, 0.881687 (95% CI 0.748924–0.999996); descriptor shape only, 0.659132 (95% CI 0.579031–0.846046); amount/date/category only, 0.851723 (95% CI 0.715577–0.999917).

Top-10 fold-wise permutation importance for gate4's full row feature set. Mean and median are reported separately for real WORK and synthetic calibrated rows:

| Feature | Mean AUC drop | Real mean / median | Synthetic mean / median |
| --- | ---: | ---: | ---: |
| posted_date_present | 0.239784 | 0.906552 / 1 | 1 / 1 |
| account_type_credit_card | 0.025578 | 0.906552 / 1 | 0.480072 / 0 |
| descriptor_shape_runs | 0.025405 | 10.411923 / 9 | 7.354750 / 7 |
| account_type_chequing | 0.023937 | 0.093448 / 0 | 0.519928 / 1 |
| log_abs_amount | 0.023865 | 3.311185 / 3.214868 | 2.418142 / 2.484907 |
| day_of_week | 0.004980 | 3.331364 / 4 | 2.613593 / 3 |
| descriptor_shape_punctuation | 0.003521 | 0.050848 / 0.033333 | 0.011308 / 0 |
| amount_is_positive | 0.002311 | 0.898496 / 1 | 0.527926 / 1 |
| descriptor_shape_words | 0.002256 | 4.698174 / 4 | 3.935080 / 4 |
| amount_is_negative | 0.002187 | 0.101504 / 0 | 0.461165 / 0 |

Other calibrated-sample shape aggregates: letter share 0.755174 real / 0.792905 synthetic; digit share 0.074947 / 0.080338; whitespace share 0.119031 / 0.115449; punctuation share 0.050848 / 0.011308. The tested `REF` token share was 0 / 0.120001. A simple bank-boilerplate prefix diagnostic measured payment-like text at 0.049946 real / 0.156042 synthetic; the selected ATM labels were 0 / 0.053341. These aggregates support reducing excess bank references and correcting statement-side boilerplate while raising realistic punctuation and descriptor runs.

Generator/gate edits in this pass:
- Keep full ATM withdrawal labels through truncation and never add store identifiers.
- Use card-side payment wording only for payment-credit descriptions; chequing debit instructions use named card-payee forms.
- Reduce fused compound stems and increase the processor-prefix probability to move the observed word/run/punctuation mix toward the WORK aggregates.
- Make `LOC ####` a rare store-label choice; add the 0.5%-of-rows gate.
- Remove a trailing invalid 1–2 letter truncation token unless it is a recognized province/state code; add the corresponding hard gate.
- Keep references and store numbers off interest/fee/card-payment boilerplate; use authored interest wording and gate these rows.
- Preserve the category-opaque share and merchant split/family separation.

Orchestrator-provided fictional pilot audit counts carried into scope: 847 chequing card-payment rows used card-side thank-you text; `LOC ####` occurred on 7.8% of rows; invalid one-letter tails occurred on 1.2%; 850 interest rows had `REF`; Canadian locations occurred on 2.7% of USD rows. The USD location correction needs account currency in the descriptor caller context. That call site was explicitly left untouched during INT's concurrent world.py edit; the generator has an optional currency-aware path, but the current caller does not supply the value, so this item remains unverified and unresolved.

Per the orchestrator, no world rebuild was started while the provisional OCR/task dry run continued. Therefore no after-fix gate4 or realism result exists yet. Syntax/YAML authoring checks only; they are not runtime validation.

Final authoring hashes for the corrections above (2026-10-26):

- `descriptors.py`: `0033413FCFEE6F4DBADB33061519E6B1BC601861227F295C1ED4CC6A36D8C2BB`
- `realism_gates.py`: `1A798C69F8D5EE9F9105A14084976A532CBE8403D23924DCF470C3F204F8874B`
- `realism_gates.yaml`: `095D4C067BAE07FC2D7453F92A7B327566CB4B80112B334C08A31C6AC7307B30`

`world.py` was not changed by DESC. The current gate4/realism results are diagnostics on the pre-fix B0B39709 sample; no post-fix sample was built or scored because the orchestrator explicitly held world rebuilds while the provisional OCR/task dry run continues.

## USD location caller wired (2026-10-26)

After the orchestrator authorized this narrow follow-up, `world.py` now passes the account currency at the existing purchase descriptor call site. The descriptor generator uses stable US city/state locations for USD merchants, omits locations for online sellers, and assigns a stable 3% of non-online, non-ATM merchant identities to cross-border Canadian locations. USD ATM-category descriptors use US locations. Only that descriptor call site was changed in `world.py`; no world rebuild or gate run was started.

Final current hashes:

- `descriptors.py`: `05744304DBD49F47B1A9A420FAACB30551CF1D97587419BD4F3B3FD229718F4B`
- `world.py`: `06422BD7A89B13730C8C2E8FD6B859A5D96060967B02A74449B3206827D96ABF`
- `realism_gates.py`: `7285BE096B02978E5F836010234E622035263FED30F496BBB3AAB2CD3D935E4A`
- `realism_gates.yaml`: `9955B57C804891768A3B7095C38C8640D1EEC0A531A099C1BCA07569DACB1E29`

The prior note saying currency context was unresolved is superseded by this addendum. Syntax/YAML authoring checks passed; runtime behavior still awaits the next authorized build and gate run.
