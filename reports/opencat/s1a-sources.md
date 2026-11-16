# S1a — public transaction ledger licence gate

Checked 2026-11-16. No bulk data downloaded. Counts and spans came from publisher metadata or small aggregate API queries. Direct HTTP requests used the generic User-Agent `finlab-research/0.1 (public-data research)`. Metadata hashes are SHA-256 of the raw JSON response bytes fetched.

| Candidate | Gate | Licence | Rows / span | Label field | Reason |
|---|---|---|---:|---|---|
| Connecticut Open Expenditures — Ledger Current | **PASS** | Public Domain | 6,300,505; 2019-07-03–2026-11-20 | `expense_category` | Public API; vendor, amount, payment date, GL category; no cardholder/employee field. Vendor type does include sole proprietors. |
| Massachusetts CTHRU Statewide Spending | Fail | Public Domain U.S. Government | 49,351,324; 2008-09-22–2026-11-13 | `object_class`, `object_code` | Employee reimbursements are included in spending and vendor/payee can be an individual; cannot guarantee employee names are absent. |
| Austin Finance Online eCheckbook | Fail | Not stated | 2,148,992; 2008-10-01–2026-11-13 | `ocat_nm`, `obj_nm` | Useful fields and API, but dataset metadata states no licence. |
| Chicago Vendor Payments | Fail | “See Terms of Use” | 487,211; mixed `check_date` values | None | Custom portal terms and no category field. Date column also mixes dates and year-only rollups. |
| Ohio Checkbook / DataOhio | Fail | Not stated in accessible metadata | 170,058,609; FY2022–FY2026 files | `expense_category` | DataOhio page requires account login and access approval; public API access not verified. |
| Washington State Open Checkbook | Fail | Disclaimer says public domain but prohibits commercial use/licensing | Not exposed; biennium files 2013–15 to 2025–27 | Subobject code | License restriction is outside the allowlist; no API metadata JSON exposed by the checkbook page. |
| Utah State Expenditures | Fail | No allowlisted licence located | 43.8M; source last updated 2018-07-23 | `cat1`–`cat3` | Portal reports vendor/category fields, but current API metadata endpoint returns 404 and licence is unstated. |
| Maryland MD-VIEW | Fail | Not stated | Not stated; FY2008 onward summary | None verified | Vendor/agency payment summaries for payees over $25,000, not transaction rows; no category/API. |
| Ontario Public Accounts Detailed Schedule of Payments | Fail | Ontario.ca Terms of Use | Annual files 2014–15 to 2025–26; row count not in metadata | None verified | Dataset explicitly excludes OGL Ontario and uses custom terms; annual schedules not shown to have transaction dates/categories. |
| Québec SEAO contract data | Fail | CC BY 4.0 | 431 weekly/monthly resources; XML since 2009 / JSON since 2021 | Extra-expense `source` description | Licence and machine-readable bulk pass; records are supplementary contract expenses rather than a general payment ledger and the free-text description is not a stable category label. |
| Alberta open data search | Fail | — | No qualifying dataset identified | — | Fresh catalogue search found no category-bearing card/vendor-payment ledger. |
| BC open data search | Fail | — | No new qualifying dataset identified | — | Fresh search found no additional dataset; existing BC PCard entry remains aggregated by merchant without date/category. |
| Seattle open data search | Fail | — | No qualifying vendor-spend dataset identified | — | Search surfaced parking-revenue transactions, not vendor spending. |
| Texas Comptroller Payments to Payee | Fail | No allowlisted licence statement found | Not stated; current FY plus prior nine FY | Object / Object Category | Vendor, date, amount and object category are documented, but no allowlisted licence was found on the publisher pages reviewed. |
| Kansas KanView Vendor Payments | Fail | Not stated | Not stated; portal describes FY2006 onward | `account_description` | Bulk vendor-payment download has vendor, amount, date, and account description, but no allowlisted licence or public metadata JSON was found. |

## Five-line summary

1. **One new source passed:** Connecticut Open Expenditures — Ledger Current (6.30M rows; Public Domain).
2. Massachusetts has 49.35M matching ledger rows and Public Domain U.S. Government metadata, but employee-reimbursement payees make the privacy gate uncertain, so it fails.
3. Austin has an API and 2.15M rows, but no licence; Chicago has custom terms and no category field.
4. The Texas, Kansas, Ohio, Washington, Utah, Maryland, Seattle, and Canada checks produced no additional source passing every gate.
5. Brand/code references: NSI is BSD-3-Clause with OSM category tags; Wikidata structured data is CC0 and exposes P452 industry; IRS Rev. Proc. 2004-43 has a limited-purpose MCC table.

## Brand and code references

- **Name Suggestion Index (NSI):** [repository](https://github.com/osmlab/name-suggestion-index), [package licence](https://github.com/osmlab/name-suggestion-index/blob/main/package.json). The current package metadata says BSD-3-Clause. Brand entries do carry OSM category tags such as `shop=department_store` and `amenity=fuel`, often with `brand:wikidata`; these tags are not a normalized industry taxonomy.
- **Wikidata:** [licensing policy](https://www.wikidata.org/wiki/Wikidata:Licensing) says structured data is CC0. Retrieve brand → industry pairs using property [P452](https://www.wikidata.org/wiki/Property:P452) through WDQS, for example: `?brand wdt:P31/wdt:P279* wd:Q431289; wdt:P452 ?industry`.
- **IRS MCC reference:** [Revenue Procedure 2004-43, IRS Internal Revenue Bulletin 2004-31](https://www.irs.gov/irb/2004-31_IRB#Rev-Proc-2004-43), table “Merchant Category Codes to Determine Reportable Payment Card Transactions.” Its legal basis as a U.S. Government work is [17 U.S.C. §§ 101 and 105](https://uscode.house.gov/us/usc/t17/s105/). It is a limited-purpose tax reporting/TIN-matching crosswalk, not a complete current network MCC directory; [current Form 1099-K instructions](https://www.irs.gov/instructions/i1099k) still use the four-digit MCC concept.

## Evidence and limits

Raw metadata JSON SHA-256 values and detailed field lists are in [`s1a-sources.yaml`](./s1a-sources.yaml). The Connecticut count/date span, CTHRU count/date span, Austin count/date span, and Chicago count/date summary were queried through aggregate API calls. Other counts/date ranges are portal metadata or file-period descriptions. Where the source had no accessible metadata JSON or public API, the YAML records `null` rather than fabricating a hash/count. Massachusetts remains uncertain at field-value level because the publisher documents individual payees and employee reimbursements; it was conservatively failed. The IRS 2004 MCC table is historical and purpose-limited.

