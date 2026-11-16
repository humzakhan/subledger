# S2b map label audit (open categorizer line)

Date: 2026-11-16. Auditor: Claude (label auditor, read-only review). Inputs: `reports/opencat/s2b-audit-sample.csv` (300 rows), `experiments/opencat/map/{delaware,dc,ct,la}-v1.yaml`, `experiments/opencat/taxonomy/*-counts.json`, `experiments/opencat/map/{build,author}.py`. No map or taxonomy YAML was edited; nothing was committed; no model or GPU work ran. Toronto rows were not audited (sealed test source); the Toronto map was read only for a count-level rule-logic check (no labels reproduced here).

Label meaning used throughout: *a business categorizing this vendor payment would pick this category*. `U` is correct only when the native label honestly spans several target categories, or is not a vendor expense (payroll, transfers, debt, grants, capital, taxes, revenue).

Per-row verdicts: `reports/opencat/s2b-audit-verdicts.csv` (columns: verdict and corrected code per taxonomy, `error_class` = `rule` | `row_noise`, confidence, pass-1/pass-2 flags, note).

## 1. Error rates (stratified review sample — NOT an unbiased estimate)

The sample is stratified by source and by audit target (≈25 rows per source × taxonomy target) and deliberately over-draws ambiguous-default (U) labels and specific rule strata. Rates below describe this review sample only; they are not population error rates and must not be quoted as map accuracy. Each row was judged on all three taxonomies, so each cell has 72–78 judgements; the "targeted" column restricts to rows drawn for that taxonomy.

"Mapped-side" = rows currently given a code that should be another code or U (precision errors). "U-side" = rows currently U that should map (coverage misses).

| Source | Taxonomy | n | non-ok | rate | targeted rows | mapped-side err | U-side should_map | wrong / should_be_U / should_map | rule / row-noise |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| Delaware | guide23 | 74 | 3 | 4% | 0/25 | 2/55 | 1/19 | 2 / 0 / 1 | 0 / 3 |
| Delaware | schedc | 74 | 18 | 24% | 6/25 | 7/47 | 11/27 | 4 / 3 / 11 | 15 / 3 |
| Delaware | t2125 | 74 | 18 | 24% | 3/24 | 7/47 | 11/27 | 4 / 3 / 11 | 15 / 3 |
| DC | guide23 | 76 | 1 | 1% | 0/26 | 1/58 | 0/18 | 0 / 1 / 0 | 0 / 1 |
| DC | schedc | 76 | 21 | 28% | 5/25 | 5/53 | 16/23 | 1 / 4 / 16 | 20 / 1 |
| DC | t2125 | 76 | 21 | 28% | 4/25 | 5/53 | 16/23 | 1 / 4 / 16 | 20 / 1 |
| CT | guide23 | 78 | 15 | 19% | 5/26 | 13/57 | 2/21 | 6 / 7 / 2 | 15 / 0 |
| CT | schedc | 78 | 16 | 21% | 5/26 | 9/66 | 7/12 | 7 / 2 / 7 | 16 / 0 |
| CT | t2125 | 78 | 19 | 24% | 8/26 | 12/66 | 7/12 | 10 / 2 / 7 | 19 / 0 |
| LA | guide23 | 72 | 26 | 36% | 9/24 | 23/59 | 3/13 | 1 / 22 / 3 | 22 / 4 |
| LA | schedc | 72 | 12 | 17% | 3/24 | 7/63 | 5/9 | 5 / 2 / 5 | 8 / 4 |
| LA | t2125 | 72 | 13 | 18% | 6/24 | 8/63 | 5/9 | 6 / 2 / 5 | 9 / 4 |

Reading the table: almost every schedc/t2125 miss on Delaware/DC is a *should_map* on a conservative `U` default; the mapped side there is clean apart from postage, the computers MCC and row noise. CT mixes real wrong maps (watercraft, telephone repair, employee medical insurance, vehicle insurance/lease, postage) with conservative U defaults. LA guide23 errors are almost entirely the draft putting maintenance and advertising labels under Professional services, contradicting the frozen public-map-1 convention (repairs/advertising = U). Row noise (vendor contradicts the native label) is 8 rows of 300; it is not rule-fixable and is listed only so it is not mistaken for a rule defect.

## 2. Single-annotator double pass

One annotator (this auditor), two passes. Pass 1 went in file order; pass 2 re-judged all 300 rows in reverse order without consulting pass-1 verdicts, then the two were reconciled. This is a single-annotator double pass, not inter-annotator agreement.

- Disagreements: **9 cells (row × taxonomy) in 4 rows** out of 900 cells / 300 rows. (Line numbers below count the CSV header as line 1; `row_index` in the verdicts CSV = line − 1.)
- CSV line 82 (DE, charter-trolley vendor under *Professional Services NEC*): pass 1 ok; pass 2 flagged all three as row noise. Reconciled to pass 2 (guide23 Transportation; schedc/t2125 U), medium.
- Line 125 (DC, *EXTENDED STAY* brand MCC, schedc/t2125 U): pass 1 missed it; pass 2 flagged should_map 24a/9200, consistent with the other hotel-brand rows pass 1 did flag. Reconciled to pass 2.
- Line 253 (LA, *Equipment Rental - Leased Vehicles*, t2125 9270): pass 1 ok; pass 2 applied the vehicle-lease rule (9281). Reconciled to pass 2 at rule level; the vendor looks like an equipment renter, noted in the CSV.
- Line 167 (LA, telecom-equipment distributor under *Telephone Service*): pass 2 flagged as row noise; reconciled back to ok (the vendor can plausibly bill phone service). Recorded in `pass2_flags` only.

## 3. Systematic problems found

1. **CT `electric` regex over-match (wrong maps, high).** `author.py` rule `electric` is `^(…|WATER|SEWER|TELEPHONE|…|UTILIT)` with no word boundary, so it captured *Watercraft …* (repairs, accessories, fuel), *Waterfowl Management Areas* and *Telephone Repair & Maintenance* in CT and *SEWER SERVICE REVENUES* / *UTILITY USERS TAXES* (revenue/tax accounts) in LA as Utilities/25/9220. Fix at source: add `\b` after each prefix and exclude `REVENUE|TAX|REPAIR`. A count-only check of the Toronto map found 0 entries hit by this prefix bug.
2. **Employee benefits mapped to insurance (wrong, high).** The `insurance` regex excludes HEALTH but not MEDICAL/GROUP LIFE, so CT *Medical Insurance* (1,604 rows) and *Group Life Insurance* went to Sch C 15 / T2125 8690, which the taxonomy notes exclude. Toronto count check: 0 hits.
3. **Non-vehicle fuel as vehicle fuel.** `^DIESEL` captured CT *Diesel-Generator* → 9/9281; should be 22/9224 like LA Equipment Fuels.
4. **Postage filed as freight.** The `freight` rule includes POSTAGE/POSTAL SERVICE → 27b/9275 in all four sources; postage is Sch C 18 office expense and CRA office expenses. Courier/freight labels stay 27b/9275.
5. **Vehicle costs left as other/insurance.** CT *Insurance-Automobile* (15/8690 → 9/9281) and vehicle leases (T2125 9270 → 9281).
6. **Computers MCC treated as software.** DE/DC *Computers Computer Peripheral Equipment Software* (7,337 rows) is mostly hardware resellers in the sample; expense vs depreciation is unknown → tax fields U (guide23 unchanged).
7. **guide23 inconsistency in the CT/LA drafts.** Repairs/maintenance and advertising labels got guide23 *Professional services*; frozen public-map-1 (DE/DC) maps those to U. CT *Motor Vehicle Repairs* is Shopping & retail (should be Transportation), CT *Medical Supplies* Shopping & retail (Health & pharmacy, medium).
8. **Over-conservative U defaults (largest volume).** DE/DC tax fields leave telecom, cable, auto parts/service, parking/tolls, fuel dispensers, hotel/airline/car-rental brand MCCs, consulting, schools, industrial/hardware/home-supply stores, memberships, pest control and copying at U even though guide23 already places them. CT leaves motor-vehicle fuel, attorney fees, waste, cleaning/lab supplies, premises maintenance, consulting, security, rent, internet/TV, heating oil/propane, subscriptions, printing, training and catering at U. LA leaves PROFESSIONAL & SPECIALIZED SERVICES, environmental/IS consulting, coded maintenance variants, travel, gas service, operating supplies, promotion, training and memberships at U.
9. **LA coverage ceiling is structural, not a rule problem.** *SUPPLIES & OTHER SERVICES* is 72.55% of LA rows; the native label is uninformative and `build.py` ignores `native_label_2`. Label-level edits move LA tax coverage only ~1 point (see §6).

Checked and correct (kept U / exclude): payroll, accrued leave, pensions, transfers, debt service, grants/pass-through grants/aid, contributions to other agencies, capital/CIP and capitalized items, taxes paid, deposits payable, revenue/fee accounts, CT *Collection Agency Services*, *Conservator Services*, *Food And Beverages*, *Drugs & Pharmaceuticals*, *Clothing & Footwear*, *Medical Services*, *Board & Care*; LA *RENTALS AND LEASES*, *OTHER OUTSIDE SERVICES*, *HEALTH CARE PLAN*, *WORKERS' COMP*, *PERSONNEL SERVICES*, *Parts & Materials* (CIP); DE/DC general-merchandise, grocery, discount, clothing, book, pet and charitable MCCs.

## 4. Rule edits (326 entry edits)

Entry edits by map file: `delaware-v1.yaml` 39, `dc-v1.yaml` 120, `ct-v1.yaml` 93, `la-v1.yaml` 74. Delaware/DC edits change **schedc/t2125 (and rule_id) only**; guide23 and `guide_rule_id: public-map-1` stay frozen. Codes keep the existing format (numeric codes quoted, `24a`/`20a`/`20b`/`27b` bare). New `rule_id` values proposed: `vehicle-insurance`, `employee-benefit`, `membership`, `training`, `rent`, `licenses`, `other-expense` (provenance only; `build.py` copies rule_id through).

Summary (grouped; each group applies the same from → to to every listed label). Rows = native-label row count from `*-counts.json`.

