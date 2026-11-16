# OpenCat fetch and normalize

Run from `F:/projects/flab-main` with Python 3.12.14:

```powershell
.venv/Scripts/python experiments/opencat/fetch.py ct la toronto
.venv/Scripts/python experiments/opencat/normalize.py ct la delaware dc toronto
```

Raw pages live in `F:/projects/finance-models-data/opencat/raw/<source>`.
Restart fetch to verify cached page hashes and resume at the recorded offset.
Each completed page is atomically recorded with its request, byte count and SHA-256.
CT/LA use Socrata, the inclusive 2023-10-01 through 2026-09-30 date window,
and stable row-ID ordering. Toronto discovers every active CKAN datastore resource
in the publisher package and downloads all available years, ordered by `_id`.
Downloads have a 3,000,000,000-byte stored-data cap per source, a 40 MB page
cap, five bounded attempts and 120-second request timeouts. Requests are spaced
at least 0.55 seconds apart, with the generic research User-Agent. Run only one
fetch process per source/host. APIs are live: offset pagination is not a publisher
snapshot guarantee; freeze these downloaded pages before downstream splitting.
Partial in-flight pages are re-requested; completed pages are never re-downloaded.

The common row contract is `opencat-row-v1` (the fields specified for S2a).
Normalization verifies page hashes and requires completed manifests. Delaware/DC
reuse existing parsed JSONL, import only `public_ledgers/parse.py`'s `clean`
function, and retain its already signed amounts; neither downloader nor parser
CLI is run. Their parsed-file SHA-256 is the input evidence hash. CT/LA/Toronto
retain a per-page input hash. Row IDs hash source, input hash and row ordinal,
preserving legitimate duplicate transactions. All amounts originate in strings
and use Decimal; positive source expenditure amounts become negative purchases,
negative adjustments become positive. No rounding is imposed. Toronto uses the
posted Canadian amount, never its original foreign amount. Blank/invalid dates
or amounts are dropped; non-Toronto rows outside the requested window are dropped.
US source currency context is documented in the generated report; an explicit
LA currency field is required and checked. No inference uses a dollar symbol.

## PII filter

CT drops vendor types containing `individual`, `sole propriet`, or `employee`
(case-insensitive). The observed individual type is **Individual - Sole Proprietor**.
Missing vendor types are conservatively dropped. `LLC - Single Member` is retained
as an LLC classification, not evidence that the vendor is an individual.
Other sources drop names with exactly 2–3 alphabetic tokens when **every token**
is in the bundled Census first-name lists and there is no business-token or brand
match. Punctuation/digits do not count as alphabetic tokens. Business tokens and
the small explicit brand allowlist are in `normalize.py`; this is not an NSI
catalogue. This deliberately simple heuristic misses many personal names and may
drop businesses named after people; release requires further privacy review.

`pii/{male,female}.txt` are the US Census Bureau's 1990 first-name frequency lists,
US government works/public domain. `pii/manifest.json` records publisher URLs and
download hashes. Only the name column is used. This older US list has demographic
and Canadian coverage limitations.

## Outputs and seal

Ordinary outputs are `opencat/norm/<source>.jsonl`, `.report.json`, and `.sha256`.
Toronto goes exclusively to `opencat/etest-src/toronto.jsonl`; its report and console
output contain counts only. Its hash sidecar is stored beside the sealed file;
no row, vendor, label, span or hash is printed in the combined report. Code reads
Toronto solely to transform/filter/count it. Report generation reads reports only.
Reports include sequential drop reasons (each rejected row counted once), date
spans, distinct labels/vendors/ledger units and top-20 native labels for the four
unsealed sources. The combined report is `reports/opencat/s2a-fetch-normalize.md`.
No data split, taxonomy map, model run, anonymization guarantee or release approval
is supplied by this step.
