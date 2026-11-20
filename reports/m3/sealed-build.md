# M3 sealed build

The sealed extraction and history inputs are pinned for custody.

The extraction targets have code and source-evidence checks. Independent human gold review and the custodian's one-time unlock are pending. The sealed exclusion slot pins the do-not-train inventory.

## Cohorts

| Family | Parents | Native inputs | Local OCR inputs | Parents per EN/FR × CAD/USD cell |
| --- | ---: | ---: | ---: | ---: |
| f01 | 32 | 32 | 32 | 8 |
| f02 | 32 | 32 | 32 | 8 |
| f03 | 28 | 28 | 28 | 7 |
| f04 | 28 | 28 | 28 | 7 |
| f05 | 32 | 32 | 32 | 8 |
| f06 | 32 | 32 | 32 | 8 |
| f07 | 28 | 28 | 28 | 7 |
| f08 | 28 | 28 | 28 | 7 |

| Measure | Seen | Unseen |
| --- | ---: | ---: |
| Parents | 120 | 120 |
| Rows | 3216 | 3088 |
| Pages | 208 | 208 |
| Multi page parents | 88 | 88 |
| Multi account parents | 40 | 48 |
| Fx parents | 88 | 88 |
| Fx rows | 256 | 272 |
| Reserved descriptions | 1472 | 1608 |

History has 80 ledgers and 400 code-gold questions. Each of the four language/currency cells contains 20 ledgers and 100 questions. Code replay checked all 400 questions against the tool contract.

The extraction build has 0 unresolved parent failures. The first attempt hit 6 font resource-name checks. The resumed invocation verified existing artifacts and completed missing parents in 175.6 seconds with peak worker RSS 1082396 KiB.

Multi-page statements span two pages. The sealed build pins the original authoring revision and records the scorer source hashes available at handoff.

## Evidence coverage

Each phenomenon cell gives visible parents over constructed parents. OCR input comes from actual degraded renders.

| Phenomenon | Seen native | Seen OCR | Unseen native | Unseen OCR |
| --- | ---: | ---: | ---: | ---: |
| credit suffix | 52/52 | 52/52 | 60/60 | 60/60 |
| fee | 120/120 | 120/120 | 120/120 | 120/120 |
| fx | 88/88 | 88/88 | 88/88 | 88/88 |
| interleaved columns | 32/32 | 32/32 | 32/32 | 32/32 |
| ligature | 0/120 | 0/120 | 0/120 | 0/120 |
| missing year | 120/120 | 120/120 | 120/120 | 120/120 |
| nbsp | 0/32 | 0/32 | 0/60 | 0/60 |
| refund | 120/120 | 120/120 | 120/120 | 120/120 |
| repeat | 120/120 | 119/120 | 120/120 | 118/120 |
| repeated header | 64/64 | 64/64 | 56/56 | 56/56 |
| split token | 120/120 | 120/120 | 120/120 | 94/120 |
| thin space | 0/28 | 0/28 | 0/60 | 0/60 |
| trailing minus | 64/64 | 64/64 | 64/64 | 64/64 |
| wrapped | 120/120 | 120/120 | 120/120 | 94/120 |

| Resolved field | Seen native | Seen OCR | Unseen native | Unseen OCR |
| --- | ---: | ---: | ---: | ---: |
| account id | 3216 | 3216 | 3088 | 3077 |
| amount | 3216 | 3209 | 3088 | 3047 |
| description | 3216 | 3210 | 3088 | 3008 |
| original amount | 256 | 256 | 272 | 267 |
| transaction date | 3216 | 3212 | 3088 | 3073 |

| Glyph in decoded source PDF | Seen parents | Unseen parents |
| --- | ---: | ---: |
| U+00A0 | 32 | 60 |
| U+202F | 28 | 60 |
| U+FB01 | 117 | 120 |

The pinned intake normalizes the two spaces and expands the ligature in native text. The table above gives the literal input coverage. The following counts require a resolved field with the ordinary-space or ordinary-letter equivalent.