| # | Source | Map file | Native labels | Rows | guide23 from → to | schedc from → to | t2125 from → to | Conf | Reason |
|---:|---|---|---|---:|---|---|---|---|---|
| 1 | Delaware | `delaware-v1.yaml` | Telecom Incl Prepaid-Recurring Phone Svcs | 14,133 | Utilities & telecom (keep) | U → 25 | U → 9220 | high | telephone service is a utility (Sch C 25 / T2125 9220) |
| 2 | DC | `dc-v1.yaml` | TELECOM INCL PREPAID-RECURRING PHONE SVCS | 259 | Utilities & telecom (keep) | U → 25 | U → 9220 | high | telephone service is a utility (Sch C 25 / T2125 9220) |
| 3 | Delaware | `delaware-v1.yaml` | Cable Satellite Other Pay Television Radio Svcs | 4,685 | Utilities & telecom (keep) | U → 25 | U → 9220 | high | cable/internet service is telecom; same line as phone |
| 4 | DC | `dc-v1.yaml` | CABLE SATELLITE OTHER PAY TELEVISION RADIO SVCS | 1,673 | Utilities & telecom (keep) | U → 25 | U → 9220 | high | cable/internet service is telecom; same line as phone |
| 5 | Delaware | `delaware-v1.yaml` | Fuel Dealers-Coal Fuel Oil Liq Petroleum Wood | 483 | Utilities & telecom (keep) | U → 25 | U → 9220 | medium | heating fuel delivered to premises; matches CT Oil #2/Propane edit |
| 6 | DC | `dc-v1.yaml` | FUEL DEALERS-COAL FUEL OIL LIQ PETROLEUM WOOD | 5 | Utilities & telecom (keep) | U → 25 | U → 9220 | medium | heating fuel delivered to premises; matches CT Oil #2/Propane edit |
| 7 | Delaware | `delaware-v1.yaml` | Automotive Parts Accessories Stores | 8,618 | Shopping & retail (keep) | U → 9 | U → 9281 | high | vehicle parts are vehicle expense; matches CT Motor Veh Parts |
| 8 | DC | `dc-v1.yaml` | AUTOMOTIVE PARTS ACCESSORIES STORES | 423 | Shopping & retail (keep) | U → 9 | U → 9281 | high | vehicle parts are vehicle expense; matches CT Motor Veh Parts |
| 9 | Delaware | `delaware-v1.yaml` | Automotive Service Shops; Car Washes; Towing Services; Tire Retreading And Repair Shops | 5,183 | Transportation (keep) | U → 9 | U → 9281 | high | vehicle repair/upkeep; matches existing Automotive Body Repair Shops 9/9281 |
| 10 | DC | `dc-v1.yaml` | AUTOMOTIVE SERVICE SHOPS; CAR WASHES; TOWING SERVICES; TIRE RETREADING AND REPAIR SHOPS | 95 | Transportation (keep) | U → 9 | U → 9281 | high | vehicle repair/upkeep; matches existing Automotive Body Repair Shops 9/9281 |
| 11 | Delaware | `delaware-v1.yaml` | Fuel Dispenser Automated | 2,210 | Fuel (keep) | U → 9 | U → 9281 | high | pay-at-pump fuel / EV charging; matches Service Stations 9/9281 |
| 12 | DC | `dc-v1.yaml` | FUEL DISPENSER AUTOMATED; Electric Vehicle Charging to PaymentNet | 43 | Fuel (keep) | U → 9 | U → 9281 | high | pay-at-pump fuel / EV charging; matches Service Stations 9/9281 |
| 13 | Delaware | `delaware-v1.yaml` | Automobile Parking Lots And Garages; Bridge And Road Fees Tolls | 9,004 | Transportation (keep) | U → 9 | U → 9281 | medium | business parking/tolls: Sch C car & truck; T2125 Chart A adds business parking to line 9281 (verify) |
| 14 | DC | `dc-v1.yaml` | AUTOMOBILE PARKING LOTS AND GARAGES; BRIDGE AND ROAD FEES TOLLS | 234 | Transportation (keep) | U → 9 | U → 9281 | medium | business parking/tolls: Sch C car & truck; T2125 Chart A adds business parking to line 9281 (verify) |
| 15 | Delaware | `delaware-v1.yaml` | Car Rental | 1,035 | Travel (keep) | U → 24a | U → 9200 | high | hotel/airline/car-rental brand and travel-agency MCCs already guide23 Travel; same as Lodging/Airline 24a/9200 |
| 16 | DC | `dc-v1.yaml` | 77 DC brand/agency travel MCC labels already guide23 Travel (all except *Autograph* and *TIMESHARES*; full list in YAML below) | 5,986 | Travel (keep) | U → 24a | U → 9200 | high | hotel/airline/car-rental brand and travel-agency MCCs already guide23 Travel; same as Lodging/Airline 24a/9200 |
| 17 | DC | `dc-v1.yaml` | PASSENGER RAILWAYS; LIMOUSINES AND TAXICABS; TRANSPRTN-SUBRBN + LOCAL COMTR PSNGR INCL FERRIES; BUS LINES | 2,569 | Transportation (keep) | U → 24a | U → 9200 | medium | passenger transport; DE Travel (Uber) already 24a/9200 |
| 18 | Delaware | `delaware-v1.yaml` | Consulting Management And Public Relations Svcs; Architectural Engineering And Surveying Services; Testing Laboratories Non-Medical; Tax Preparation Service; Stenographic And Secretarial Support Services | 1,223 | Professional services (keep) | U → 17 | U → 8860 | high | professional services; guide23 already Professional services |
| 19 | DC | `dc-v1.yaml` | CONSULTING MANAGEMENT AND PUBLIC RELATIONS SVCS; ARCHITECTURAL ENGINEERING AND SURVEYING SERVICES; TESTING LABORATORIES (NON-MEDICAL); TAX PREPARATION SERVICE; STENOGRAPHIC AND SECRETARIAL SUPPORT SERVICES | 1,322 | Professional services (keep) | U → 17 | U → 8860 | high | professional services; guide23 already Professional services |
| 20 | Delaware | `delaware-v1.yaml` | Detectve-Protectve Agncy Security Srvs Armor Cars | 491 | Professional services (keep) | U → 27b | U → 9270 | medium | security service: other expense, not legal/professional |
| 21 | DC | `dc-v1.yaml` | DETECTVE-PROTECTVE AGNCY SECURITY SRVS ARMOR CARS | 144 | Professional services (keep) | U → 27b | U → 9270 | medium | security service: other expense, not legal/professional |
| 22 | Delaware | `delaware-v1.yaml` | Quick Copy Reproduction And Blueprinting Services | 195 | Professional services (keep) | U → 18 | U → 8810 | high | copying/printing is office expense |
| 23 | DC | `dc-v1.yaml` | QUICK COPY REPRODUCTION AND BLUEPRINTING SERVICES | 412 | Professional services (keep) | U → 18 | U → 8810 | high | copying/printing is office expense |
| 24 | Delaware | `delaware-v1.yaml` | Exterminating And Disinfecting Services | 1,442 | U (keep) | U → 21 | U → 8960 | high | pest control = premises maintenance; matches janitorial 21/8960 |
| 25 | DC | `dc-v1.yaml` | EXTERMINATING AND DISINFECTING SERVICES | 54 | U (keep) | U → 21 | U → 8960 | high | pest control = premises maintenance; matches janitorial 21/8960 |
| 26 | Delaware | `delaware-v1.yaml` | Comp Programing Data Prcsng Intgrtd Sys Dsgn Srvs; Computer Network-Information Services; Information Retrieval Services; Applications - Excludes Games | 3,245 | Subscriptions & software (keep) | U → 27b | U → 9270 | medium | software/data services; same as Computer Software Stores 27b/9270 |
| 27 | DC | `dc-v1.yaml` | COMP PROGRAMING DATA PRCSNG INTGRTD SYS DSGN SRVS; COMPUTER NETWORK-INFORMATION SERVICES; INFORMATION RETRIEVAL SERVICES; Applications - Excludes Games | 1,831 | Subscriptions & software (keep) | U → 27b | U → 9270 | medium | software/data services; same as Computer Software Stores 27b/9270 |
| 28 | Delaware | `delaware-v1.yaml` | Organizations Membership-Not Elsewhere Classified | 6,929 | U (keep) | U → 27b | U → 8760 | medium | dues: Sch C other; T2125 8760 includes memberships |
| 29 | DC | `dc-v1.yaml` | ORGANIZATIONS MEMBERSHIP-NOT ELSEWHERE CLASSIFIED | 3,583 | U (keep) | U → 27b | U → 8760 | medium | dues: Sch C other; T2125 8760 includes memberships |
| 30 | Delaware | `delaware-v1.yaml` | Schools Educational Svc-Not Elsewhere Classified; Colleges Univ Pro Schools Junior Colleges; Schools Trade And Vocational; Schools Business And Secretarial; Schools Correspondence | 11,820 | Education (keep) | U → 27b | U → 9270 | medium | business-paid training/courses = other expense; elementary/secondary stays U |
| 31 | DC | `dc-v1.yaml` | SCHOOLS + EDUCATIONAL SVC-NOT ELSEWHERE CLASSIFIED; COLLEGES UNIV PRO SCHOOLS JUNIOR COLLEGES; SCHOOLS TRADE AND VOCATIONAL; SCHOOLS BUSINESS AND SECRETARIAL; SCHOOLS CORRESPONDENCE | 3,685 | Education (keep) | U → 27b | U → 9270 | medium | business-paid training/courses = other expense; elementary/secondary stays U |
| 32 | Delaware | `delaware-v1.yaml` | Bar Lounge Disco Nightclub Tavern-Alcoholic Drinks | 2,834 | Entertainment (keep) | U → 24b | U → 8523 | medium | business drinks are meals & entertainment |
| 33 | DC | `dc-v1.yaml` | BAR LOUNGE DISCO NIGHTCLUB TAVERN-ALCOHOLIC DRINKS | 17 | Entertainment (keep) | U → 24b | U → 8523 | medium | business drinks are meals & entertainment |
| 34 | Delaware | `delaware-v1.yaml` | Dental-Lab-Med-Ophthalmic Hosp Equip Supplies | 2,521 | Health & pharmacy (keep) | U → 22 | U → 9270 | medium | lab/medical consumables; matches CT Medical Supplies 22/9270 |
| 35 | DC | `dc-v1.yaml` | DENTAL-LAB-MED-OPHTHALMIC HOSP EQUIP + SUPPLIES | 732 | Health & pharmacy (keep) | U → 22 | U → 9270 | medium | lab/medical consumables; matches CT Medical Supplies 22/9270 |
| 36 | Delaware | `delaware-v1.yaml` | Industrial Supplies Not Elsewhere Classified; Hardware Stores; Home Supply Warehouse Stores; Plumbing And Heating Equipment; Electrical Parts And Equipment | 52,360 | Shopping & retail (keep) | U → 22 | U → 9270 | medium | shop/maintenance supplies; matches CT Premises Repair/Maint Supplies 22/9270 |
| 37 | DC | `dc-v1.yaml` | INDUSTRIAL SUPPLIES NOT ELSEWHERE CLASSIFIED; HARDWARE STORES; HOME SUPPLY WAREHOUSE STORES; PLUMBING AND HEATING EQUIPMENT; ELECTRICAL PARTS AND EQUIPMENT | 4,575 | Shopping & retail (keep) | U → 22 | U → 9270 | medium | shop/maintenance supplies; matches CT Premises Repair/Maint Supplies 22/9270 |
| 38 | Delaware | `delaware-v1.yaml` | Computers Computer Peripheral Equipment Software | 6,151 | Shopping & retail (keep) | 27b → U | 9270 → U | high | mostly hardware (sample: Dell/CDW/resellers): expense vs depreciation unknown, not software |
| 39 | DC | `dc-v1.yaml` | COMPUTERS COMPUTER PERIPHERAL EQUIPMENT SOFTWARE | 1,186 | Shopping & retail (keep) | 27b → U | 9270 → U | high | mostly hardware (sample: Dell/CDW/resellers): expense vs depreciation unknown, not software |
| 40 | Delaware | `delaware-v1.yaml` | Postal Services-Government Only | 3,661 | U (keep) | 27b → 18 | 9275 → 8810 | high | postage is Sch C line 18 / CRA office expenses, not freight |
| 41 | DC | `dc-v1.yaml` | POSTAL SERVICES-GOVERNMENT ONLY | 364 | U (keep) | 27b → 18 | 9275 → 8810 | high | postage is Sch C line 18 / CRA office expenses, not freight |
| 42 | CT | `ct-v1.yaml` | Watercraft Parts-Repair & Mant; Watercraft Repairs; Watercraft Maintenance | 787 | Utilities & telecom → U | 25 → 21 | 9220 → 8960 | high | watercraft rows caught by the electric/water utility rule |
| 43 | CT | `ct-v1.yaml` | Watercraft Accessories | 167 | Utilities & telecom → Shopping & retail | 25 → 22 | 9220 → 9270 | high | watercraft rows caught by the electric/water utility rule |
| 44 | CT | `ct-v1.yaml` | Watercraft Fuel- Diesel; Watercraft Fuel-Gasoline | 336 | Utilities & telecom → Fuel | 25 → 22 | 9220 → 9224 | high | watercraft rows caught by the electric/water utility rule; boat fuel is non-motor-vehicle fuel |
| 45 | CT | `ct-v1.yaml` | Waterfowl Management Areas | 1 | Utilities & telecom → U | 25 → U | 9220 → U | high | watercraft rows caught by the electric/water utility rule |
| 46 | CT | `ct-v1.yaml` | Telephone Repair & Maintenance | 1,911 | Utilities & telecom → U | 25 → 21 | 9220 → 8960 | high | repair service, not telecom service |
| 47 | CT | `ct-v1.yaml` | Diesel-Generator | 541 | Fuel (keep) | 9 → 22 | 9281 → 9224 | high | generator fuel is not motor-vehicle fuel; matches LA Equipment Fuels |
| 48 | CT | `ct-v1.yaml` | Medical Insurance; Group Life Insurance | 1,605 | Insurance (keep) | 15 → U | 8690 → U | high | employee health/life plans are benefits/payroll, excluded from Sch C 15 and T2125 8690 per taxonomy note |
| 49 | CT | `ct-v1.yaml` | Insurance-Automobile | 235 | Insurance (keep) | 15 → 9 | 8690 → 9281 | medium | vehicle insurance is a car/motor-vehicle expense on both forms |
| 50 | CT | `ct-v1.yaml` | ST-Motor Vehicle Lease/Rental; LT-Motor Vehicle Lease/Rental | 19,758 | U (keep) | 20a (keep) | 9270 → 9281 | high | T2125: vehicle leasing costs are motor vehicle expenses |
| 51 | CT | `ct-v1.yaml` | Regular Postage | 5,865 | U (keep) | 27b → 18 | 9275 → 8810 | high | postage is office expense |
| 52 | CT | `ct-v1.yaml` | Express Postage | 3,646 | U (keep) | 27b → 18 | 9275 (keep) | medium | Sch C 18 includes postage; T2125 keeps delivery/freight for express |
| 53 | CT | `ct-v1.yaml` | Mail Process Srvcs-No Postage | 1,726 | U (keep) | 27b → 18 | 9275 → 8810 | medium | mail handling service is office expense |
| 54 | CT | `ct-v1.yaml` | Premises Repair/Maint Services | 36,823 | Professional services → U | 21 (keep) | 8960 (keep) | high | guide23 consistency: public-map-1 maps repair/maintenance to U, not Professional services |
| 55 | CT | `ct-v1.yaml` | Advertising and Marketing | 5,160 | Professional services → U | 8 (keep) | 8521 (keep) | high | guide23 consistency: public-map-1 maps advertising to U |
| 56 | CT | `ct-v1.yaml` | Motor Vehicle Repairs | 8,941 | Shopping & retail → Transportation | 9 (keep) | 9281 (keep) | high | guide23: vehicle repair is Transportation (DE Automotive Body Repair = Transportation) |
| 57 | CT | `ct-v1.yaml` | Medical Supplies | 40,489 | Shopping & retail → Health & pharmacy | 22 (keep) | 9270 (keep) | medium | guide23: DE/DC medical supply MCC is Health & pharmacy |
| 58 | CT | `ct-v1.yaml` | Motor Vehicle Fuel - Gasoline; Motor Vehicle Fuel - Diesel; Motor Vehicle Fuel - Unleaded; Motor Vehicle Fuel - Ethanol B; Motor Vehicle Fuel - Propane; Motor Vehicle Fuel -Bio Diesel; Motor Vehicle Fuel - Natural G | 24,282 | U → Fuel | U → 9 | U → 9281 | high | label states motor-vehicle fuel |
| 59 | CT | `ct-v1.yaml` | Attorney Fees; Court Appointed Attorneys; Contract Attorneys; Attorney Referees; Juvenile Standby Attorneys; Guardian Ad Litem | 40,904 | U → Professional services | U → 17 | U → 8860 | high | legal fees |
| 60 | CT | `ct-v1.yaml` | Premises Waste/Trash Services; Hazardous Waste Disposal Srvcs | 26,574 | U → Utilities & telecom | U → 25 | U → 9220 | high | trash/waste service is a utility |
| 61 | CT | `ct-v1.yaml` | Premises Cleaning Supplies; Laboratory Supplies; Laundry & Cleaning Supplies; Maint Supplies-Non Premises; Electrical Supplies; Personal Hygiene Supplies; Kitchen & Dining Supplies; Educational Supplies; Premises Snow/Ice Remvl Supply | 80,565 | U → Shopping & retail | U → 22 | U → 9270 | high | consumable supplies; matches Premises Repair/Maint Supplies |
| 62 | CT | `ct-v1.yaml` | Printing Supplies | 1,997 | U → Shopping & retail | U → 18 | U → 8811 | high | printer consumables = office supplies/stationery |
| 63 | CT | `ct-v1.yaml` | Premises Pest Control; Pest Control-Non-State Premise; Premises Cleaning Services; Premises Grounds Maintenance; Premises Snow/Ice Remvl Servcs; Premises Fire Protection; Premises Alarm Systems; Other Equip Mnt/Rep-Contract; Other Eqip Mnt/Rp-Non Contract; Off Equip Mnt/Rep-Contractual; Off Equip Mnt/Rep-Non-Contract; IT Hardware Maint & Support; Replacement Parts for Off Road | 86,023 | U (keep) | U → 21 | U → 8960 | high | premises/equipment maintenance and repair |
| 64 | CT | `ct-v1.yaml` | Motor Vehicle Maintenance | 2,632 | U → Transportation | U → 9 | U → 9281 | high | vehicle maintenance |
| 65 | CT | `ct-v1.yaml` | Management Consultant Services; Environmental Consulting Servi; Laboratory Services & Testing; Investigation Services; Court Reporting Services; Testing & Analysis Of Material | 33,791 | U → Professional services | U → 17 | U → 8860 | high | professional services |
| 66 | CT | `ct-v1.yaml` | Premises Security Guards; Premises Security Services; Security Srvc-Non-State Premis; Records Destruction Services; Laundry Services | 51,362 | U (keep) | U → 27b | U → 9270 | medium | business services with no dedicated line |
| 67 | CT | `ct-v1.yaml` | LT-Premises Lease/Rent Expense; ST-Premises Lease/Rent Expense | 7,106 | U → Housing | U → 20b | U → 8910 | high | premises rent: Sch C 20b / T2125 8910 (guide23 Housing medium) |
| 68 | CT | `ct-v1.yaml` | ST-Equip Lease/Rental-Other; LT-Equip Lease/Rental-Other; Leasing Of Personal Property | 23,170 | U (keep) | U → 20a | U → 9270 | medium | equipment rental; matches Office Equip Lease/Rental 20a/9270 |
| 69 | CT | `ct-v1.yaml` | ST-Maint.Truck Lease/Rental | 1,829 | U (keep) | U → 20a | U → 9281 | medium | truck lease: vehicle rent |
| 70 | CT | `ct-v1.yaml` | Internet Services; Television/Cable Services; Oil #2; Propane | 22,658 | U → Utilities & telecom | U → 25 | U → 9220 | high | telecom / heating fuel utilities |
| 71 | CT | `ct-v1.yaml` | Subscriptions; Online Information Services; IT Data Services | 15,542 | U → Subscriptions & software | U → 27b | U → 9270 | medium | subscriptions/data services; matches software 27b/9270 |
| 72 | CT | `ct-v1.yaml` | Membership Dues | 3,167 | U (keep) | U → 27b | U → 8760 | high | T2125 8760 includes memberships |
| 73 | CT | `ct-v1.yaml` | Printing & Binding; Photocopying | 9,429 | U (keep) | U → 18 | U → 8810 | high | printing/copying is office expense |
| 74 | CT | `ct-v1.yaml` | Educ & Training For Employees | 5,969 | U → Education | U → 27b | U → 9270 | high | employee training |
| 75 | CT | `ct-v1.yaml` | Delivery Services | 4,422 | U (keep) | U → 27b | U → 9275 | high | delivery service; matches Freight & Cartage |
| 76 | CT | `ct-v1.yaml` | Catering Services | 2,368 | U → Dining & coffee | U → 24b | U → 8523 | high | catering = meals; matches DE/DC Caterers |
| 77 | CT | `ct-v1.yaml` | Promotional Supplies | 2,602 | U (keep) | U → 8 | U → 8521 | high | promotional items are advertising |
| 78 | CT | `ct-v1.yaml` | Fees And Permits; Licenses | 15,965 | U → Government & taxes | U → 23 | U → 8760 | medium | permits/licences: Sch C 23 taxes & licenses / T2125 8760 |
| 79 | LA | `la-v1.yaml` | SEWER SERVICE REVENUES; UTILITY USERS TAXES | 282 | Utilities & telecom → U | 25 → U | 9220 → U | high | revenue/refund or internal tax account, not a vendor expense |
| 80 | LA | `la-v1.yaml` | ACCOMMODATION WORK | 4 | Travel → U | 24a → U | 9200 → U | medium | not lodging (work accommodation); unclear |
| 81 | LA | `la-v1.yaml` | POSTAL SERVICES | 99 | U (keep) | 27b → 18 | 9275 → 8810 | high | postage is office expense |
| 82 | LA | `la-v1.yaml` | ADVERTISING; Advertising; 52010 ADVERTISING; SPONSORSHIPS AND ADVERTISING | 896 | Professional services → U | 8 (keep) | 8521 (keep) | high | guide23 consistency with public-map-1 (advertising = U) |
| 83 | LA | `la-v1.yaml` | Maintenance Services - Buildings; Maintenance Services - Dredging; Maintenance Services - Equipment; Maintenance Services - Grounds; Maintenance Services - Open Facilities & Land; Maintenance Services - Streets, Bridges & Railroads; Maintenance Services - Wharves; OPERATION AND MAINTENANCE SERVICES; Computer Maintenance Services - Hardware | 6,834 | Professional services → U | 21 (keep) | 8960 (keep) | high | guide23 consistency with public-map-1 (repairs = U) |
| 84 | LA | `la-v1.yaml` | 54010 MAINT. SVCS. - BLDG; 54020 MAINT. SVCS.-GRNDS; 54025 MAINT SVCS- FAC&LAND; 54030 MAINT. SVCS.- EQUIP; 54040 MAINT. SVCS-WHARVES; 54050 MAINT SVCS BRDGS/RR; 54060 MAINT. SVCS-MAINT DREDG; MAINT. SVC. - BUILDING; MAINT. SVC. - EQUIPMENT; COMPUTER MAINT. SVC. - HARDWARE; OFFICE EQUIPMENT MAINT. SVC. | 2,155 | U (keep) | U → 21 | U → 8960 | high | coded variants of mapped maintenance labels |
| 85 | LA | `la-v1.yaml` | 54110 COMP MTCSVC SFTWARE; SUBSCRIPTIONS; Subscriptions | 371 | U → Subscriptions & software | U → 27b | U → 9270 | high | variant of mapped software maintenance / subscriptions |
| 86 | LA | `la-v1.yaml` | 59010 EQUIP RENTAL - MAINT. | 605 | U (keep) | U → 20a | U → 9270 | high | coded variant of Equipment Rental - Maintenance |
| 87 | LA | `la-v1.yaml` | 59020 EQUIP RENTAL LEASED VEH; MAINT. EQUIP. RENTAL - LEASED VEHICLES | 106 | U (keep) | U → 20a | U → 9281 | medium | leased vehicles: T2125 motor vehicle |
| 88 | LA | `la-v1.yaml` | Equipment Rental - Leased Vehicles | 32 | U (keep) | 20a (keep) | 9270 → 9281 | medium | leased vehicles: T2125 motor vehicle |
| 89 | LA | `la-v1.yaml` | PROFESSIONAL & SPECIALIZED SERVICES; Environment Assessment Services; 54260 ENVIRON ASSESSMNT SVC; 54290 MISC. PROFESSIONAL SVC; Information Systems Consulting Services; INFORMATION SYSTEM CONSULTING SERVICES; 54310 INFO. SYS. CONSULTG SVC; Architectural/Engineering Design Support; 54220 ARCH/ENG DESIGN SUPT | 12,038 | U → Professional services | U → 17 | U → 8860 | high | professional/consulting services; matches PROFESSIONAL SERVICES |
| 90 | LA | `la-v1.yaml` | Domestic Travel; DOMESTIC TRAVELS; Foreign Travel; Domestic Travel & Expense - Transportation; Ground Travel; Local Travel; 53200 LOCAL TRAVEL & EXP; ESA - Law Enforcement Travel and Per Diem | 1,167 | U → Travel | U → 24a | U → 9200 | high | travel; matches TRAVEL |
| 91 | LA | `la-v1.yaml` | GAS SERVICE; Waste Collection Services | 305 | U → Utilities & telecom | U → 25 | U → 9220 | high | utilities |
| 92 | LA | `la-v1.yaml` | OPERATING MATERIALS & SUPPLIES; Operational Materials & Supplies; Physical Safety Supplies | 1,770 | U → Shopping & retail | U → 22 | U → 9270 | high | operating supplies |
| 93 | LA | `la-v1.yaml` | PRINTING SUPPLIES; Printing Supplies | 158 | U → Shopping & retail | U → 18 | U → 8811 | high | printer consumables |
| 94 | LA | `la-v1.yaml` | BUSINESS PROMOTIONAL; Business Promotional; GOVERNMENT/COMMUNITY PROMOTIONAL; Government/Community Promotional; ORGANIZATION & EVENT SPONSORSHIP; Organization & Event Sponsorship | 1,462 | U (keep) | U → 8 | U → 8521 | medium | promotion/sponsorship = advertising |
| 95 | LA | `la-v1.yaml` | 51720 TRAINING FEES & MTRLS; TRAINING FEES & MATERIALS; Training Fees & Materials | 486 | U → Education | U → 27b | U → 9270 | high | training |
| 96 | LA | `la-v1.yaml` | 59210 MEMBERSHIPS; MEMBERSHIPS; Memberships | 167 | U (keep) | U → 27b | U → 8760 | high | memberships |
| 97 | LA | `la-v1.yaml` | 54286 PORT SECURITY SERVICES; Port Security Services | 108 | U (keep) | U → 27b | U → 9270 | medium | security service |
| 98 | LA | `la-v1.yaml` | FUEL FOR GENERATION | 360 | U → Fuel | U → 22 | U → 9224 | medium | generation fuel; matches Equipment Fuels |

