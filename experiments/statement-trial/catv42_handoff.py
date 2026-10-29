"""Bounded final receipts: hashes, publication scope, toolchain; no private discovery."""
from catv42_common import *
import ast
import importlib.metadata as md
import os
import platform
import subprocess

def main() -> None:
    q=json.loads((OUT/'reports/quality.json').read_text());sources=json.loads((OUT/'sources.json').read_text())
    frozen=json.loads((OUT/'frozen_splits.json').read_text());publication=json.loads((OUT/'reports/publication.json').read_text())
    preserved={
      'v41_frozen_manifest':sha(V41/'frozen_splits.json')==sources['parent_v41_manifest_sha256'],
      'v41_merchant_parents':sha(V41/'merchant_parents.jsonl')==sources['parent_merchant_sha256'],
      'v41_nonmerchant_parents':sha(V41/'nonmerchant_parents.jsonl')==sources['parent_nonmerchant_sha256'],
      'inherited_weights_identical':sha(OUT/'contracts/l3_weights.csv')==sha(V41/'contracts/l3_weights.csv'),
      'inherited_bookkeeping_identical':sha(OUT/'contracts/bookkeeping_rules.json')==sha(V41/'contracts/bookkeeping_rules.json'),
      'v4_canonical_manifest':sha(V4/'reports/shard_sha256.json')==json.loads((OUT/'reports/before_tokens.json').read_text())['v4_shards_manifest_sha256'],
      'v4_canonical_parents':sha(V4/'merchant_parents.jsonl')==json.loads((OUT/'reports/before_tokens.json').read_text())['v4_parents_sha256'],
    }
    frozen_checks={n:sha(OUT/(n+'.jsonl'))==v for n,v in frozen['parents'].items()}
    for p in HERE.glob('catv42*.py'):ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
    branch=subprocess.check_output(['git','branch','--show-current'],text=True).strip()
    head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    assert branch=='experiment/statement-trial' and head=='2b782444e43d0b55ae956750b7b32db31cdddc60'
    assert all(preserved.values()) and all(frozen_checks.values())
    sample=json.loads((OUT/'reports/precision_sample_receipt.json').read_text())
    assert sha(OUT/'reports/precision_sample.jsonl')==sample['sha256']
    note=['# Categorizer v4.2 handoff','',
      '**Not accepted: independent R6b precision review pending.**','',
      f"Output: F:/projects/finance-models-data/synthetic/categorizer-v4.2/. Total rows {sum(q['rows_per_split'].values()):,}; accepted-source L3s at 200 train rows {q['coverage']['at_200']}/{q['coverage']['accepted_source_l3']}.",'',
      '; '.join(k+' '+v['status'] for k,v in q['gates'].items())+'.','',
      'Registration: '+publication['registration'],'Results: '+publication['results'],'',
      'Plan sections 9-11 and append-only notebook entries pushed through a temporary origin/main worktree, then removed. Section 5 identical. Only authorized documentation committed; original experiment branch/head unchanged. All catv42 scripts and this note remain uncommitted.','',
      'Precision sample: F:/projects/finance-models-data/synthetic/categorizer-v4.2/reports/precision_sample.jsonl. Exactly 300 merchant rows, 50 per split; seed 202610343 plus split ordinal. Implementation agent did not read or judge this sample. Parent must independently judge it against <=5% wrong. Informational self-review is separate and cannot satisfy this gate.','',
      'Read reports/quality.md for all measured gates and v4.1/v4.2 lookup/character comparisons (row L3, macro L3, row L2). Full metrics, train/evaluation majority rates, shuffled-label controls and sample hashes are in baselines.json and lookup.json. Full accepted-path/L3/split counts, retained/thin/absent leaves and per-L3 emitted amount limits are in precision_audit.json.','',
      'Reuse: final v4.1 frozen source candidates and contracts, unchanged weights/processors/bookkeeping/identifier/split/provider lineage. New seed 202610276; assignment seed 202610274. New sourced consumer billers; no arbitrary Overture biller places. All emitted amounts checked; taxi/chauffeur minima corrected. No final-test-content-informed retuning follows scoring or self-review.','',
      'Bounded native WSL Python 3.12.14 builds, dataset diagnostics and same capped character/shuffle baselines ran on the authorized PC, <=2 heavy processes with four native threads. No new unit tests, full-project validation, dependency changes, private data, PDF/OCR, services or production model. Public biller pages were read; this included State Farm/GEICO/Desjardins consumer insurance pages, exceeding the literal utility/telecom-only web wording. No gated sources/accounts/customer data; no uploads except authorized Git pushes. Places DB was not mutated or rescanned.','',
      'Preparation attempt1 (null category metadata) and pre-render index attempt1 (chauffeur substring bug) stopped before emitted shards. Preserved outside release payloads. Frozen labels and splits were not changed by renderer correction. A partial source-identity attempt was also stopped before final sampling/baselines; biller base aliases and shared chain budgets were then refrozen for the clean final build. Preserved at categorizer-v4.2-before-biller-identity-fix outside the final root. catv42_author.py is a one-time adapter; final generated source files also contain reviewed reporting additions. Run final sources directly; do not rerun author over them.','',
      'Limitations: repeated rows are not independent merchants; same-L2 high-confidence categories and keyword polysemy can still give wrong fine labels. Accepted-source coverage is limited to v4.1 selected candidates. Inherited source licenses/attribution are retained; these are weak synthetic labels, not real-statement or human-reviewed gold. Failed gates stay failed. Independent precision review is still required.','']
    (HERE/'CATV42_NOTES.md').write_text('\n'.join(note),encoding='utf-8')
    receipt={'python':platform.python_version(),'packages':{k:md.version(k) for k in ('scikit-learn','numpy','scipy','pyyaml','rapidfuzz')},
      'native_thread_environment':{k:os.environ.get(k) for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')},
      'experiment_branch':branch,'experiment_head':head,
      'preserved_input_checks':preserved,'frozen_parent_checks':frozen_checks,'publication':publication,
      'sample_rows':sample['rows'],'sample_sha256':sample['sha256'],'independent_review':'pending',
      'code_sha256':{p.name:sha(p) for p in HERE.glob('catv42*.py')},'notes_sha256':sha(HERE/'CATV42_NOTES.md')}
    write(OUT/'reports/handoff.json',receipt)
    files=[OUT/'frozen_splits.json',OUT/'sources.json',OUT/'merchant_parents.jsonl',OUT/'nonmerchant_parents.jsonl',OUT/'train_visible.sqlite']
    files+=sorted((OUT/'contracts').glob('*'))+sorted((OUT/'reports').glob('*'))
    write(OUT/'reports/artifact_hashes.json',{str(p.relative_to(OUT)):sha(p) for p in files if p.is_file() and p.name!='artifact_hashes.json'})
    print('HANDOFF',json.dumps({'rows':q['rows_per_split'],'coverage':q['coverage']['at_200'],'gates':{k:v['status'] for k,v in q['gates'].items()},'preserved_inputs':preserved,'commits':publication}),flush=True)

if __name__=='__main__':main()
