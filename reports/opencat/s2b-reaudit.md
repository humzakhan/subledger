# S2b re-audit of the v2 label maps (final round)

Date: 2026-11-16. Reviewer: Claude (Opus 5.5), single annotator, double pass.
Scope: read-only review of the v2 maps for Delaware (DE), DC, Connecticut (CT) and Los Angeles (LA), plus a logic-only check of Toronto.
No map or taxonomy file was edited. Nothing was committed and no GPU work was run.
No private, statement or etest-src path was opened. Toronto labels are not quoted anywhere in this report.

Label meaning used: "a business categorizing this vendor payment would pick this category".
The target is mapped-side noise of 5% or less.

Outputs:

- `reports/opencat/s2b-reaudit-verdicts.csv` has 300 rows × 3 taxonomies. It uses the audit-1 column layout. For LA, `native_label` is written as `label || secondary`.
- This report.

## 1. Method

- **Sample.** `reports/opencat/s2b-reaudit-sample.csv` holds 300 rows from `reaudit_v2.py`. Each row is one reservoir draw per stratum, where a stratum is (source, target taxonomy, label, LA secondary, isU, changed). Strata were selected with probability ∝ sqrt(rows). The quotas per (isU, changed) were (F,T) 156, (F,F) 104, (T,T) 24 and (T,F) 16.
- **Verdicts.** Each row gets ok, wrong, should_be_U or should_map on guide23, schedc and t2125. All three taxonomies were judged on every row.
- **Conventions kept from audit 1:**
  - The DE/DC guide23 from public-map-1 is accepted.
  - guide23 is U for repairs and advertising.
  - Capitalized or CIP secondaries count as ok.
  - Employee benefits are tax U.
  - Security is 27b/9270.
  - Bars map to Entertainment.
  - Vehicle parts map to 9/9281.
  - LA auto parts under MATERIALS AND SUPPLIES at 22/9270 are accepted. Section 3 shows them as a sensitivity case.
- **Noise definition.** Noise is wrong plus should_be_U on mapped rows, which measures precision. should_map on U rows measures coverage and is reported separately. There were zero should_map verdicts in this round.
- **Exclusion rule.** A mapped label, or LA label‖secondary, is forced to U when about 20% or more of its rows are wrong (a genuinely mixed label). The evidence is the sample row plus a top-vendor profile of that label. Below that share, the residual is treated as irreducible vendor noise at label level.

## 2. Raw error rates (all 300 rows, every judgement)

Columns:

- **targeted:** errors on rows whose audit_target is this taxonomy.
- **mapped-side:** noise among rows the map sends to a non-U code.
- **U-side:** should_map count among U rows.
- **w/sbU/sm:** wrong / should_be_U / should_map.
- **rule/row:** rule-fixable errors versus row noise.

| Source | Tax | n | non-ok | rate | targeted | mapped-side err | U-side | w / sbU / sm | rule / row |
|---|---|---:|---:|---:|---|---|---|---|---|
| DE | guide23 | 73 | 1 | 1% | 0/26 | 1/58 (2%) | 0/15 | 1 / 0 / 0 | 0 / 1 |
| DE | schedc | 73 | 0 | 0% | 0/24 | 0/62 (0%) | 0/11 | 0 / 0 / 0 | 0 / 0 |
| DE | t2125 | 73 | 0 | 0% | 0/23 | 0/62 (0%) | 0/11 | 0 / 0 / 0 | 0 / 0 |
| DC | guide23 | 75 | 3 | 4% | 2/27 | 3/67 (4%) | 0/8 | 1 / 2 / 0 | 1 / 2 |
| DC | schedc | 75 | 3 | 4% | 1/24 | 3/63 (5%) | 0/12 | 2 / 1 / 0 | 1 / 2 |
| DC | t2125 | 75 | 3 | 4% | 0/24 | 3/63 (5%) | 0/12 | 2 / 1 / 0 | 1 / 2 |
| CT | guide23 | 79 | 2 | 3% | 0/27 | 2/59 (3%) | 0/20 | 1 / 1 / 0 | 0 / 2 |
| CT | schedc | 79 | 2 | 3% | 1/26 | 2/68 (3%) | 0/11 | 2 / 0 / 0 | 0 / 2 |
| CT | t2125 | 79 | 1 | 1% | 1/26 | 1/68 (1%) | 0/11 | 1 / 0 / 0 | 0 / 1 |
| LA | guide23 | 73 | 12 | 16% | 5/25 | 12/52 (23%) | 0/21 | 4 / 8 / 0 | 8 / 4 |
| LA | schedc | 73 | 14 | 19% | 4/24 | 14/64 (22%) | 0/9 | 9 / 5 / 0 | 11 / 3 |
| LA | t2125 | 73 | 10 | 14% | 3/24 | 10/64 (16%) | 0/9 | 5 / 5 / 0 | 7 / 3 |