### Exact YAML (replace each listed entry under `entries:`)

Each block shows the full entry after the edit, in the existing map format; the comment above each entry records the current values.

#### `experiments/opencat/map/delaware-v1.yaml`

```yaml
entries:
  # --- telephone service is a utility (Sch C 25 / T2125 9220) (high)
  # was: guide23=Utilities & telecom schedc=U t2125=U rule_id=ambiguous-default
  Telecom Incl Prepaid-Recurring Phone Svcs:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
    guide_rule_id: public-map-1
  # --- cable/internet service is telecom; same line as phone (high)
  # was: guide23=Utilities & telecom schedc=U t2125=U rule_id=ambiguous-default
  Cable Satellite Other Pay Television Radio Svcs:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
    guide_rule_id: public-map-1
  # --- heating fuel delivered to premises; matches CT Oil #2/Propane edit (medium)
  # was: guide23=Utilities & telecom schedc=U t2125=U rule_id=ambiguous-default
  Fuel Dealers-Coal Fuel Oil Liq Petroleum Wood:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
    guide_rule_id: public-map-1
  # --- vehicle parts are vehicle expense; matches CT Motor Veh Parts (high)
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  Automotive Parts Accessories Stores:
    guide23: Shopping & retail
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # --- vehicle repair/upkeep; matches existing Automotive Body Repair Shops 9/9281 (high)
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  Automotive Service Shops:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  Car Washes:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  Towing Services:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  Tire Retreading And Repair Shops:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # --- pay-at-pump fuel / EV charging; matches Service Stations 9/9281 (high)
  # was: guide23=Fuel schedc=U t2125=U rule_id=ambiguous-default
  Fuel Dispenser Automated:
    guide23: Fuel
    schedc: '9'
    t2125: '9281'
    rule_id: fuel
    guide_rule_id: public-map-1
  # --- business parking/tolls: Sch C car & truck; T2125 Chart A adds business parking to line 9281 (verify) (medium)
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  Automobile Parking Lots And Garages:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  Bridge And Road Fees Tolls:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # --- hotel/airline/car-rental brand and travel-agency MCCs already guide23 Travel; same as Lodging/Airline 24a/9200 (high)
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  Car Rental:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # --- professional services; guide23 already Professional services (high)
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  Consulting Management And Public Relations Svcs:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
    guide_rule_id: public-map-1
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  Architectural Engineering And Surveying Services:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
    guide_rule_id: public-map-1
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  Testing Laboratories Non-Medical:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
    guide_rule_id: public-map-1
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  Tax Preparation Service:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
    guide_rule_id: public-map-1
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  Stenographic And Secretarial Support Services:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
    guide_rule_id: public-map-1
  # --- security service: other expense, not legal/professional (medium)
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  Detectve-Protectve Agncy Security Srvs Armor Cars:
    guide23: Professional services
    schedc: 27b
    t2125: '9270'
    rule_id: other-expense
    guide_rule_id: public-map-1
  # --- copying/printing is office expense (high)
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  Quick Copy Reproduction And Blueprinting Services:
    guide23: Professional services
    schedc: '18'
    t2125: '8810'
    rule_id: office
    guide_rule_id: public-map-1
  # --- pest control = premises maintenance; matches janitorial 21/8960 (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Exterminating And Disinfecting Services:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
    guide_rule_id: public-map-1
  # --- software/data services; same as Computer Software Stores 27b/9270 (medium)
  # was: guide23=Subscriptions & software schedc=U t2125=U rule_id=ambiguous-default
  Comp Programing Data Prcsng Intgrtd Sys Dsgn Srvs:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
    guide_rule_id: public-map-1
  # was: guide23=Subscriptions & software schedc=U t2125=U rule_id=ambiguous-default
  Computer Network-Information Services:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
    guide_rule_id: public-map-1
  # was: guide23=Subscriptions & software schedc=U t2125=U rule_id=ambiguous-default
  Information Retrieval Services:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
    guide_rule_id: public-map-1
  # was: guide23=Subscriptions & software schedc=U t2125=U rule_id=ambiguous-default
  Applications - Excludes Games:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
    guide_rule_id: public-map-1
  # --- dues: Sch C other; T2125 8760 includes memberships (medium)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Organizations Membership-Not Elsewhere Classified:
    guide23: U
    schedc: 27b
    t2125: '8760'
    rule_id: membership
    guide_rule_id: public-map-1
  # --- business-paid training/courses = other expense; elementary/secondary stays U (medium)
  # was: guide23=Education schedc=U t2125=U rule_id=ambiguous-default
  Schools Educational Svc-Not Elsewhere Classified:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
    guide_rule_id: public-map-1
  # was: guide23=Education schedc=U t2125=U rule_id=ambiguous-default
  Colleges Univ Pro Schools Junior Colleges:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
    guide_rule_id: public-map-1
  # was: guide23=Education schedc=U t2125=U rule_id=ambiguous-default
  Schools Trade And Vocational:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
    guide_rule_id: public-map-1
  # was: guide23=Education schedc=U t2125=U rule_id=ambiguous-default
  Schools Business And Secretarial:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
    guide_rule_id: public-map-1
  # was: guide23=Education schedc=U t2125=U rule_id=ambiguous-default
  Schools Correspondence:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
    guide_rule_id: public-map-1
  # --- business drinks are meals & entertainment (medium)
  # was: guide23=Entertainment schedc=U t2125=U rule_id=ambiguous-default
  Bar Lounge Disco Nightclub Tavern-Alcoholic Drinks:
    guide23: Entertainment
    schedc: 24b
    t2125: '8523'
    rule_id: meals
    guide_rule_id: public-map-1
  # --- lab/medical consumables; matches CT Medical Supplies 22/9270 (medium)
  # was: guide23=Health & pharmacy schedc=U t2125=U rule_id=ambiguous-default
  Dental-Lab-Med-Ophthalmic Hosp Equip Supplies:
    guide23: Health & pharmacy
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # --- shop/maintenance supplies; matches CT Premises Repair/Maint Supplies 22/9270 (medium)
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  Industrial Supplies Not Elsewhere Classified:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  Hardware Stores:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  Home Supply Warehouse Stores:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  Plumbing And Heating Equipment:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  Electrical Parts And Equipment:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # --- mostly hardware (sample: Dell/CDW/resellers): expense vs depreciation unknown, not software (high)
  # was: guide23=Shopping & retail schedc=27b t2125=9270 rule_id=software
  Computers Computer Peripheral Equipment Software:
    guide23: Shopping & retail
    schedc: U
    t2125: U
    rule_id: ambiguous-default
    guide_rule_id: public-map-1
  # --- postage is Sch C line 18 / CRA office expenses, not freight (high)
  # was: guide23=U schedc=27b t2125=9275 rule_id=freight
  Postal Services-Government Only:
    guide23: U
    schedc: '18'
    t2125: '8810'
    rule_id: office
    guide_rule_id: public-map-1
```

