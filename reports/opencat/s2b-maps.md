# S2b draft taxonomies, maps and vendor keys

Drafts await Opus audit; nothing frozen and no episodes built. Coverage measures rule assignment, not accuracy or tax deductibility. Percentages are row-weighted over S2a normalized rows.

## Taxonomy sizes

- ct-expcat-v1: 352 categories (U is separate).
- dc-mcc-v1: 342 categories (U is separate).
- delaware-mcc-v1: 250 categories (U is separate).
- guide23-v1: 23 categories (U is separate).
- la-exptype-v1: 318 categories (U is separate).
- schedc-v1: 26 categories (U is separate).
- t2125-v1: 22 categories (U is separate).
- toronto-gl-v1: 631 categories (U is separate).

## Coverage and NSI matches

| Source | guide23 % | schedc % | t2125 % | NSI row match % |
|---|---:|---:|---:|---:|
| delaware | 81.912 | 32.829 | 32.829 | 11.726 |
| dc | 74.851 | 25.678 | 25.678 | 4.140 |
| ct | 38.174 | 42.930 | 42.930 | 3.914 |
| la | 10.973 | 11.224 | 11.224 | 6.413 |
| toronto | 4.839 | 5.333 | 5.333 | not computed: sealed vendors |

Toronto coverage uses only distinct label counts; no row/vendor inspection. Its NSI rate requires a separately authorized counts-only vendor pass. No Toronto labels or counts appear in this report.

## Provenance and licensing

See taxonomy/evidence/manifest.json for URLs, retrieval date, pinned NSI commit and downloaded SHA-256 hashes. NSI brand files and BSD-3 licence are retained in the pinned archive; no OSM place database is used. Alias index includes only explicit US/CA/worldwide location sets; subnational exclusions may cause conservative omission. Conflicting aliases with different Wikidata brands are excluded; equivalent IDs select the lexicographically first ID. Geometry/custom location sets are omitted, so match rates are lower bounds for this matcher, not full NSI coverage.