The sample has 21 non-ok rows. Exact verdicts and notes are in the CSV.

- **Rule-fixable errors (label is mixed):**
  - LA PROFESSIONAL & SPECIALIZED SERVICES: rows 36, 46, 59, 60, 94, 118 and 154. These are grants, art commissions, bank or card fees and lab supplies.
  - LA OPERATING SUPPLIES secondary: rows 10 and 83 (waste hauler, uniform rental).
  - LA COMMUNICATION SERVICES secondary: row 120 (electrical distributor).
  - LA Miscellaneous Professional Services: row 216 (uniform service).
  - DC Professional Services NEC: row 209 (association dues). It was reclassified from row noise after the label profile in section 6.
- **Row noise:**
  - LA rows 22, 142, 179 and 251.
  - DC rows 100 and 124.
  - CT rows 26 and 183.
  - DE row 189.

## 3. Weighted noise estimates

### 3a. Design-based estimates (`reaudit_v2.py` strata)

How the estimate is built:

- It is a ratio estimator over the targeted mapped rows (isU=False) in each (source, taxonomy).
- Within each changed cell, rows are weighted by stratum rows / sqrt(stratum rows), which is the inverse of the selection probability up to a constant.
- Cells are combined by row volume.
- The 90% interval comes from a 4,000-replicate bootstrap within cells.
- "Post" means the exclusions in section 8 are applied: excluded strata are dropped from both the numerator and the denominator.

| Source | guide23 pre → post | schedc pre → post | t2125 pre → post |
|---|---|---|---|
| DE | 0.0% [0, 0] → 0.0% | 0.0% → 0.0% | 0.0% → 0.0% |
| DC | 2.1% [0, 6.1] → 2.1% [0, 6.5] | 8.9% [0, 22.3] → 0.0% | 0.0% → 0.0% |
| CT | 0.0% → 0.0% | 2.2% [0, 6.8] → 2.2% [0, 6.9] | 1.5% [0, 5.5] → 1.5% [0, 5.5] |
| LA | 34.8% [9.0, 45.4] → 21.5% [0, 30.8] | 23.0% [0.4, 48.7] → 5.7% [0, 24.0] | 8.2% [0.3, 24.2] → 0.0% |

**How approximate this is.** It is very approximate:

- Each source × taxonomy has only 15–22 targeted mapped rows.
- Each row stands for a whole stratum. One error in a large stratum moves the estimate by 10–20 points. For example, LA guide23 post is 21.5% almost entirely because row 22 stands for all 71k PETROLEUM PRODUCTS rows.
- Judgements on non-target taxonomies are not used for weighting.
- The intervals ignore the between-stratum variance that a one-row-per-stratum design cannot estimate.
- A 0% with a zero-width interval means that no targeted error was drawn. It does not mean the stratum is clean.

### 3b. LA vendor-profile estimates (post-exclusion)

LA dominates the uncertainty, so the largest LA strata were profiled by their top vendors (amounts are row counts). Each stratum's wrong share was then applied to its rows:

- MATERIALS AND SUPPLIES‖POWER: 144k rows at 5.2%.
- MATERIALS AND SUPPLIES‖WATER: 43k rows at 12.7%.
- PETROLEUM PRODUCTS: 71k rows at 9%. This affects guide23 only, because PETROLEUM is U in schedc and t2125.
- OFFICE AND ADMINISTRATIVE: 146k rows at about 15%. This affects schedc and t2125 only, because it is already U in guide23.
- OPERATING SUPPLIES: 102k rows at 9%. This affects t2125, which keeps 9270 under edit L4.
- PROF SERV POWER: 7.2k rows at 5%.
- PROF SERV WATER: 6.1k rows at 7%. This affects guide23 only.
- UNIFORMS, CUSTODIAL, MEDICAL, Equipment Fuels and TRAVEL: profiled clean.
- The unprofiled tail is assumed to be 10% wrong.

| LA | Mapped rows post | Estimated wrong rows | Noise | If vehicle parts under M&S count as wrong |
|---|---:|---:|---:|---:|
| guide23 | 341,272 | ~22.1k | **~6.5%** | ~14.4% |
| schedc | 458,002 | ~39.2k | **~8.6%** | ~14.4% |
| t2125 | 560,064 | ~48.4k | **~8.6%** | ~13.4% |

**Uncertainty.** Treat each figure as about ±3 points. The approximations are:

- Top-vendor shares are extrapolated to each stratum's tail.
- The tail rate is assumed.
- The vendor-to-category judgements are mine.

**Before the exclusions,** the same profiling gives about 13% for guide23, 13.5% for schedc and 10% for t2125.

**Remaining noise.** The remaining excess over 5% is vendor-level contamination. It sits inside large labels whose majority mapping is correct: generator-fuel and portable-toilet vendors under M&S, and telecom, HVAC and furniture vendors under OFFICE AND ADMINISTRATIVE. No label-level edit removes it without forcing more than half of LA's mapped rows to U.

**Stricter option (not recommended).** Forcing OFFICE AND ADMINISTRATIVE to U for schedc and t2125 would bring:

- schedc to ~5.5%;
- t2125 to ~6.4%.

The cost is 146k mapped rows, which is 32% of LA schedc and 26% of LA t2125.

### 3c. Row-weighted overall (four sources, post-exclusion)

| Tax | DE+DC+CT weighted (design) | LA (profile) | Pooled by mapped rows |
|---|---:|---:|---:|
| guide23 | ~0.1% | ~6.5% | ~1.2% |
| schedc | ~1.8% | ~8.6% | ~3.2% |
| t2125 | ~1.2% | ~8.6% | ~3.0% |

The pooled figures are rough. The DE, DC and CT parts come from the design-based estimates and inherit their small-sample caveats.

## 4. Double pass

Pass 1 ran forward through rows 0 to 299. Pass 2 ran in reverse, without looking at the pass-1 verdicts until reconciliation.

**Disagreements: 11 taxonomy cells in 5 rows.** That is 11 of 900 cells (1.2%), touching 5 of 300 rows.

| Row | Cells | Pass 1 | Pass 2 | Reconciled |
|---:|---|---|---|---|
| 142 | g, s, t | ok | wrong (association conference billed as travel) | flagged (row noise, low confidence) |
| 103 | g, s, t | flagged (Echosat read as an ISP) | ok | ok (satellite TV/internet service under its label is consistent) |
| 291 | s, t | ok | should_map 18/8810 | ok (row stays U; the label is mixed) |
| 56 | s, t | ok | should_be_U | ok |
| 72 | g | ok | Groceries (Sysco) | ok (food-service distributor counts as supplies, not groceries) |

All reconciled verdicts are recorded in the `pass1_flags`, `pass2_flags` and `note` columns of the verdicts CSV.

## 5. Verification of the v1 fixes

All five fix families are verified in the open v2 maps (DE, DC, CT and LA). Every audit-1 sample row that exercises a fix is judged ok in this round.