#### `experiments/opencat/map/dc-v1.yaml`

```yaml
entries:
  # --- telephone service is a utility (Sch C 25 / T2125 9220) (high)
  # was: guide23=Utilities & telecom schedc=U t2125=U rule_id=ambiguous-default
  TELECOM INCL PREPAID-RECURRING PHONE SVCS:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
    guide_rule_id: public-map-1
  # --- cable/internet service is telecom; same line as phone (high)
  # was: guide23=Utilities & telecom schedc=U t2125=U rule_id=ambiguous-default
  CABLE SATELLITE OTHER PAY TELEVISION RADIO SVCS:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
    guide_rule_id: public-map-1
  # --- heating fuel delivered to premises; matches CT Oil #2/Propane edit (medium)
  # was: guide23=Utilities & telecom schedc=U t2125=U rule_id=ambiguous-default
  FUEL DEALERS-COAL FUEL OIL LIQ PETROLEUM WOOD:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
    guide_rule_id: public-map-1
  # --- vehicle parts are vehicle expense; matches CT Motor Veh Parts (high)
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  AUTOMOTIVE PARTS ACCESSORIES STORES:
    guide23: Shopping & retail
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # --- vehicle repair/upkeep; matches existing Automotive Body Repair Shops 9/9281 (high)
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  AUTOMOTIVE SERVICE SHOPS:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  CAR WASHES:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  TOWING SERVICES:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  TIRE RETREADING AND REPAIR SHOPS:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # --- pay-at-pump fuel / EV charging; matches Service Stations 9/9281 (high)
  # was: guide23=Fuel schedc=U t2125=U rule_id=ambiguous-default
  FUEL DISPENSER AUTOMATED:
    guide23: Fuel
    schedc: '9'
    t2125: '9281'
    rule_id: fuel
    guide_rule_id: public-map-1
  # was: guide23=Fuel schedc=U t2125=U rule_id=ambiguous-default
  Electric Vehicle Charging to PaymentNet:
    guide23: Fuel
    schedc: '9'
    t2125: '9281'
    rule_id: fuel
    guide_rule_id: public-map-1
  # --- business parking/tolls: Sch C car & truck; T2125 Chart A adds business parking to line 9281 (verify) (medium)
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  AUTOMOBILE PARKING LOTS AND GARAGES:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  BRIDGE AND ROAD FEES TOLLS:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
    guide_rule_id: public-map-1
  # --- hotel/airline/car-rental brand and travel-agency MCCs already guide23 Travel; same as Lodging/Airline 24a/9200 (high)
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  AIR CAN:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  AIR FRANCE:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  AIRPORTS AIRPORT TERMINALS FLYING FIELDS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  ALAMO RENT-A-CAR:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  AUTOMOBILE RENTAL AGENCY-NOT ELSEWHERE CLASSIFIED:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  AVIS RENT A CAR:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  BALLYS HOTEL AND CASINO:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  BELLAGIO HOTEL AND CASINO:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  BUDGET RENT-A-CAR:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  CAESARS HOTEL AND CASINO:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  CANDLEWOOD SUITES:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  COMFORT INNS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  COURTYARD BY MARRIOTT:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  Canopy:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  Cosmopolitan Hotel:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  Country Inn By Carlson:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  DAYS INNS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  DELTA:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  DISNEY RESORTS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  DOUBLETREE:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  DRURY INN:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  ELEMENT:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  EMBASSY SUITES:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  ENTERPRISE RENT-A-CAR:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  EXTENDED STAY:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  FAIRFIELD INN:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  FONTAINEBLEAU RESORT:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  FRONTIER:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  GAYLORD OPRYLAND:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  GAYLORD PALMS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  GENERAL RENT-A-CAR:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  GOLDEN NUGGET:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  GREAT WOLF:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  HERTZ:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  HILTON:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  HILTON GARDEN INN:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  HILTON INTERNATIONAL:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  HOLIDAY INNS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  HOMES2 SUITES BY HILTON:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  HOMEWOOD SUITES:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  HOTEL INDIGO:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  HOWARD JOHNSON:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  HYATT PLACE:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  LAQUINTA INNS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  LUXOR HOTEL AND CASINO:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  MANDALAY BAY RESORT:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  MARRIOTT:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  MGM GRAND HOTEL:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  MONTE CARLO HOTEL AND CASINO:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  MOTEL 6:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  NATIONAL CAR RENTAL:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  PARIS LAS VEGAS HOTEL:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  PEPPERMILL HOTEL CASINO:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  PREMIER INN:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  QANTAS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  QUALITY INNS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  RADISSON BLU:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  RED ROOF INNS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  RENT A WRECK:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  RESIDENCE INN:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  SHERATON:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  SIXT CAR RENTAL:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  SPRINGHILL SUITES:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  STAYBRIDGE SUITES:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  SWISSOTEL:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  TACA INTERNATIONAL:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  TAP (PORTUGAL):
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  THE PALACE HOTEL:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  THE RITZ-CARLTON:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  THY (TURKEY):
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  TOWNEPLACE SUITES:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  TRAVEL AGENCIES AND TOUR OPERATORS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  VENETIAN RESORT HOTEL AND CASINO:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  WESTIN:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  WYNDHAM:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  WYNN LAS VEGAS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Travel schedc=U t2125=U rule_id=ambiguous-default
  Waldorf:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # --- passenger transport; DE Travel (Uber) already 24a/9200 (medium)
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  PASSENGER RAILWAYS:
    guide23: Transportation
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  LIMOUSINES AND TAXICABS:
    guide23: Transportation
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  TRANSPRTN-SUBRBN + LOCAL COMTR PSNGR INCL FERRIES:
    guide23: Transportation
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # was: guide23=Transportation schedc=U t2125=U rule_id=ambiguous-default
  BUS LINES:
    guide23: Transportation
    schedc: 24a
    t2125: '9200'
    rule_id: travel
    guide_rule_id: public-map-1
  # --- professional services; guide23 already Professional services (high)
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  CONSULTING MANAGEMENT AND PUBLIC RELATIONS SVCS:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
    guide_rule_id: public-map-1
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  ARCHITECTURAL ENGINEERING AND SURVEYING SERVICES:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
    guide_rule_id: public-map-1
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  TESTING LABORATORIES (NON-MEDICAL):
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
    guide_rule_id: public-map-1
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  TAX PREPARATION SERVICE:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
    guide_rule_id: public-map-1
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  STENOGRAPHIC AND SECRETARIAL SUPPORT SERVICES:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
    guide_rule_id: public-map-1
  # --- security service: other expense, not legal/professional (medium)
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  DETECTVE-PROTECTVE AGNCY SECURITY SRVS ARMOR CARS:
    guide23: Professional services
    schedc: 27b
    t2125: '9270'
    rule_id: other-expense
    guide_rule_id: public-map-1
  # --- copying/printing is office expense (high)
  # was: guide23=Professional services schedc=U t2125=U rule_id=ambiguous-default
  QUICK COPY REPRODUCTION AND BLUEPRINTING SERVICES:
    guide23: Professional services
    schedc: '18'
    t2125: '8810'
    rule_id: office
    guide_rule_id: public-map-1
  # --- pest control = premises maintenance; matches janitorial 21/8960 (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  EXTERMINATING AND DISINFECTING SERVICES:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
    guide_rule_id: public-map-1
  # --- software/data services; same as Computer Software Stores 27b/9270 (medium)
  # was: guide23=Subscriptions & software schedc=U t2125=U rule_id=ambiguous-default
  COMP PROGRAMING DATA PRCSNG INTGRTD SYS DSGN SRVS:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
    guide_rule_id: public-map-1
  # was: guide23=Subscriptions & software schedc=U t2125=U rule_id=ambiguous-default
  COMPUTER NETWORK-INFORMATION SERVICES:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
    guide_rule_id: public-map-1
  # was: guide23=Subscriptions & software schedc=U t2125=U rule_id=ambiguous-default
  INFORMATION RETRIEVAL SERVICES:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
    guide_rule_id: public-map-1
  # was: guide23=Subscriptions & software schedc=U t2125=U rule_id=ambiguous-default
  Applications - Excludes Games:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
    guide_rule_id: public-map-1
  # --- dues: Sch C other; T2125 8760 includes memberships (medium)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  ORGANIZATIONS MEMBERSHIP-NOT ELSEWHERE CLASSIFIED:
    guide23: U
    schedc: 27b
    t2125: '8760'
    rule_id: membership
    guide_rule_id: public-map-1
  # --- business-paid training/courses = other expense; elementary/secondary stays U (medium)
  # was: guide23=Education schedc=U t2125=U rule_id=ambiguous-default
  SCHOOLS + EDUCATIONAL SVC-NOT ELSEWHERE CLASSIFIED:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
    guide_rule_id: public-map-1
  # was: guide23=Education schedc=U t2125=U rule_id=ambiguous-default
  COLLEGES UNIV PRO SCHOOLS JUNIOR COLLEGES:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
    guide_rule_id: public-map-1
  # was: guide23=Education schedc=U t2125=U rule_id=ambiguous-default
  SCHOOLS TRADE AND VOCATIONAL:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
    guide_rule_id: public-map-1
  # was: guide23=Education schedc=U t2125=U rule_id=ambiguous-default
  SCHOOLS BUSINESS AND SECRETARIAL:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
    guide_rule_id: public-map-1
  # was: guide23=Education schedc=U t2125=U rule_id=ambiguous-default
  SCHOOLS CORRESPONDENCE:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
    guide_rule_id: public-map-1
  # --- business drinks are meals & entertainment (medium)
  # was: guide23=Entertainment schedc=U t2125=U rule_id=ambiguous-default
  BAR LOUNGE DISCO NIGHTCLUB TAVERN-ALCOHOLIC DRINKS:
    guide23: Entertainment
    schedc: 24b
    t2125: '8523'
    rule_id: meals
    guide_rule_id: public-map-1
  # --- lab/medical consumables; matches CT Medical Supplies 22/9270 (medium)
  # was: guide23=Health & pharmacy schedc=U t2125=U rule_id=ambiguous-default
  DENTAL-LAB-MED-OPHTHALMIC HOSP EQUIP + SUPPLIES:
    guide23: Health & pharmacy
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # --- shop/maintenance supplies; matches CT Premises Repair/Maint Supplies 22/9270 (medium)
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  INDUSTRIAL SUPPLIES NOT ELSEWHERE CLASSIFIED:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  HARDWARE STORES:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  HOME SUPPLY WAREHOUSE STORES:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  PLUMBING AND HEATING EQUIPMENT:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # was: guide23=Shopping & retail schedc=U t2125=U rule_id=ambiguous-default
  ELECTRICAL PARTS AND EQUIPMENT:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
    guide_rule_id: public-map-1
  # --- mostly hardware (sample: Dell/CDW/resellers): expense vs depreciation unknown, not software (high)
  # was: guide23=Shopping & retail schedc=27b t2125=9270 rule_id=software
  COMPUTERS COMPUTER PERIPHERAL EQUIPMENT SOFTWARE:
    guide23: Shopping & retail
    schedc: U
    t2125: U
    rule_id: ambiguous-default
    guide_rule_id: public-map-1
  # --- postage is Sch C line 18 / CRA office expenses, not freight (high)
  # was: guide23=U schedc=27b t2125=9275 rule_id=freight
  POSTAL SERVICES-GOVERNMENT ONLY:
    guide23: U
    schedc: '18'
    t2125: '8810'
    rule_id: office
    guide_rule_id: public-map-1
```