| Normalized evidence | Seen native | Seen OCR | Unseen native | Unseen OCR |
| --- | ---: | ---: | ---: | ---: |
| U+00A0 | 32 | 32 | 60 | 58 |
| U+202F | 28 | 28 | 60 | 46 |
| U+FB01 | 120 | 119 | 120 | 83 |

## Custodian comparison

The check covered 12 Phase A layouts and 12 smoke fixtures. 4 matched the authorized shared design pins. It used committed PDF hashes and regenerated smoke truth and native intake. Input, source and layout pins reproduced for all 12 fixtures. 0 original PDF byte hashes reproduced.

The relative comparison retains grouping, account scope, and field semantics. It ignores typography and column rearrangement within that structure.

The 480 paired inputs have 353 distinct normalized text fingerprints. Equal normalized text appeared only within native/OCR pairs of the same parent.

| Finding type | Count | Matching set SHA-256 |
| --- | ---: | --- |
| bench v1 content | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| bench v1 group | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| content | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| full layout shape | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| intake text | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| m3 public content | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| m3 public group | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| relative layout shape | 1 | b3f9573e901c5aff7a7acbb7d94cd702eb5994fec6d6e80a8f2a373304d62d58 |
| reserved description | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| reserved design | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| seed | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| statement or ledger | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| template or generator | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| M4 vs frozen public or legacy content | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |
| M4 vs frozen public or legacy fingerprint | 0 | 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570 |

## Custodian adjudication and admission

**BLOCKED.** The frozen Phase A rerun reproduced one `relative_layout_shape`
finding against an `unseen_reserved` family. Every other finding category was
zero. Retire M4 layout `f09`. Avoid grouping the primary transaction register
into activity-day blocks.
Recheck the replacement design and the actual M4 corpus before admission.

## Pins and plan §11

| Artifact | SHA-256 |
| --- | --- |
| Sealed root manifest | 034e8b76ece05da91423eadb61b677d7c5dceb513fa41de31ee6cdd19c77910e |
| Sealed inventory | bea8fe7107bbdab269afc075ef9c8d7ee873006f92f2a2b8899a1e0df9dff0d7 |
| Exclusion file at sealed handoff | c769f5750c1001af0f8487757f16a1f43274eb80d2a6671c9fe5409563843e15 |
| Sealed-build overlap receipt, custodian archive | af1b0e21e4df04c0fb1be217b3d9ffe6ec93157c3f177c1b4985c32c5be707e0 |
| Public gold review 2 exclusion handoff | cf502432fdf0d8d9225f1522edc599826a6bb4c7dd373177f29a245ecf5e15f1 |
| [Frozen exclusion file](../../configs/reader/m3-exclusions-v1.json) | 32506ac701417ed3a1c7188a66e088a5cad656712d3d46ebb4a9afb6d77c7493 |
| [Frozen rerun receipt](sealed-overlap-receipt.json), Git LF bytes | e083df18527914ac99e712e3b4cf762d238907c2b0b7c3cd84874cb995049cf5 |

- The final producer resumed after a font resource-name guard correction. The PDF design, planned parent groups and alignment source pin stayed fixed.
- Independent human gold review and the one-time custodian unlock remain pending. The local review index contains 32 representative parents and 64 paired inputs.
- Literal intake coverage for U+00A0, U+202F and U+FB01 is reported above. The benchmark keeps the pinned intake behavior.
- Public gold review 2 refreshed both manifest pins and added 56 public content
  hashes. The 2 current and 2 superseded manifest/index pairs and 48 revised
  targets bring the public content exclusion set to 2,059. The supplied
  superseded hashes remain reserved. The rerun verified both current manifest
  pins and all 280 public structural fingerprints.
- The compact public wire recognizes public period headings. Sealed scoring should use full rows-v1 predictions and a custodian-owned, one-time run receipt.
- Scope covers Phase A and its smoke fixtures. The future M4 corpus and future M3 baseline and candidate scores require separate receipts.