IRS Schedule C is a US government work. CRA category facts are represented with independently written descriptions, not copied form prose. CRA page fetch timed out; form-line review remains open. Delaware and CT: public domain. DC and LA: CC BY 4.0, attributed to DC Office of Contracting and Procurement and City of Los Angeles Controller. Toronto: Contains information licensed under the Open Government Licence – Toronto (https://open.toronto.ca/open-data-licence/). Source attribution details remain in S2a. Optional Wikidata P452 retrieval skipped.

## Audit design

300 unique public rows: 260 mapped target strata and 40 U target strata. Deterministic one-row reservoirs by source × target taxonomy × native label × U status, then source/target round-robin selection with square-root volume weights. All three assignments accompany each row; audit_target in rule_id identifies the sampled stratum. Other assignments in a mapped stratum may be U. This is a review sample, not gold and not an unbiased noise estimator without stratum weights. No row is used as a training label.

## Ambiguity decisions

Top 20 highest-volume native labels with at least one U assignment (operational definition of ambiguous); includes inherited public-map-1 decisions. Unknown purpose stays U.

### delaware

| Native label | Rows | guide23 | schedc | t2125 | Decision |
|---|---:|---|---|---|---|
| Book Stores | 70505 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Industrial Supplies Not Elsewhere Classified | 25295 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Grocery Stores Supermarkets | 19434 | Groceries | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Government Services-Not Elsewhere Classified | 17907 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Home Supply Warehouse Stores | 15617 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Telecom Incl Prepaid-Recurring Phone Svcs | 14133 | Utilities & telecom | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Miscellaneous And Specialty Retail Stores | 13560 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Discount Stores | 11392 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Business Services-Not Elsewhere Classified | 9133 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Organizations Charitable And Social Services | 8918 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Automotive Parts Accessories Stores | 8618 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Wholesale Clubs | 7804 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Schools Educational Svc-Not Elsewhere Classified | 7395 | Education | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Organizations Membership-Not Elsewhere Classified | 6929 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Automobile Parking Lots And Garages | 6822 | Transportation | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Advertising Services | 4763 | U | 8 | 8521 | advertising; insufficient specific purpose for U fields |
| Cable Satellite Other Pay Television Radio Svcs | 4685 | Utilities & telecom | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Electronic Sales | 4571 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Hardware Stores | 4469 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Durable Goods Not Elsewhere Classified | 4353 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |

### dc

| Native label | Rows | guide23 | schedc | t2125 | Decision |
|---|---:|---|---|---|---|
| BOOK STORES | 15578 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| COMMERCIAL EQUIPMENT NOT ELSEWHERE CLASSIFIED | 5835 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| ORGANIZATIONS MEMBERSHIP-NOT ELSEWHERE CLASSIFIED | 3583 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| ORGANIZATIONS CHARITABLE AND SOCIAL SERVICES | 3263 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| BUSINESS SERVICES-NOT ELSEWHERE CLASSIFIED | 3206 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| SCHOOLS + EDUCATIONAL SVC-NOT ELSEWHERE CLASSIFIED | 2574 | Education | U | U | ambiguous-default; insufficient specific purpose for U fields |
| MISCELLANEOUS PUBLISHING AND PRINTING | 2123 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| HOME SUPPLY WAREHOUSE STORES | 2033 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| TRANSPRTN-SUBRBN + LOCAL COMTR PSNGR INCL FERRIES | 1923 | Transportation | U | U | ambiguous-default; insufficient specific purpose for U fields |
| CABLE SATELLITE OTHER PAY TELEVISION RADIO SVCS | 1673 | Utilities & telecom | U | U | ambiguous-default; insufficient specific purpose for U fields |
| MISCELLANEOUS AND SPECIALTY RETAIL STORES | 1622 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| OFFICE PHOTOGRAPHIC PHOTOCOPY + MICROFILM EQUIPMT. | 1451 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| TRANSPORTATION SERVICES NOT ELSEWHERE CLASSIFIED | 1408 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| DIRECT MARKETING-CONTINUITY-SUBSCRIPTION MERCHANTS | 1328 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| COMPUTER MAIN.-REPAIR-SERVICES NOT ELSEWHERE CLASS | 1293 | U | 21 | 8960 | repairs; insufficient specific purpose for U fields |
| GOVERNMENT SERVICES-NOT ELSEWHERE CLASSIFIED | 1219 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| CONSULTING MANAGEMENT AND PUBLIC RELATIONS SVCS | 1136 | Professional services | U | U | ambiguous-default; insufficient specific purpose for U fields |
| INDUSTRIAL SUPPLIES NOT ELSEWHERE CLASSIFIED | 1113 | Shopping & retail | U | U | ambiguous-default; insufficient specific purpose for U fields |
| COMP PROGRAMING DATA PRCSNG INTGRTD SYS DSGN SRVS | 1007 | Subscriptions & software | U | U | ambiguous-default; insufficient specific purpose for U fields |
| COLLEGES UNIV PRO SCHOOLS JUNIOR COLLEGES | 981 | Education | U | U | ambiguous-default; insufficient specific purpose for U fields |

### ct

| Native label | Rows | guide23 | schedc | t2125 | Decision |
|---|---:|---|---|---|---|
| Pass thru Grant Non-State | 98251 | U | U | U | exclude; insufficient specific purpose for U fields |
| Client Services-General | 95893 | U | U | U | exclude; insufficient specific purpose for U fields |
| Food And Beverages | 70034 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Client Subsidies | 47167 | U | U | U | exclude; insufficient specific purpose for U fields |
| State Aid Grants | 42250 | U | U | U | exclude; insufficient specific purpose for U fields |
| ST-Office Equip Lease/Rental | 34440 | U | 20a | 9270 | equipment-rent; insufficient specific purpose for U fields |
| Roadways Services-Contractual | 34214 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| LT-Office Equip Lease/Rental | 33860 | U | 20a | 9270 | equipment-rent; insufficient specific purpose for U fields |
| Drugs & Pharmaceuticals | 26701 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Clothing & Footwear | 26412 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Medical Services-For-Profits | 23405 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Laboratory Supplies | 23253 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Premises Waste/Trash Services | 22144 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Premises Cleaning Supplies | 21010 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Court Appointed Attorneys | 19951 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Attorney Fees | 19775 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Board & Care Of Clients | 19445 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| ST-Motor Vehicle Lease/Rental | 19405 | U | 20a | 9270 | equipment-rent; insufficient specific purpose for U fields |
| Motor Vehicle Fuel - Gasoline | 18487 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Conservator Services | 18322 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |

### la

| Native label | Rows | guide23 | schedc | t2125 | Decision |
|---|---:|---|---|---|---|
| SUPPLIES & OTHER SERVICES | 1572596 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| CONTRIBUTIONS TO OTHER AGENCIES | 48234 | U | U | U | exclude; insufficient specific purpose for U fields |
| RENTALS AND LEASES | 37973 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
|  | 35597 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| IMPROVEMENTS OTHER THAN BUILDINGS | 29797 | U | U | U | exclude; insufficient specific purpose for U fields |
| OTHER OUTSIDE SERVICES | 26015 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| CAPITAL OUTLAYS | 21759 | U | U | U | exclude; insufficient specific purpose for U fields |
| BUSINESS TAX | 14869 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| OTHER CURRENT SERVICE CHARGES | 13245 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| CONSTRUCTION SERVICES | 10417 | U | U | U | exclude; insufficient specific purpose for U fields |
| Parts & Materials | 9758 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| FIRST AID & AMBULANCE CHARGES | 8605 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| ENGR INSPECTION & OTHER CHARGES | 8197 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| ACCOUNTS PAYABLE | 8182 | U | U | U | exclude; insufficient specific purpose for U fields |
| ACCRUED WAGES& RELATED LIA PAY | 7839 | U | U | U | exclude; insufficient specific purpose for U fields |
| SP BLDG & SAFETY SERVICES | 7485 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| DEPOSITS PAYABLE | 6254 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| PROFESSIONAL & SPECIALIZED SERVICES | 5580 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |
| Equipment Rental - Maintenance | 5052 | U | 20a | 9270 | equipment-rent; insufficient specific purpose for U fields |
| RECREATION & PARKS REVENUES | 3622 | U | U | U | ambiguous-default; insufficient specific purpose for U fields |

## Open decisions

- Opus must audit map noise, broad expense labels, and tax-line semantics before freezing.
- CRA line list awaits publisher-source verification after timeout.
- Toronto NSI aggregate requires explicit permission to process vendor strings without exposing them.
- No business purpose or tax eligibility is inferred from merchant industry alone; broad MCC retail labels usually remain U in tax maps.
