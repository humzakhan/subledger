"""Final local receipts after the two authorized documentation pushes."""
from catv41_common import *
from catv41_publication import section5
import subprocess

REG='f5a70461ef98ff75ce9718613d4cdf8b76004f29'
RESULT='5abdc2bdf524069dabed7f7d17d8cdcf9d92b74d'
REL='planning/plans/2026-10-27-categorizer-dataset-v4-1.md'

def blob(rev: str,path: str) -> bytes:
    return subprocess.check_output(['git','-C',str(HERE.parent.parent),'show',rev+':'+path])

def main():
    registered=blob(REG,REL);published=blob(RESULT,REL)
    if section5(registered)!=section5(published):raise ValueError('published section 5 changed')
    appends={}
    for path in ('notebook/timeline.md','notebook/what-failed.md'):
        before=blob(REG,path);after=blob(RESULT,path)
        if not after.startswith(before):raise ValueError('published notebook prefix changed')
        appends[path]={'preserved_git_blob_prefix_bytes':len(before),'appended_bytes':len(after)-len(before)}
    q=json.loads((OUT/'reports/quality.json').read_text());b=json.loads((OUT/'reports/baselines.json').read_text())
    notes=f'''# Categorizer v4.1 handoff

**Overall FAIL: R6.** Built {sum(q['rows_per_split'].values()):,} rows in
F:/projects/finance-models-data/synthetic/categorizer-v4.1/. V4 payloads untouched.
Q1–Q8 and R1–R5 PASS. Initial self-review 40/240 (16.67%); one required additional
VAL/integrity pass; final actual self-review 27/240 (11.25%) FAIL. All reasons in
reports/review_sample.md and reports/initial/review_sample.md. No further changes
follow the final review. Neither sample is independent human gold.

Registration pushed: {REG}
Results pushed: {RESULT}
Remote main confirmed by git ls-remote as the results SHA. Both commits carry
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>. Only the plan and append-only
notebook documents were committed. Experiment branch has no new commit.
Published section 5 is byte-identical; notebook Git-blob prefixes preserved.

Seed 202610275; physical/household assignment lineage 202610274. Fixed v4 caps and
TF-IDF/liblinear settings: 120k train, 10k evaluation/split; no parameter search,
no saved production model. Train majority {b['majority']['train']['rate']:.6%},
versus v4 3.623649%. Per-row character scores improve while macro-L3 falls in
four of five evaluation splits. Full row/macro/L1/L2/L3/shuffle comparisons:
reports/baseline_comparison.csv and baselines.json.

Contracts: l3_weights.csv (public StatCan/BLS aggregates plus authored ticket and
allocation assumptions), mapped payability/confidence >=0.8, keyword contradictions,
per-L2 processors with chain/L3 restrictions, all 338 per-L3 bookkeeping rules.
311 bookkeeping leaves are flagged uncertain; all routes require context and have
personal/non-deductible defaults. These are experimental contracts, not tax advice.
8,000 authored government/tax rows cover CA federal, QC/ON/BC/AB, US federal/CA/NY/MA.

Ten visible descriptor profiles/place; <=1000 fictional events/place and <=2000
events/chain. Source-availability resampling preserves whole-place groups; repeated
texts are not independent merchants. Explicit subscription/fare recipes use whole
provider families and compatible households. Shared Amazon AWS/Kindle family stays
together. Direct lookup knowledge is filtered to train parents. No bank credentials,
real transactions, private PDFs, gated acquisition or new places acquisition.

Implementation reuses catv4_common, catv4_prepare.brands_contract, the v4 builder,
PlacesLookup and the unchanged baseline settings. catv41_adapt.py authors v4.1
copies. The direct identity completion preserves the verified physical index,
physical contracts and full physical prediction pass; it exactly replaces all
affected direct scores, checks legacy predictions unchanged and rescored affected
physical-transit macro components. The entire final export has a fresh 1% rerender
(16,942 rows, 70 identical shard hashes). Proof: direct_identity_completion.json.

Temporary v4 comparison links were removed. Native task staging/initial populations
remain under /home/humza/tickmark-train/categorizer-v4.1/ for audit; v4.1 release
artifacts are in the F: root above. Source/code hashes and manifests are local.
The temporary publication worktree is removed after publication.

Only authorized Humza-Desktop Python builds, dataset diagnostics and capped sanity
fits ran, with <=2 heavy processes and native threads capped at four. Python
3.12.14; no dependency changes, unit tests, full-project validation, PDF/OCR,
production model, services or private input. Source category noise, address-only
merchant names and incorrect supplier/health/service labels remain; R6 is not
accepted. All catv41_*.py files and this note remain uncommitted.
'''
    (HERE/'CATV41_NOTES.md').write_text(notes,encoding='utf-8')
    write(OUT/'reports/publication.json',{'registration_commit':REG,'results_commit':RESULT,
      'remote_main_observed_via_windows_git_ls_remote':RESULT,'section5_identical_in_git_blobs':True,
      'section5_sha256':hashlib.sha256(section5(registered)).hexdigest(),'append_only_git_receipts':appends,
      'notes_sha256':sha(HERE/'CATV41_NOTES.md'),'current_handoff_code_sha256':{p.name:sha(p) for p in HERE.glob('catv41*.py')},
      'v4_quality_sha256':sha(V4/'reports/quality.json'),'v4_shards_manifest_sha256':sha(V4/'reports/shard_sha256.json')})
    files={p.relative_to(OUT).as_posix():{'sha256':sha(p),'bytes':p.stat().st_size}
      for p in sorted(OUT.rglob('*')) if p.is_file() and not p.is_symlink() and p.name!='artifacts.json'}
    write(OUT/'reports/artifacts.json',{'files':files,'payload_bytes':sum(v['bytes'] for v in files.values()),'excludes_itself_and_symlinks':True})
    print('HANDOFF',REG,RESULT,'section5 unchanged, notebook prefixes preserved',flush=True)

if __name__=='__main__':main()