#### `experiments/opencat/map/ct-v1.yaml`

```yaml
entries:
  # --- watercraft rows caught by the electric/water utility rule (high)
  # was: guide23=Utilities & telecom schedc=25 t2125=9220 rule_id=electric
  Watercraft Parts-Repair & Mant:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=Utilities & telecom schedc=25 t2125=9220 rule_id=electric
  Watercraft Repairs:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=Utilities & telecom schedc=25 t2125=9220 rule_id=electric
  Watercraft Maintenance:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=Utilities & telecom schedc=25 t2125=9220 rule_id=electric
  Watercraft Accessories:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # --- watercraft rows caught by the electric/water utility rule; boat fuel is non-motor-vehicle fuel (high)
  # was: guide23=Utilities & telecom schedc=25 t2125=9220 rule_id=electric
  Watercraft Fuel- Diesel:
    guide23: Fuel
    schedc: '22'
    t2125: '9224'
    rule_id: nonvehicle-fuel
  # was: guide23=Utilities & telecom schedc=25 t2125=9220 rule_id=electric
  Watercraft Fuel-Gasoline:
    guide23: Fuel
    schedc: '22'
    t2125: '9224'
    rule_id: nonvehicle-fuel
  # --- watercraft rows caught by the electric/water utility rule (high)
  # was: guide23=Utilities & telecom schedc=25 t2125=9220 rule_id=electric
  Waterfowl Management Areas:
    guide23: U
    schedc: U
    t2125: U
    rule_id: ambiguous-default
  # --- repair service, not telecom service (high)
  # was: guide23=Utilities & telecom schedc=25 t2125=9220 rule_id=electric
  Telephone Repair & Maintenance:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # --- generator fuel is not motor-vehicle fuel; matches LA Equipment Fuels (high)
  # was: guide23=Fuel schedc=9 t2125=9281 rule_id=fuel
  Diesel-Generator:
    guide23: Fuel
    schedc: '22'
    t2125: '9224'
    rule_id: nonvehicle-fuel
  # --- employee health/life plans are benefits/payroll, excluded from Sch C 15 and T2125 8690 per taxonomy note (high)
  # was: guide23=Insurance schedc=15 t2125=8690 rule_id=insurance
  Medical Insurance:
    guide23: Insurance
    schedc: U
    t2125: U
    rule_id: employee-benefit
  # was: guide23=Insurance schedc=15 t2125=8690 rule_id=insurance
  Group Life Insurance:
    guide23: Insurance
    schedc: U
    t2125: U
    rule_id: employee-benefit
  # --- vehicle insurance is a car/motor-vehicle expense on both forms (medium)
  # was: guide23=Insurance schedc=15 t2125=8690 rule_id=insurance
  Insurance-Automobile:
    guide23: Insurance
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-insurance
  # --- T2125: vehicle leasing costs are motor vehicle expenses (high)
  # was: guide23=U schedc=20a t2125=9270 rule_id=equipment-rent
  ST-Motor Vehicle Lease/Rental:
    guide23: U
    schedc: 20a
    t2125: '9281'
    rule_id: equipment-rent
  # was: guide23=U schedc=20a t2125=9270 rule_id=equipment-rent
  LT-Motor Vehicle Lease/Rental:
    guide23: U
    schedc: 20a
    t2125: '9281'
    rule_id: equipment-rent
  # --- postage is office expense (high)
  # was: guide23=U schedc=27b t2125=9275 rule_id=freight
  Regular Postage:
    guide23: U
    schedc: '18'
    t2125: '8810'
    rule_id: office
  # --- Sch C 18 includes postage; T2125 keeps delivery/freight for express (medium)
  # was: guide23=U schedc=27b t2125=9275 rule_id=freight
  Express Postage:
    guide23: U
    schedc: '18'
    t2125: '9275'
    rule_id: office
  # --- mail handling service is office expense (medium)
  # was: guide23=U schedc=27b t2125=9275 rule_id=freight
  Mail Process Srvcs-No Postage:
    guide23: U
    schedc: '18'
    t2125: '8810'
    rule_id: office
  # --- guide23 consistency: public-map-1 maps repair/maintenance to U, not Professional services (high)
  # was: guide23=Professional services schedc=21 t2125=8960 rule_id=repairs
  Premises Repair/Maint Services:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # --- guide23 consistency: public-map-1 maps advertising to U (high)
  # was: guide23=Professional services schedc=8 t2125=8521 rule_id=advertising
  Advertising and Marketing:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # --- guide23: vehicle repair is Transportation (DE Automotive Body Repair = Transportation) (high)
  # was: guide23=Shopping & retail schedc=9 t2125=9281 rule_id=vehicle-parts
  Motor Vehicle Repairs:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
  # --- guide23: DE/DC medical supply MCC is Health & pharmacy (medium)
  # was: guide23=Shopping & retail schedc=22 t2125=9270 rule_id=supplies
  Medical Supplies:
    guide23: Health & pharmacy
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # --- label states motor-vehicle fuel (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Motor Vehicle Fuel - Gasoline:
    guide23: Fuel
    schedc: '9'
    t2125: '9281'
    rule_id: fuel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Motor Vehicle Fuel - Diesel:
    guide23: Fuel
    schedc: '9'
    t2125: '9281'
    rule_id: fuel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Motor Vehicle Fuel - Unleaded:
    guide23: Fuel
    schedc: '9'
    t2125: '9281'
    rule_id: fuel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Motor Vehicle Fuel - Ethanol B:
    guide23: Fuel
    schedc: '9'
    t2125: '9281'
    rule_id: fuel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Motor Vehicle Fuel - Propane:
    guide23: Fuel
    schedc: '9'
    t2125: '9281'
    rule_id: fuel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Motor Vehicle Fuel -Bio Diesel:
    guide23: Fuel
    schedc: '9'
    t2125: '9281'
    rule_id: fuel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Motor Vehicle Fuel - Natural G:
    guide23: Fuel
    schedc: '9'
    t2125: '9281'
    rule_id: fuel
  # --- legal fees (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Attorney Fees:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Court Appointed Attorneys:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Contract Attorneys:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Attorney Referees:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Juvenile Standby Attorneys:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Guardian Ad Litem:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # --- trash/waste service is a utility (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Premises Waste/Trash Services:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Hazardous Waste Disposal Srvcs:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
  # --- consumable supplies; matches Premises Repair/Maint Supplies (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Premises Cleaning Supplies:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Laboratory Supplies:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Laundry & Cleaning Supplies:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Maint Supplies-Non Premises:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Electrical Supplies:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Personal Hygiene Supplies:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Kitchen & Dining Supplies:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Educational Supplies:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Premises Snow/Ice Remvl Supply:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # --- printer consumables = office supplies/stationery (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Printing Supplies:
    guide23: Shopping & retail
    schedc: '18'
    t2125: '8811'
    rule_id: office
  # --- premises/equipment maintenance and repair (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Premises Pest Control:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Pest Control-Non-State Premise:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Premises Cleaning Services:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Premises Grounds Maintenance:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Premises Snow/Ice Remvl Servcs:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Premises Fire Protection:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Premises Alarm Systems:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Other Equip Mnt/Rep-Contract:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Other Eqip Mnt/Rp-Non Contract:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Off Equip Mnt/Rep-Contractual:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Off Equip Mnt/Rep-Non-Contract:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  IT Hardware Maint & Support:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Replacement Parts for Off Road:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # --- vehicle maintenance (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Motor Vehicle Maintenance:
    guide23: Transportation
    schedc: '9'
    t2125: '9281'
    rule_id: vehicle-parts
  # --- professional services (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Management Consultant Services:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Environmental Consulting Servi:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Laboratory Services & Testing:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Investigation Services:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Court Reporting Services:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Testing & Analysis Of Material:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # --- business services with no dedicated line (medium)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Premises Security Guards:
    guide23: U
    schedc: 27b
    t2125: '9270'
    rule_id: other-expense
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Premises Security Services:
    guide23: U
    schedc: 27b
    t2125: '9270'
    rule_id: other-expense
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Security Srvc-Non-State Premis:
    guide23: U
    schedc: 27b
    t2125: '9270'
    rule_id: other-expense
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Records Destruction Services:
    guide23: U
    schedc: 27b
    t2125: '9270'
    rule_id: other-expense
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Laundry Services:
    guide23: U
    schedc: 27b
    t2125: '9270'
    rule_id: other-expense
  # --- premises rent: Sch C 20b / T2125 8910 (guide23 Housing medium) (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  LT-Premises Lease/Rent Expense:
    guide23: Housing
    schedc: 20b
    t2125: '8910'
    rule_id: rent
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  ST-Premises Lease/Rent Expense:
    guide23: Housing
    schedc: 20b
    t2125: '8910'
    rule_id: rent
  # --- equipment rental; matches Office Equip Lease/Rental 20a/9270 (medium)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  ST-Equip Lease/Rental-Other:
    guide23: U
    schedc: 20a
    t2125: '9270'
    rule_id: equipment-rent
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  LT-Equip Lease/Rental-Other:
    guide23: U
    schedc: 20a
    t2125: '9270'
    rule_id: equipment-rent
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Leasing Of Personal Property:
    guide23: U
    schedc: 20a
    t2125: '9270'
    rule_id: equipment-rent
  # --- truck lease: vehicle rent (medium)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  ST-Maint.Truck Lease/Rental:
    guide23: U
    schedc: 20a
    t2125: '9281'
    rule_id: equipment-rent
  # --- telecom / heating fuel utilities (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Internet Services:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Television/Cable Services:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  'Oil #2':
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Propane:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
  # --- subscriptions/data services; matches software 27b/9270 (medium)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Subscriptions:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Online Information Services:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  IT Data Services:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
  # --- T2125 8760 includes memberships (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Membership Dues:
    guide23: U
    schedc: 27b
    t2125: '8760'
    rule_id: membership
  # --- printing/copying is office expense (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Printing & Binding:
    guide23: U
    schedc: '18'
    t2125: '8810'
    rule_id: office
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Photocopying:
    guide23: U
    schedc: '18'
    t2125: '8810'
    rule_id: office
  # --- employee training (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Educ & Training For Employees:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
  # --- delivery service; matches Freight & Cartage (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Delivery Services:
    guide23: U
    schedc: 27b
    t2125: '9275'
    rule_id: freight
  # --- catering = meals; matches DE/DC Caterers (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Catering Services:
    guide23: Dining & coffee
    schedc: 24b
    t2125: '8523'
    rule_id: meals
  # --- promotional items are advertising (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Promotional Supplies:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # --- permits/licences: Sch C 23 taxes & licenses / T2125 8760 (medium)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Fees And Permits:
    guide23: Government & taxes
    schedc: '23'
    t2125: '8760'
    rule_id: licenses
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Licenses:
    guide23: Government & taxes
    schedc: '23'
    t2125: '8760'
    rule_id: licenses
```

