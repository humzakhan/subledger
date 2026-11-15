# rc3 confirm ticket 03, use 2 of 6 (assembled: rc2 under H0 + H3 v2 suggest-only rerank): counts only

Ticket `private/lab/rc3/tickets/03-assembled.json` sha256 `358b1e6589125565d46a03e650cf609be2c7e71fa3f0f449eeca70113dcaccf9` (with copied harness/rerank/candidates sources).
Frozen: chain list `8d27a7a7...981f`, prompt `533797c3...7b7c`, category guide `16c33e58...156d`; git blobs harness `39e7f476`, rerank `90ad7f17`, candidates `d36bc85d`.
Dry run on tune (no ticket) reproduced all 1,697 stored H0 records (all fields), top-10, all 366 candidate lists, and the 266 measured 9B prompts, raw outputs and picks exactly.
One H0 full-timeline warm replay (1,074 s) + 9B rerank of every asked confirm row; base and candidate are the same replay, paired by row id. Bootstrap CI90 clustered by grp (300 groups, 1,000 resamples).
Confirm rows: 749, all month 3+. Asked: 176. Parse fallbacks: 0. Pick differs from model top-1: 67 of 176. Total runtime 1,102 s.

| metric | base (rc2/H0) | candidate (+H3) | paired delta (CI90) |
| --- | --- | --- | --- |
| silent coverage | 76.50% (573) | 76.50% | 0 (suggest-only) |
| silent precision | 96.68% (554/573) | 96.68% | 0 |
| precision lower bound (CP 95%, two-sided) | 0.9487 | 0.9487 | |
| top-1 incl. suggestions | 85.58% | 87.32% | +1.74 pts (+0.27 to +3.31) |
| asked-row top-1 (176) | 49.43% | 56.82% | +7.39 (+1.14 to +13.64) |
| asked-row top-3, pick first | 65.91% | 74.43% | +8.52 (+4.55 to +12.50) |
| burden / 100 rows | 102.14 | 96.40 | -5.74 (-9.13 to -2.79); -5.62% of base (-10.24% to -2.68%) |

Silent precision by source (base): mem_conf 98.57% (344/349), mem_prov 93.30% (167/179), model 95.56% (43/45).

## Plan section 7 gates (candidate, unrounded)

| gate | value | verdict |
| --- | --- | --- |
| precision >= 0.950 | 0.966841 | PASS |
| precision lower bound >= 0.93 | 0.948701 | PASS |
| top-1 >= 88% | 0.873164 | **FAIL** |
| top-1 paired gain >= +3 pts | +1.7356 (CI90 +0.27 to +3.31) | **FAIL** |
| coverage >= 78% | 0.765020 | **FAIL** |
| burden delta CI90 upper <= +5% of base | -2.68% | PASS |

rc3 does not promote on this run: three gates fail. Confirm ticket 03 is spent; no re-tuning. Ledger: ticket 02 (H1) was never spent, so this is use 2 of 6; the ticket JSON and `rerank.py` keep the label "3 of 6" (asserted by the ticket, left unchanged).

## Notes
- The tune projection (+4.33 pts top-1) did not hold on confirm (+1.74); the asked-row gain (+7.39) is 38% of tune's (+19.2) but its CI90 excludes 0. Tune was optimistic (CI90s do not overlap). Every H3 and assembled value landed inside the plan §5 pre-registered ranges.
- Coverage 76.5% is below the 78% gate (H1 would not have helped: it cost 6.36 pts on tune); precision comes from the base harness, unchanged by suggest-only H3.
- Provisional memory causes 12 of the 19 silent errors (93.30% vs 98.5% on tune).
- Unverified: single-annotator labels; one confirm run; the CP bound is two-sided 95% as in the harness.
