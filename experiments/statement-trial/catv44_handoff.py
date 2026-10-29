"""Final local metadata receipt and accurate v4.4 datasheet; no sample judgments."""
from catv44_common import *
from importlib import metadata
import os
import platform

def main() -> None:
    q=json.loads((OUT/'reports/quality.json').read_text());a=json.loads((OUT/'reports/v44_audit.json').read_text())
    frozen=json.loads((OUT/'frozen_splits.json').read_text());sources=json.loads((OUT/'sources.json').read_text())
    prior=DATA/'synthetic/categorizer-v4.3'
    checks={'v43_frozen_unchanged':sha(prior/'frozen_splits.json')==sources['parent_v43_manifest_sha256'],
      'v43_shard_manifest_unchanged':sha(prior/'reports/shard_sha256.json')==sources['parent_v43_shards_sha256'],
      'v43_source_parents_match_its_manifest':sha(prior/'merchant_parents.jsonl')==json.loads((prior/'frozen_splits.json').read_text())['parents']['merchant_parents'],
      'v44_parents_match_freeze':all(sha(OUT/(k+'.jsonl'))==v for k,v in frozen['parents'].items()),
      'v44_contracts_match_freeze':all(sha(OUT/'contracts'/k)==v for k,v in frozen['contracts_sha256'].items())}
    checks['data_generating_code_matches_freeze']=all(sha(HERE/n)==frozen['code_sha256'][n] for n in ('catv44_common.py','catv44_rules.py','catv44_amounts.py','catv44_build.py','catv44_direct_identity.py','catv44_baselines.py'))
    if not all(checks.values()):raise ValueError(('handoff metadata mismatch',checks))
    text='''# Categorizer v4.4 datasheet

Local synthetic development dataset: public merchant identities and wholly fictional
events, weak supervision, not human gold or real customer transactions. No private
statements, banking credentials, OCR/PDF or hosted inference were used. V4.3 data
was read-only. Input parents/contracts descend from v4.3 and the inherited public
Overture/NSI/Wikidata sources and public spending aggregates. Full original license
and attribution receipts remain in sources.json; the cached NSI BSD-3-Clause notice
is retained at licenses/NSI-LICENSE.md. No website prose is redistributed. Public
fare/operating-region URLs and retrieval date 2026-10-28 are in the contracts.

Seed 202610278. Inherited identity-assignment lineage 202610274, with disclosed
whole-component chain holdout reallocation based on source metadata before
augmentation. Chain/business/normalized-name, source places and households remain
disjoint across train/evaluation. test_unseen_city remains isolated by city.
Chain holdout cities may also occur in training: it measures new chains, not new
cities; every raw overlap count is retained in readback_audit.json. All slices
are content-informed development diagnostics after known v4.3 findings, not
untouched final holdouts. No comparison is a claim about real-bank performance.

Universal non-consumer veto precedes every acceptance path. Listing labels are
stripped; chain names use complete canonical NSI displays, with region include
and exclude guards and authored QC/Canada overrides. Complete nonchain names
preserve evidence words. No descriptor-name truncation is used in v4.4. One L3
per identity and explicit disambiguation rules cover the recorded sibling families.
Generic source-L2 evidence receives explicit generic acceptance. The inherited
338-leaf taxonomy has no bakery or furniture leaf: supported baked-goods sources
use food_and_beverage_store with a bakery subtype; furniture uses generic shopping.
Unsupported optical retail is excluded. These limitations remain visible.

All amounts are Decimal strings, with explicit fictional CAD/USD source geography,
no inferred FX, inherited subscription point/tax scenarios, bounded merchant and
delivery contracts. Local physical taxis cap at 55; explicit chauffeur/limo names
use 60-150. Corner groceries cap at 65, supermarket/registered grocery at 150,
baked goods at 35, convenience baskets at 45, small markets at 65, intersected with L3 bounds. Fare products distinguish sourced
single rides, named GO/CTA pass purchases and OMNY/Clipper stored-value reloads.
Reload credits are authored amounts and never described as one-ride fares. Public
LRTA fare-free status excludes paid LRTA rows. Unverified physical facilities and
operator products are omitted. Snapshot fare/subscription events use 2026-10-28;
this is not a historical-price model.

Retained source budgets inherit v4.3 frequency allocation, with source exclusions
and chain holdout caps; frequency weights were unchanged. event_allocation.json
records the final retained budget as target/actual, not a new target distribution.
floor_effect.csv compares those retained budgets against the inherited reference
weights; its differences are descriptive, not a newly optimized floor policy.
At most 1000 events/place and 2000/physical chain; chain holdout cap 200 and at
most 20 source parents/chain. Existing legacy direct-provider budgets are inherited
exceptions; no additions to such oversized families. Repeated events and repeated
descriptors are not independent merchant observations. Counts by split, geography,
language, category, account/client and source are in counts.json/readback_audit.json;
acceptance paths and category coverage in precision_audit.json.

Source-only attempts corrected combined restaurant/pub contracts and NSI GeoJSON
exclusions before completed measurements, baselines or review draws. One partial
render is archived outside the release as categorizer-v4.4-source-attempt2. Final
build reuses hash-verified unchanged rows from a complete development render,
regenerates all changed parents in full and rescoring every row against the new
train-only index, including independent 1% rerender. Its separate development Q6
review read 240 rows and flagged 19 concerns, prompting disclosed policy corrections
before baseline fitting; see development_review_receipt.json and the development1
archive. Baseline scores and the independent precision sample did not choose fixes.
Full data readback, full train-only lookup, capped character/logistic and label
shuffle diagnostics were run locally under explicit authorization, one heavy
child at a time/four native threads. No new unit tests, full-project validation,
dependency changes, service startup or production training. Diagnostics do not
establish label truth or private-data isolation.

The second development Q6 read flagged 10 more concerns, prompting localized-banner,
corporate/cardlock, instruction, retail-contradiction, fastfood and venue-specificity
corrections. Those judgments and the source hashes are retained in development2.
The display-null-attempt archive retains a superseded complete run: a final read
caught missing NSI IDs incorrectly consulting a null cache key. The corrected
record index excludes absent IDs, and preflight/readback independently bind the
display to its record or authored contract. Final data and baselines were rerun;
baseline scores did not choose this correction.
The final Q6 sample retains that fixed-seed draw's surviving IDs with repaired row
bodies; removed IDs use deterministic smallest-hash replacements in the same split.
This protocol was frozen before final rendering. It is a curated informational
read, not an unbiased precision estimate. The final rows and rendered sample exist,
but final authored judgment records are missing; Q6 is FAIL for missing measurement.
Development Q6 reads do not substitute for final-sample judgments.
The 300-event precision_sample.jsonl (50 merchant events per split, with amounts)
was never read or judged by this agent. R6b is FAIL pending independent parent
WRONG/MINOR measurements, targets <=2% WRONG and <=3% MINOR. No automatic pass or
Q6 self-review establishes that precision. No source policy changes follow final
sample materialization. Remaining scarcity, taxonomy and source-quality limits are recorded
with measured gates in quality.json and the published plan.
'''
    (OUT/'reports/datasheet.md').write_text(text,encoding='utf-8')
    write(OUT/'reports/handoff.json',{'python':platform.python_version(),'seed':SEED,
      'packages':{k:metadata.version(k) for k in ('scikit-learn','numpy','scipy','pyyaml','rapidfuzz')},
      'native_thread_environment':{k:os.environ.get(k) for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')},
      'checks':checks,'rows_per_split':q['rows_per_split'],'gates':{k:v['status'] for k,v in q['gates'].items()},
      'unseen_chain':a['v44'],'independent_precision':'not judged by implementation agent; FAIL pending parent',
      'code_sha256':{p.name:sha(p) for p in HERE.glob('catv44*.py')}})
    files=[OUT/'frozen_splits.json',OUT/'sources.json',OUT/'merchant_parents.jsonl',OUT/'nonmerchant_parents.jsonl',OUT/'train_visible.sqlite']
    files+=sorted((OUT/'contracts').glob('*'))+sorted((OUT/'reports').glob('*'))+sorted((OUT/'licenses').glob('*'))
    write(OUT/'reports/artifact_hashes.json',{p.relative_to(OUT).as_posix():sha(p) for p in files if p.is_file() and p.name!='artifact_hashes.json'})
    print('HANDOFF44',json.dumps({'checks':checks,'gates':{k:v['status'] for k,v in q['gates'].items()},'rows':q['rows_per_split']}),flush=True)

if __name__=='__main__':main()