#### `experiments/opencat/map/la-v1.yaml`

```yaml
entries:
  # --- revenue/refund or internal tax account, not a vendor expense (high)
  # was: guide23=Utilities & telecom schedc=25 t2125=9220 rule_id=electric
  SEWER SERVICE REVENUES:
    guide23: U
    schedc: U
    t2125: U
    rule_id: exclude
  # was: guide23=Utilities & telecom schedc=25 t2125=9220 rule_id=electric
  UTILITY USERS TAXES:
    guide23: U
    schedc: U
    t2125: U
    rule_id: exclude
  # --- not lodging (work accommodation); unclear (medium)
  # was: guide23=Travel schedc=24a t2125=9200 rule_id=travel
  ACCOMMODATION WORK:
    guide23: U
    schedc: U
    t2125: U
    rule_id: ambiguous-default
  # --- postage is office expense (high)
  # was: guide23=U schedc=27b t2125=9275 rule_id=freight
  POSTAL SERVICES:
    guide23: U
    schedc: '18'
    t2125: '8810'
    rule_id: office
  # --- guide23 consistency with public-map-1 (advertising = U) (high)
  # was: guide23=Professional services schedc=8 t2125=8521 rule_id=advertising
  ADVERTISING:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # was: guide23=Professional services schedc=8 t2125=8521 rule_id=advertising
  Advertising:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # was: guide23=Professional services schedc=8 t2125=8521 rule_id=advertising
  52010 ADVERTISING:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # was: guide23=Professional services schedc=8 t2125=8521 rule_id=advertising
  SPONSORSHIPS AND ADVERTISING:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # --- guide23 consistency with public-map-1 (repairs = U) (high)
  # was: guide23=Professional services schedc=21 t2125=8960 rule_id=repairs
  Maintenance Services - Buildings:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=Professional services schedc=21 t2125=8960 rule_id=repairs
  Maintenance Services - Dredging:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=Professional services schedc=21 t2125=8960 rule_id=repairs
  Maintenance Services - Equipment:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=Professional services schedc=21 t2125=8960 rule_id=repairs
  Maintenance Services - Grounds:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=Professional services schedc=21 t2125=8960 rule_id=repairs
  Maintenance Services - Open Facilities & Land:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=Professional services schedc=21 t2125=8960 rule_id=repairs
  Maintenance Services - Streets, Bridges & Railroads:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=Professional services schedc=21 t2125=8960 rule_id=repairs
  Maintenance Services - Wharves:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=Professional services schedc=21 t2125=8960 rule_id=repairs
  OPERATION AND MAINTENANCE SERVICES:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=Professional services schedc=21 t2125=8960 rule_id=repairs
  Computer Maintenance Services - Hardware:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # --- coded variants of mapped maintenance labels (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54010 MAINT. SVCS. - BLDG:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54020 MAINT. SVCS.-GRNDS:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54025 MAINT SVCS- FAC&LAND:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54030 MAINT. SVCS.- EQUIP:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54040 MAINT. SVCS-WHARVES:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54050 MAINT SVCS BRDGS/RR:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54060 MAINT. SVCS-MAINT DREDG:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  MAINT. SVC. - BUILDING:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  MAINT. SVC. - EQUIPMENT:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  COMPUTER MAINT. SVC. - HARDWARE:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  OFFICE EQUIPMENT MAINT. SVC.:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # --- variant of mapped software maintenance / subscriptions (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54110 COMP MTCSVC SFTWARE:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  SUBSCRIPTIONS:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Subscriptions:
    guide23: Subscriptions & software
    schedc: 27b
    t2125: '9270'
    rule_id: software
  # --- coded variant of Equipment Rental - Maintenance (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  59010 EQUIP RENTAL - MAINT.:
    guide23: U
    schedc: 20a
    t2125: '9270'
    rule_id: equipment-rent
  # --- leased vehicles: T2125 motor vehicle (medium)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  59020 EQUIP RENTAL LEASED VEH:
    guide23: U
    schedc: 20a
    t2125: '9281'
    rule_id: equipment-rent
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  MAINT. EQUIP. RENTAL - LEASED VEHICLES:
    guide23: U
    schedc: 20a
    t2125: '9281'
    rule_id: equipment-rent
  # was: guide23=U schedc=20a t2125=9270 rule_id=equipment-rent
  Equipment Rental - Leased Vehicles:
    guide23: U
    schedc: 20a
    t2125: '9281'
    rule_id: equipment-rent
  # --- professional/consulting services; matches PROFESSIONAL SERVICES (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  PROFESSIONAL & SPECIALIZED SERVICES:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Environment Assessment Services:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54260 ENVIRON ASSESSMNT SVC:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54290 MISC. PROFESSIONAL SVC:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Information Systems Consulting Services:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  INFORMATION SYSTEM CONSULTING SERVICES:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54310 INFO. SYS. CONSULTG SVC:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Architectural/Engineering Design Support:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54220 ARCH/ENG DESIGN SUPT:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # --- travel; matches TRAVEL (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Domestic Travel:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  DOMESTIC TRAVELS:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Foreign Travel:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Domestic Travel & Expense - Transportation:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Ground Travel:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Local Travel:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  53200 LOCAL TRAVEL & EXP:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  ESA - Law Enforcement Travel and Per Diem:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
  # --- utilities (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  GAS SERVICE:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Waste Collection Services:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
  # --- operating supplies (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  OPERATING MATERIALS & SUPPLIES:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Operational Materials & Supplies:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Physical Safety Supplies:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # --- printer consumables (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  PRINTING SUPPLIES:
    guide23: Shopping & retail
    schedc: '18'
    t2125: '8811'
    rule_id: office
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Printing Supplies:
    guide23: Shopping & retail
    schedc: '18'
    t2125: '8811'
    rule_id: office
  # --- promotion/sponsorship = advertising (medium)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  BUSINESS PROMOTIONAL:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Business Promotional:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  GOVERNMENT/COMMUNITY PROMOTIONAL:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Government/Community Promotional:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  ORGANIZATION & EVENT SPONSORSHIP:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Organization & Event Sponsorship:
    guide23: U
    schedc: '8'
    t2125: '8521'
    rule_id: advertising
  # --- training (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  51720 TRAINING FEES & MTRLS:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  TRAINING FEES & MATERIALS:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Training Fees & Materials:
    guide23: Education
    schedc: 27b
    t2125: '9270'
    rule_id: training
  # --- memberships (high)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  59210 MEMBERSHIPS:
    guide23: U
    schedc: 27b
    t2125: '8760'
    rule_id: membership
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  MEMBERSHIPS:
    guide23: U
    schedc: 27b
    t2125: '8760'
    rule_id: membership
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Memberships:
    guide23: U
    schedc: 27b
    t2125: '8760'
    rule_id: membership
  # --- security service (medium)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  54286 PORT SECURITY SERVICES:
    guide23: U
    schedc: 27b
    t2125: '9270'
    rule_id: other-expense
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  Port Security Services:
    guide23: U
    schedc: 27b
    t2125: '9270'
    rule_id: other-expense
  # --- generation fuel; matches Equipment Fuels (medium)
  # was: guide23=U schedc=U t2125=U rule_id=ambiguous-default
  FUEL FOR GENERATION:
    guide23: Fuel
    schedc: '22'
    t2125: '9224'
    rule_id: nonvehicle-fuel
```