| Fix | Check | Result |
|---|---|---|
| Utilities regex | No Watercraft, Waterfowl, Telephone Repair, revenue or tax labels in 25/9220 in any v2 map | verified |
| Employee benefits | No medical, group-life or dental label in 15/8690. CT Insurance-Automobile is now 9/9281 | verified |
| Generator fuel | CT Diesel-Generator, CT Watercraft Fuel and LA FUEL FOR GENERATION are 22/9224 (not 9/9281) | verified |
| Postage | Postal and Regular Postage are 18/8810. CT Express Postage is 18/9275 as intended. The LA "Postage, Shipping & Delivery" variants remain 27b/9275 as a mixed label (open question) | verified |
| DE/DC hardware-as-software | DE/DC Computers MCC and CT IT Hardware are U for schedc and t2125 | verified |

**Toronto: the fixes were NOT propagated.** This is a counts-only logic check; no labels are quoted.

- `toronto-v2.yaml` entries are identical to `toronto-v1.yaml`.
- Re-running the fixed `author.py` rules over each Toronto label shows exactly 4 entries whose (guide23, schedc, t2125) differ from the current entry:

| Transition (current rule → fixed rule) | Entries | Rows |
|---|---:|---:|
| advertising: guide23 Professional services → U | 1 | 9,232 |
| freight → office-postage: 27b/9275 → 18/8810 | 1 | 2,303 |
| repairs: guide23 Professional services → U | 1 | 109 |
| legal → ambiguous-default: 17/8860 → U | 1 | 20 |

- The hardware-as-software pattern has 1 hit, and it is a software label, so it is correct as is.
- The generator-fuel and utility-regex patterns have 0 hits.

## 6. Label profiles behind the exclusions

These profiles are based on top vendors by row count.

- **LA PROFESSIONAL & SPECIALIZED SERVICES:** more than 50% is not legal or professional work. It includes lab supplies, cultural and matching grants, bank or card fees and art commissions. The sample has 7 errors in 7 rows.
- **LA Miscellaneous Professional Services (3,145 rows):** about 71% is uniform service (UNIFIRST 2,305, VESTIS 199). The uppercase MISCELLANEOUS PROFESSIONAL SERVICES label (627 rows, about 16% wrong) is kept.
- **LA SUPPLIES & OTHER SERVICES‖COMMUNICATION SERVICES (9,787 rows):** about 50% is equipment or installation vendors (electrical distributors, cabling contractors), not telecom service.
- **LA SUPPLIES & OTHER SERVICES‖OPERATING SUPPLIES (102,062 rows):**
  - About 27% is not supplies: uniform rental (Vestis 7,011, Aramark 887), waste hauling (6,548), equipment rental (Herc 4,103), portable toilets (1,664), HVAC service (709) and fire-equipment service (670).
  - For t2125, uniform rental and equipment rental also belong in 9270, so only waste and fire service are wrong there (about 9%). For that reason t2125 keeps 9270.
- **LA PROFESSIONAL SERVICES‖WATER REVENUE FUND (6,069 rows):**
  - About 34% is wrong for schedc 17 and t2125 8860: security guards (1,256, which belong in 27b/9270), Waste Management (189) and linen service (125).
  - Only about 7% is wrong for guide23 Professional services, because the guard and security convention maps to Professional services. guide23 is therefore kept.
  - The POWER REVENUE FUND counterpart is about 5% wrong and is kept.
- **DE Professional Services-Not Elsewhere Classified (3,573 rows):**
  - About 35–40% of identifiable rows are wrong for 17/8860: fire-extinguisher service 674, SHRM dues 172, a state association 112, and further dues and conferences, bait/ice and signage.
  - Court reporting, legal research and translation are correct.
  - guide23 is frozen public-map-1.
