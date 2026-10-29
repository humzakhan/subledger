"""Final local receipts and uncommitted notes, without private discovery."""
from catv43_common import *
import ast
import importlib.metadata as metadata
import os
import platform
import subprocess

def main() -> None:
    q=json.loads((OUT/'reports/quality.json').read_text());source=json.loads((OUT/'sources.json').read_text())
    frozen=json.loads((OUT/'frozen_splits.json').read_text());pub=json.loads((OUT/'reports/publication.json').read_text())
    extra=json.loads((OUT/'reports/v43_audit.json').read_text());sample=json.loads((OUT/'reports/precision_sample_receipt.json').read_text())
    checks={'v42_frozen_manifest':sha(V42/'frozen_splits.json')==source['parent_v42_manifest_sha256'],
      'v42_shards_manifest':sha(V42/'reports/shard_sha256.json')==source['parent_v42_shards_sha256'],
      'weights_identical':sha(OUT/'contracts/l3_weights.csv')==sha(V42/'contracts/l3_weights.csv'),
      'bookkeeping_identical':sha(OUT/'contracts/bookkeeping_rules.json')==sha(V42/'contracts/bookkeeping_rules.json'),
      'taxonomy_identical':sha(OUT/'contracts/taxonomy_v2.json')==sha(V42/'contracts/taxonomy_v2.json'),
      'precision_sample_hash':sha(OUT/'reports/precision_sample.jsonl')==sample['sha256']}
    for n,v in frozen['parents'].items():checks['frozen_'+n]=sha(OUT/(n+'.jsonl'))==v
    for name in ('common','build','prepare','rules','amounts','providers','direct_identity','cloud'):
        filename='catv43_'+name+'.py';checks['frozen_generator_'+name]=sha(HERE/filename)==frozen['code_sha256'][filename]
    for path in HERE.glob('catv43*.py'):ast.parse(path.read_text(encoding='utf-8'),filename=str(path))
    branch=subprocess.check_output(['git.exe','-C','F:/projects/finance-models-lab','branch','--show-current'],text=True).strip()
    head=subprocess.check_output(['git.exe','-C','F:/projects/finance-models-lab','rev-parse','HEAD'],text=True).strip()
    checks['experiment_branch_head_unchanged']=branch=='experiment/statement-trial' and head=='2b782444e43d0b55ae956750b7b32db31cdddc60'
    if not all(checks.values()):raise ValueError(checks)
    lines=['# Categorizer v4.3 handoff','','**Not accepted: independent R6b precision review pending (<=3% wrong required).**','',
      'Output: F:/projects/finance-models-data/synthetic/categorizer-v4.3/. Seed 202610277; assignment lineage 202610274. V4.2 untouched.','',
      '; '.join(k+' '+v['status'] for k,v in q['gates'].items())+'.','',
      'Rows per split: `'+json.dumps(q['rows_per_split'],sort_keys=True)+'`.','',
      f"Retained at >=200 train rows: {q['coverage']['at_200']}/{q['coverage']['accepted_source_l3']}; thin: `{json.dumps(q['coverage']['thin'],sort_keys=True)}`. Formerly empty leaves: `{json.dumps(extra['thin_recovery_train_rows'],sort_keys=True)}`. Full retained/absent lists: reports/precision_audit.json.",'',
      'Registration: '+pub['registration'],'Results: '+pub['results'],'',
      'Only the plan/results and append-only notebook entries committed through temporary origin/main worktrees; section 5 preserved. No commit on experiment/statement-trial. All catv43 scripts and this note remain uncommitted.','',
      f"Independent sample: F:/projects/finance-models-data/synthetic/categorizer-v4.3/reports/precision_sample.jsonl. 300 merchant rows, 50/split; seed {sample['seed']} plus split ordinal; SHA-256 {sample['sha256']}. Implementation agent did not read or judge it. Parent must run independent review.",'',
      'reports/quality.json and quality.md contain all measured gates. baseline_comparison.csv compares full-population lookup and fixed capped character baselines, row/macro L3 and L2, with v4.2. baselines.json includes majority/shuffle controls, sample hashes and resource measurements. No saved model.','',
      'Fixes: sourced CA/US transport; one L3 per connected identity; name/alternate-category specificity; ordered veto/relabel counts; merchant ticket bands and exact sourced subscription points with explicit fictional tax scenarios; token-boundary truncation, full hyphenated tokens, visible locality separator and trademark cleanup. Vehicle dealers dropped. ATM denominations and prior coffee-equipment/guitar-workshop ambiguities also addressed.','',
      'The inherited 338-leaf taxonomy has no jewellery/liquor/billiards leaves: specialty_store and gaming_venue are the supported destinations with subtype evidence retained. AWS dropped to retain one Amazon L3; PG&E/Con Edison gas recipes replaced by explicitly electric events within family budgets. Kindle and DigitalOcean use verified USD points, no invented CAD conversion. Delivery floors and transport fares are authored plausibility assumptions, not current mandatory platform policies/tariffs.','',
      'First source-only preparation attempt found a Rogers identity conflict and utility dilution; archived outside the release before any shards/baselines. The final attempt drops incompatible Rogers retail sources and compresses repeated physical event allocations by 0.90 with source/coverage floors. Existing direct digital/fare populations above 2000 are inherited exceptions to the new-family cap and receive no additions. Source-only preflight passed before rendering.','',
      'A partial render was interrupted by KeyboardInterrupt after 25,000 parents; archived outside the release. The clean restart preserved exact frozen parents/selection. Before restarting, subscription billing geography and new transport provenance markers were clarified; generator code hashes resnapshotted before any completed build, baseline or review sample. See reports/restart.json.','',
      'A subsequent source-only coverage check found cloud_hosting would have no train provider after omitting AWS. The partial restart was stopped before completed metrics/samples, and a free Akamai/Linode identity received 2000 sourced Nanode USD 5.00 full-month recipes, within the new-family cap. Existing physical/DigitalOcean ownership was not moved. A console interruption during metadata freezing was recovered from intact archived parents; final parent writes use staging/atomic replacement. Final detached controller reran source preflight and rendering. See cloud_coverage_fix.json and contracts/subscription_providers.json.','',
      'The detached Linux controller was also interrupted. The final build ran in a separate hidden Windows wsl.exe process, retaining identical frozen data policies. Its partial predecessor is archived as categorizer-v4.3-shared-console-interruption outside the release. catv43_author.py is a one-time adapter: do not rerun it over final reviewed source files.','',
      'Local Python 3.12.14 builds/diagnostics/capped baselines were explicitly authorized on Humza-Desktop. Our heavy jobs ran serially alongside the concurrent sibling, with native thread cap four. No new unit tests, full-project validation, private input, PDF/OCR, containers/services, dependency changes or production training. Places DB not mutated or rescanned. Public transport/provider names and subscription prices read; no gated sources or uploads beyond Git pushes.','',
      'A prior Q6 review read all 240 rows and flagged ten plausibility concerns. These prompted universal source-policy fixes before the final rebuild, plus a source-chain parent cap and explicit transport/delivery amount unions after structural readback failures. This deviates from the registered no-content-informed-tuning procedure: section 5 is identical, but all five evaluation slices are content-informed development diagnostics and have lost untouched-final-holdout status. The final Q6 and independent R6b draws are separate; independent R6b was never read or judged. See development_review_receipt.json.','',
      'A second 240-row development review flagged seven source-name/instruction-provider concerns, prompting 316 source exclusions. A third draw flagged three concerns: bare taxonomy names, Bitcoin ATM tenants and unsupported warehouse membership. The final ontology-wide generic-name/ATM/warehouse evidence pass excludes another 52 parents (368 across the two source-only passes), preserving retained labels and event counts. Hash-verified provisional row bodies are rescored against a rebuilt train-only index, and the selected subset is independently reconstructed from final frozen parents. See final_name_exclusions.json and frozen_splits.json reuse_rendered_shards. No baseline scores chose these exclusions.','',
      'All automatic passes are dataset-only measurements, not independent label precision or real-bank accuracy. Final informational Q6 concerns are in self_review.json and do not satisfy R6b. No changes follow the final draw. Weak-label and source-pool limitations remain; independent acceptance is pending.','']
    (HERE/'CATV43_NOTES.md').write_text('\n'.join(lines),encoding='utf-8')
    write(OUT/'reports/handoff.json',{'python':platform.python_version(),'packages':{k:metadata.version(k) for k in ('scikit-learn','numpy','scipy','pyyaml','rapidfuzz')},
      'native_thread_environment':{k:os.environ.get(k) for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')},
      'branch':branch,'head':head,'preserved_and_frozen_checks':checks,'publication':pub,'independent_review':'pending',
      'code_sha256':{p.name:sha(p) for p in HERE.glob('catv43*.py')},'notes_sha256':sha(HERE/'CATV43_NOTES.md')})
    files=[OUT/'frozen_splits.json',OUT/'sources.json',OUT/'merchant_parents.jsonl',OUT/'nonmerchant_parents.jsonl',OUT/'train_visible.sqlite']
    files+=sorted((OUT/'contracts').glob('*'))+sorted((OUT/'reports').glob('*'))
    write(OUT/'reports/artifact_hashes.json',{str(p.relative_to(OUT)):sha(p) for p in files if p.is_file() and p.name!='artifact_hashes.json'})
    print('HANDOFF',json.dumps({'rows':q['rows_per_split'],'checks':checks,'publication':pub,'gates':{k:v['status'] for k,v in q['gates'].items()}}),flush=True)

if __name__=='__main__':main()