### Source-rule fixes (author.py, recommended so re-authoring does not regress)

These are code suggestions for the map author, not map YAML edits:

- `electric`: `^(ELECTRICITY|NATURAL GAS|WATER|SEWER|TELEPHONE|CELLULAR|LOC/LONG DISTANCE TELECOMM|UTILIT)\b(?!.*(REVENUE|USERS TAX|REPAIR))` (keep the other alternatives).
- `insurance`: add `MEDICAL|GROUP LIFE|DENTAL|LIFE INS` to the negative lookahead; add `INSURANCE-AUTO` → 9/9281.
- `fuel`: exclude `GENERATOR`; route `DIESEL-GENERATOR|FUEL FOR GENERATION|WATERCRAFT FUEL` to `nonvehicle-fuel`.
- `freight`: split `POSTAGE|POSTAL SERVICE` into an `office` (18/8810) rule; keep courier/freight on 27b/9275.

## 5. LA structural recommendation: composite key on `native_label_2`

`Mapper.apply` keys on `native_label` only. For LA *SUPPLIES & OTHER SERVICES* (72.55% of LA rows) the informative field is `native_label_2` (1,176 distinct values). Recommend a small `build.py` change: when an optional `secondary_entries:` block in `la-v1.yaml` has the key `"<native_label>||<native_label_2>"`, use it before the plain label lookup; otherwise fall back unchanged. Proposed block (format sketch; requires the build change before it has any effect):