- **DC PROFESSIONAL SERVICES-NOT ELSEWHERE CLASSIFIED (3,253 rows):**
  - PayPal accounts for 1,202 rows and is unidentifiable.
  - Of the identifiable rows, about 35–45% are wrong for 17/8860: SHRM dues 321, security 166, shredding 88, locksmith 66, grant and survey software, card-processor fees and association dues.
  - guide23 is frozen public-map-1.
- **Kept below the 20% threshold:**
  - PETROLEUM PRODUCTS: about 9% wrong (lubricants, AQMD fees, energy marketers).
  - MATERIALS AND SUPPLIES‖POWER: about 5%; about 15% with vehicle parts counted wrong.
  - MATERIALS AND SUPPLIES‖WATER: about 13%; about 44% with vehicle parts counted wrong.
  - OFFICE AND ADMINISTRATIVE: about 15%.
  - UTILITY SERVICES: about 16% UPS/FedEx.
  - TRAVEL base label: 98 rows.

## 7. Freeze recommendation

| Source | guide23 | schedc | t2125 | Basis |
|---|---|---|---|---|
| Delaware | FREEZE | FREEZE-WITH-EXCLUSIONS (D1) | FREEZE-WITH-EXCLUSIONS (D1) | Design estimate 0%; raw at most 2%. D1 removes a mixed label covering 1.1% of mapped rows |
| DC | FREEZE | FREEZE-WITH-EXCLUSIONS (C1) | FREEZE-WITH-EXCLUSIONS (C1) | guide23 2.1% [0, 6.5]. schedc 8.9% → 0% after C1; raw 5% |
| CT | FREEZE | FREEZE | FREEZE | At most 2.2%; row noise only |
| LA | FREEZE-WITH-EXCLUSIONS (L1, L2, L3, L4) | FREEZE-WITH-EXCLUSIONS (L1–L5) | FREEZE-WITH-EXCLUSIONS (L1, L2, L3, L5) | Profile estimate after exclusions is ~6.5 / 8.6 / 8.6% (±3). The excess over 5% is irreducible vendor noise at label level (section 3b) |
| Toronto | FREEZE-WITH-EXCLUSIONS (T1) | FREEZE-WITH-EXCLUSIONS (T1) | FREEZE-WITH-EXCLUSIONS (T1) | Logic only, no sample. Propagate the 4 fixed-rule entries |

No source is recommended for DROP.

**LA caveat.** LA is the one source whose residual is above 5%. It can be accepted as irreducible, but downstream training should weight or monitor LA. If the 5% bar is treated as strict, apply the optional OFFICE AND ADMINISTRATIVE exclusion from section 3b.

## 8. Exact edits (11 entry edits)

These are replacements in the existing map format. Numeric codes are quoted; `U` and `27b` are bare. Each block replaces the existing entry of the same key in full. L5 is a new key under `secondary_entries`. `build.py` looks up `secondary_entries[label + '||' + native_label_2]` before the base entry, so L3, L4 and L5 apply only to that secondary.

### `experiments/opencat/map/la-v2.yaml`: 5 edits

L1 replaces the entry at about line 1316 under `entries:`.

```yaml
  PROFESSIONAL & SPECIALIZED SERVICES:
    guide23: U
    schedc: U
    t2125: U
    rule_id: ambiguous-default
```

L2 replaces the entry at about line 1151 under `entries:`.

```yaml
  Miscellaneous Professional Services:
    guide23: U
    schedc: U
    t2125: U
    rule_id: ambiguous-default
```

L3 replaces the entry at about line 1635 under `secondary_entries:`.

```yaml
  SUPPLIES & OTHER SERVICES||COMMUNICATION SERVICES:
    guide23: U
    schedc: U
    t2125: U
    rule_id: ambiguous-default
```

L4 replaces the entry at about line 1610 under `secondary_entries:`.

```yaml
  SUPPLIES & OTHER SERVICES||OPERATING SUPPLIES:
    guide23: U
    schedc: U
    t2125: '9270'
    rule_id: other-expense
```

