"""Source-only coverage correction; no completed baseline/review inputs."""
from catv43_common import *
from catv43_cloud import supplement
from catv43_amounts import price_contract
from collections import Counter

frozen=json.loads((OUT/'frozen_splits.json').read_text())
for name,digest in frozen['parents'].items():
    if sha(OUT/(name+'.jsonl'))!=digest:raise ValueError('unexpected parent change')
if (OUT/'data').exists():raise ValueError('needs clean render root')
parents=[json.loads(l) for l in (OUT/'merchant_parents.jsonl').open()]
non=[json.loads(l) for l in (OUT/'nonmerchant_parents.jsonl').open()]
receipt=supplement(parents,non,json.loads((OUT/'contracts/chain_map.json').read_text()))
if receipt['added']!=2000:raise ValueError(receipt)
write(OUT/'contracts/subscription_providers.json',receipt)
write(OUT/'contracts/merchant_amounts.json',price_contract())
non.sort(key=lambda p:(SPLITS.index(p['split']),p['source']['id']))
staging=OUT/'nonmerchant_parents.cloud-staging.jsonl'
with staging.open('wb') as f:
    for p in non:f.write(encode(p))
staging.replace(OUT/'nonmerchant_parents.jsonl')
accepted=Counter(p['l3'] for p in parents)
accepted.update(p['l3'] for p in non if p.get('biller') or p.get('digital_service') or p.get('transit_service'))
selection=json.loads((OUT/'reports/selection.json').read_text());selection['accepted_source_l3']=dict(accepted)
selection['cloud_train_supplement']=receipt;write(OUT/'reports/selection.json',selection)
sources=json.loads((OUT/'sources.json').read_text());sources['merchant_amounts_sha256']=sha(OUT/'contracts/merchant_amounts.json')
sources['subscription_providers_sha256']=sha(OUT/'contracts/subscription_providers.json');write(OUT/'sources.json',sources)
frozen.update(parents={n:sha(OUT/(n+'.jsonl')) for n in ('merchant_parents','nonmerchant_parents')},source_l3_place_counts=dict(accepted),
  contracts_sha256={p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()},code_sha256={p.name:sha(p) for p in HERE.glob('catv43*.py')})
write(OUT/'frozen_splits.json',frozen)
write(OUT/'reports/cloud_coverage_fix.json',{'reason':'AWS omitted for one-L3 Amazon identity, leaving only evaluation DigitalOcean; source-only correction before completed build/baselines/samples',
  'receipt':receipt,'prior_partial_archive':'categorizer-v4.3-before-cloud-coverage-fix outside final release',
  'physical_parents_unchanged':True,'inherited_splits_unchanged':True,'no_test_content_or_scores_used':True})
print('Sourced cloud provider frozen',receipt,flush=True)