```yaml
secondary_entries:
  # rows: 146,285
  SUPPLIES & OTHER SERVICES||OFFICE AND ADMINISTRATIVE:
    guide23: U
    schedc: '18'
    t2125: '8810'
    rule_id: office
  # rows: 102,062
  SUPPLIES & OTHER SERVICES||OPERATING SUPPLIES:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # rows: 71,095 (medium: some is non-vehicle)
  SUPPLIES & OTHER SERVICES||PETROLEUM PRODUCTS:
    guide23: Fuel
    schedc: '9'
    t2125: '9281'
    rule_id: fuel
  # rows: 50,943
  SUPPLIES & OTHER SERVICES||MAINTENANCE MATERIALS, SUPPLIES & SERVICES:
    guide23: U
    schedc: '21'
    t2125: '8960'
    rule_id: repairs
  # rows: 26,948
  SUPPLIES & OTHER SERVICES||UNIFORMS:
    guide23: U
    schedc: 27b
    t2125: '9270'
    rule_id: other-expense
  # rows: 10,163
  SUPPLIES & OTHER SERVICES||CUSTODIAL SUPPLIES:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # rows: 9,787
  SUPPLIES & OTHER SERVICES||COMMUNICATION SERVICES:
    guide23: Utilities & telecom
    schedc: '25'
    t2125: '9220'
    rule_id: electric
  # rows: 9,768
  SUPPLIES & OTHER SERVICES||MEDICAL SUPPLIES:
    guide23: Health & pharmacy
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # rows: 5,897
  SUPPLIES & OTHER SERVICES||TRAVEL:
    guide23: Travel
    schedc: 24a
    t2125: '9200'
    rule_id: travel
  # rows: 3,500
  SUPPLIES & OTHER SERVICES||CITY ATTORNEY OUTSIDE COUNSEL:
    guide23: Professional services
    schedc: '17'
    t2125: '8860'
    rule_id: legal
  # rows: 3,474
  SUPPLIES & OTHER SERVICES||VETERINARY SUPPLIES & EXPENSE:
    guide23: Shopping & retail
    schedc: '22'
    t2125: '9270'
    rule_id: supplies
  # rows: 2,883
  SUPPLIES & OTHER SERVICES||MAIL SERVICES:
    guide23: U
    schedc: '18'
    t2125: '8810'
    rule_id: office
```

These 12 secondary keys cover ≈443k rows: ≈+20.4 points of LA schedc/t2125 coverage and ≈+10 points of guide23 (four of the keys stay guide23 U). Keep U: CONTRACTUAL SERVICES, FIELD EQUIPMENT EXPENSE, LITIGATION, CONSTRUCTION and program/fund names. *MATERIALS AND SUPPLIES*, *RENTALS AND LEASES* and *OTHER OUTSIDE SERVICES* carry only fund names in `native_label_2` and gain nothing from this.

## 6. Expected coverage change (label-level, from `*-counts.json`)

Computed as rows with a non-U code / all rows for the source, before and after the §4 edits. guide23 for Delaware/DC is unchanged by these edits (their reported guide23 coverage in `s2b-maps.md` also includes public-map-1 vendor overrides, so it reads 81.9% / 74.9%).

| Source | Rows | guide23 before → after | schedc before → after | t2125 before → after |
|---|---:|---|---|---|
| Delaware | 574,797 | 81.5% → 81.5% | 32.8% → 54.1% | 32.8% → 54.1% |
| DC | 107,070 | 75.0% → 75.0% | 25.7% → 50.4% | 25.7% → 50.4% |
| CT | 2,227,096 | 38.2% → 48.8% | 42.9% → 63.6% | 42.9% → 63.6% |
| LA | 2,167,496 | 11.0% → 11.4% | 11.2% → 12.2% | 11.2% → 12.2% |
| LA + §5 composite key (estimate) | 2,167,496 | ≈ 21% | ≈ 32.6% | ≈ 32.6% |

Note the edits also *remove* coverage where maps were wrong (CT medical/group-life insurance, LA revenue/tax accounts, DE/DC computers MCC); the figures above are net.

## 7. Open questions (no edit proposed)

- T2125: non-office supplies on 9270 vs 8811 (8811 is "office stationery and supplies"); current maps use 9270 for general supplies — kept.
- T2125: whether equipment rent belongs on 8910 (rent) rather than 9270; kept 9270.
- T2125 business parking/tolls: mapped 9281 following CRA Chart A (business parking added to motor vehicle expenses); verify against the current T4002 guide before freezing.
- Schedule C: software/SaaS on 27b vs 18; kept 27b.
- LA *PURCHASED WATER/POWER* (power bought by a utility for resale) is COGS for that entity, not a utility bill; kept 25/9220 because a typical business buying power would use utilities.
- Temporary-help agencies (DE/DC *Employment Agencies*, CT *Temporary Services*): contract labor (11) vs other (27b); left U.

## 8. Verdict per taxonomy

| Taxonomy | Verdict | Why |
|---|---|---|
| guide23 — Delaware/DC (public-map-1) | **Freeze as is** | 4 non-ok of 150 judgements, all row noise; no rule defect found. No edits proposed. |
| guide23 — CT/LA drafts | **Freeze after edits** | Errors are a small set of consistent rule problems (maintenance/advertising → U, watercraft, revenue accounts, vehicle repair, medical supplies) fixed by §4; no further judgement calls remain open for guide23. |
| schedc | **Needs re-audit after edits** | §4 changes ~300 entries and moves coverage by +10 to +25 points on three sources; several new maps are medium confidence (parking/tolls, schools, memberships, bars, hardware/plumbing, security). Re-audit a fresh stratified sample of the newly mapped strata before freezing. |
| t2125 | **Needs re-audit after edits** | Same edits as schedc plus T2125-specific line choices (9281 vehicle leases/parking, 9224 non-vehicle fuel, 8760 memberships/permits, 8811 vs 9270) that should be verified against the CRA guide. |

LA additionally needs the §5 `build.py` composite-key change (or an explicit decision to accept ~12% LA tax coverage) before any LA taxonomy is treated as final.