L5 is a new key under `secondary_entries:`. The base `PROFESSIONAL SERVICES` entry is unchanged.

```yaml
  PROFESSIONAL SERVICES||WATER REVENUE FUND:
    guide23: Professional services
    schedc: U
    t2125: U
    rule_id: ambiguous-default
```

### `experiments/opencat/map/delaware-v2.yaml`: 1 edit

D1 replaces the entry at about line 1223. guide23 and `guide_rule_id` are unchanged.

```yaml
  Professional Services-Not Elsewhere Classified:
    guide23: Professional services
    schedc: U
    t2125: U
    rule_id: ambiguous-default
    guide_rule_id: public-map-1
```

### `experiments/opencat/map/dc-v2.yaml`: 1 edit

C1 replaces the entry at about line 1577. guide23 and `guide_rule_id` are unchanged.

```yaml
  PROFESSIONAL SERVICES-NOT ELSEWHERE CLASSIFIED:
    guide23: Professional services
    schedc: U
    t2125: U
    rule_id: ambiguous-default
    guide_rule_id: public-map-1
```

### `experiments/opencat/map/toronto-v2.yaml`: 4 edits (T1, mechanical)

Toronto labels are sealed and are not quoted. T1 regenerates the 4 stale entries from the fixed rules in `author.py`. Run it from the repository root. It must change exactly 4 entries; the assert stops it otherwise.

```python
import re, yaml
from pathlib import Path
src = Path('experiments/opencat/map/author.py').read_text(encoding='utf-8')
ns = {'re': re}; exec(src[src.index('RULES=['):src.index('def build_maps')], ns)
p = Path('experiments/opencat/map/toronto-v2.yaml')
d = yaml.safe_load(p.read_text(encoding='utf-8'))
changed = 0
for label, e in d['entries'].items():
    a = ns['authored'](label)
    if (a['guide23'], a['schedc'], a['t2125']) != (e['guide23'], e['schedc'], e['t2125']):
        e.update(guide23=a['guide23'], schedc=a['schedc'], t2125=a['t2125'], rule_id=a['rule_id'])
        changed += 1
assert changed == 4, changed
p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False), encoding='utf-8')
```

This rewrite re-serializes the whole file. If the file layout must stay byte-stable, apply the same 4 replacements by hand from the script's matches.

## 9. Coverage impact (mapped rows forced to U)

| Source | guide23 | schedc | t2125 |
|---|---:|---:|---:|
| LA | 462,220 → 341,272 (−120,948, −26%) | 585,019 → 458,002 (−127,017, −22%) | 585,019 → 560,064 (−24,955, −4%) |
| Delaware | 0 | 310,961 → 307,388 (−3,573, −1.1%) | same as schedc |
| DC | 0 | 53,949 → 50,696 (−3,253, −6.0%) | same as schedc |
| CT | 0 | 0 | 0 |
| Toronto | −9,341 (advertising, repairs → U) | 2,303 rows move 27b → 18; −20 to U | 2,303 rows move 9275 → 8810; −20 to U |

## 10. Open questions (non-blocking)

1. **LA PURCHASED WATER/POWER (7,460 rows), mapped to 25/9220.** These are wholesale power and feed-in-tariff producer payments. They are a utility-company cost of sales, not a business utility bill. It is kept for now; part 1 of COGS may fit better.
2. **LA "Postage, Shipping & Delivery" variants at 27b/9275.** This is a mixed postage and courier label. It is kept as freight.
3. **LA BUSINESS TAX labels and the Asurint background checks.** Tax-line and 17-versus-27b placement were not sampled in this round.
4. **Vehicle parts under LA MATERIALS AND SUPPLIES at 22/9270.** If the 9/9281 convention is applied strictly, LA noise rises to about 13–14% (section 3b). Since that is a vendor-level issue, a vendor-pattern override would be the fix, not a label edit.
5. **Optional OFFICE AND ADMINISTRATIVE exclusion for LA schedc/t2125.** See section 3b.
