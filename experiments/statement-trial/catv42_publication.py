"""Publish measured results only; works with Windows Git and stdlib Python."""
from pathlib import Path
import csv
import hashlib
import json
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
WT=ROOT.parent/'fml-catv42-publication'
DATA=Path('F:/projects/finance-models-data/synthetic/categorizer-v4.2')
REL='planning/plans/2026-10-27-categorizer-dataset-v4-2.md'
REG='86061f91a409a4a903d86e4639707d136c533042'
TRAILER='Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'

def run(where: Path,*args: str) -> bytes:
    return subprocess.check_output(['git','-C',str(where),*args])

def read(name: str) -> dict:
    return json.loads((DATA/'reports'/name).read_text(encoding='utf-8'))

def section5(raw: bytes) -> bytes:
    return raw.split(b'## 5.',1)[1].split(b'## 6.',1)[0]

def append(path: Path,text: str) -> dict:
    before=path.read_bytes()
    with path.open('ab') as f:f.write(text.encode('utf-8'))
    assert path.read_bytes().startswith(before)
    return {'preserved_prefix_bytes':len(before),'prefix_sha256':hashlib.sha256(before).hexdigest()}

def publish(receipts: dict, registered: bytes) -> None:
    allowed=[REL,*receipts]
    assert sorted(run(WT,'diff','--name-only').decode().splitlines())==sorted(allowed)
    assert section5((WT/REL).read_text(encoding='utf-8').encode())==section5(registered)
    for name,receipt in receipts.items():
        assert hashlib.sha256((WT/name).read_bytes()[:receipt['preserved_prefix_bytes']]).hexdigest()==receipt['prefix_sha256']
    run(WT,'diff','--check');run(WT,'add',*allowed)
    run(WT,'commit','-m','Record categorizer v4.2 results pending independent precision review','-m',TRAILER)
    run(WT,'fetch','origin','main');run(WT,'rebase','origin/main')
    assert section5(run(WT,'show','HEAD:'+REL))==section5(registered)
    run(WT,'push','origin','HEAD:main')
    sha=run(WT,'rev-parse','HEAD').decode().strip()
    remote=run(ROOT,'ls-remote','origin','refs/heads/main').decode().split()[0]
    assert remote==sha
    (DATA/'reports/publication.json').write_text(json.dumps({'registration':REG,'results':sha,'remote_main_confirmed':remote,
      'section5_identical':True,'notebook_append_receipts':receipts,'authorized_paths':allowed},indent=2)+'\n',encoding='utf-8')
    run(ROOT,'worktree','remove',str(WT))
    print('RESULTS',sha,'REMOTE',remote,'worktree removed')

def main() -> None:
    if '--publish-prepared' in sys.argv:
        draft=read('publication_draft.json')
        publish(draft['notebook_append_receipts'],run(ROOT,'show',REG+':'+REL))
        return
    if WT.exists():raise FileExistsError(WT)
    q=read('quality.json');p=read('precision_audit.json');a=read('readback_audit.json');b=read('baselines.json')
    sample=read('precision_sample_receipt.json');review=read('self_review.json');rep=read('reproducibility.json')
    registered=run(ROOT,'show',REG+':'+REL)
    run(ROOT,'fetch','origin','main');run(ROOT,'worktree','add','--detach',str(WT),'origin/main')
    path=WT/REL;text=path.read_text(encoding='utf-8')
    assert section5(text.encode())==section5(registered)
    if '## 9.' in text:raise RuntimeError('results already present')
    lines=['','---','','## 9. Results (filled after execution)','',
      '**Not accepted. R6b pending independent review.** '+ '; '.join(k+' '+v['status'] for k,v in q['gates'].items())+'.','',
      'Registration `'+REG+'` pushed before v4.2 implementation/build. New output root: `F:/projects/finance-models-data/synthetic/categorizer-v4.2/`. V4/v4.1 untouched; experiment branch has no new commits. Local Python 3.12.14; no dependencies added, unit tests, full-project validation, private input, PDF/OCR, services or production model. At most two heavy processes, four native threads.','',
      f"Emitted {a['rows']:,} rows from {a['selected_source_places']:,} accepted physical source parents plus explicit provider, financial, government and new consumer biller recipes. Physical rows {a['physical_merchant_rows']:,}. Ten physical descriptor designs; <=1000 events/place and <=2000/chain or new biller family. Frequency repeats are not independent businesses.",'',
      '| Split | Rows |','|---|---:|']
    for s,n in q['rows_per_split'].items():lines.append(f'| {s} | {n} |')
    lines+=['','| Acceptance path | Merchant rows |','|---|---:|']
    for k,n in p['acceptance_path_rows'].items():lines.append(f'| {k} | {n} |')
    cov=p['coverage']
    lines+=['',f"Accepted-source L3s with >=200 train rows: {cov['at_200']}/{cov['accepted_source_l3']} ({cov['fraction']:.4%}). Thin: `{json.dumps(cov['thin'],sort_keys=True)}`. Literal v4.1 source denominator: {cov['literal_v41_at_200']}/{cov['literal_v41_source_denominator']}. Retained/absent lists and full path/L3/split counts: `reports/precision_audit.json`.",'',
      '### Baselines','',
      'Fixed v4.1 120k train/10k evaluation caps, character 3-5, 20k features, liblinear one-vs-rest; no search and no saved model. Lookup covers the full emitted population, abstentions incorrect. Macro-L3 averages recalls across observed truth leaves including zero recalls. Different synthetic populations and seed-specific samples prevent interpreting differences as matched real-bank accuracy. L2 shown explicitly; v4.2 macro-L2 is also recorded.','',
      '| Split | Model | v4.1 L3 row / macro / L2 row | v4.2 L3 row / macro / L2 row |','|---|---|---|---|']
    for r in csv.DictReader((DATA/'reports/baseline_comparison.csv').open(encoding='utf-8')):
        def scores(v: str) -> str:return ' / '.join(f"{float(r[v+'_'+m]):.6f}" for m in ('accuracy_l3','macro_l3','accuracy_l2'))
        lines.append(f"| {r['split']} | {r['model']} | {scores('v41')} | {scores('v42')} |")
    lines+=['','Train majority v4.2: '+str(b['majority']['train']['rate'])+'. Full split majorities, shuffled-label controls and sample hashes are in `reports/baselines.json`.','',
      '### Review and provenance','',
      f"R6b sample: {sample['rows']} merchant events, exactly 50 per split, fixed seed {sample['seed']} plus split ordinal; `F:/projects/finance-models-data/synthetic/categorizer-v4.2/reports/precision_sample.jsonl`, SHA-256 `{sample['sha256']}`. The implementation agent did not read or judge this independent sample. Parent reviewer verdict and wrong-rate measurement are pending; this is not a pass.",'',
      f"Separate informational self-review: {len(review['unrealistic'])}/{review['sample_rows']} = {review['unrealistic_rate']:.4%} judged unrealistic, all 240 rows actually read; reasons in `reports/self_review.json`. No label or rendering changes follow this self-review. It does not establish independent label precision.",'',
      f"Independent deterministic 1% rerender: {sum(rep['subset_counts'].values())} rows; {len(rep['first'])} shard hashes; identical={rep['identical']}. Full readback diagnostics and unchanged inherited receipts are local. Authored biller identity sources, accessed 2026-10-27, are listed in `contracts/consumer_billers.json`; they support consumer service identity, not current tariffs or reproduction rights over page text. NSI/Overture/Wikidata and aggregate licenses remain inherited in `sources.json`.",'',
      '## 10. Expected vs actual','','| Gate | Expected | Actual | Verdict |','|---|---|---|---|']
    for k,v in q['gates'].items():lines.append('| '+k+' | '+v['target'].replace('|','/')+' | '+json.dumps(v['value'],ensure_ascii=False).replace('|','/')+' | '+v['status']+' |')
    lines+=['','## 11. Deviations and follow-ups','',
      '- Precision-filtered only frozen v4.1 source candidates rather than collecting new places. Positive evidence rejected most physical source candidates. Coverage therefore describes this accepted candidate pool, not total bank/payment category support. Thin/absent labels remain visible; inherited targets are unchanged.','- Utilities/telecom/insurance use only authored sourced consumer billers. Ambiguous public_utility events are omitted; gas/electric services carry explicit service identifiers and share a provider family. Two inherited municipal water recipes were removed rather than retain unsupported biller provenance; replacement water providers have public payment pages. Government coverage remains measured.','- Retained explicit digital/fare recipes use inherited provider evidence and identity groups, reported separately from the three Overture acceptance paths. They are not promoted to human gold. No test-error-content tuning followed scoring or final samples.','- One preparation attempt stopped on null source category metadata before freezing, and one pre-render attempt stopped when an unbounded chauffeur substring matched a non-taxi name. Both were corrected before any emitted shard or baseline; preserved preparation/native-index attempts remain outside release artifacts. The final chauffeur rule requires taxi L3 plus complete words. Frozen label and split rules were unchanged by that renderer correction. A later partial render was stopped during source identity review: service-qualified biller names needed base-provider aliases to honor inherited NSI components (State Farm/Desjardins and Comcast/Xfinity). The clean final build refreezes biller families against physical owners and shares the 2000-event chain cap. No final sample or baseline outcome prompted these structural corrections. The later readback audit was restarted to compute invariant name vetoes once per source parent instead of once per repeated event; identical row-level accounting and fixed-seed sample logic were retained. No release data or scores were regenerated for that diagnostic optimization.','- Per-L3 amounts are now checked for every emitted row. Generic inherited fictional amounts outside the range table are deterministically regenerated within the table; chauffeured taxi events have a 60-unit minimum. These are authored realism bands, not verified rates.','- Web-scope deviation: the implementation agent also read public State Farm, GEICO and Desjardins consumer insurance pages to source the required insurer list. This exceeded the literal utility/telecom-only web wording; no gated pages, accounts or customer data were accessed. This cannot be undone by the resulting source receipts.\n\n- Independent R6b verdict remains with the parent. Same-L2 high-confidence evidence and confirming keyword polysemy can still miss fine-label errors. Do not accept this release or train a production model from the self-review or automatic gates alone.','',
      'Registered section 5 UTF-8 SHA-256: `'+hashlib.sha256(section5(registered)).hexdigest()+'`.']
    final=text.replace('- Status: registered','- Status: results recorded; independent precision review pending')+'\n'.join(lines)+'\n'
    assert section5(final.encode())==section5(registered)
    path.write_text(final,encoding='utf-8',newline='\n')
    statuses='; '.join(k+' '+v['status'] for k,v in q['gates'].items())
    entry=f"\n\n### 2026-10-27: categorizer v4.2 precision-first build\n- **What:** Built {a['rows']:,} fictional transaction rows from positive merchant evidence and sourced consumer billers; retained {cov['at_200']}/{cov['accepted_source_l3']} accepted L3s at 200 train rows.\n- **Outcome:** {statuses}. Separate self-review {len(review['unrealistic'])}/{review['sample_rows']}; independent 300-row review pending.\n- **Links:** registration `{REG}`; [v4.2 plan](../planning/plans/2026-10-27-categorizer-dataset-v4-2.md); local `F:/projects/finance-models-data/synthetic/categorizer-v4.2/reports/quality.json`. No private content or production training.\n"
    receipts={'notebook/timeline.md':append(WT/'notebook/timeline.md',entry)}
    lesson=f"\n- **2026-10-27 v4.2 precision-first labels.** Frozen v4.1 candidates reduced to {a['selected_source_places']:,} physical parents under brand/keyword/high-confidence evidence with contradiction vetoes. {cov['at_200']}/{cov['accepted_source_l3']} accepted-source leaves reach 200 train events; thin leaves and unchanged frequency-target shortfalls are disclosed. Self-review is informational ({len(review['unrealistic'])}/{review['sample_rows']}); the independent 300-row R6b verdict remains pending. Automatic checks and repeated synthetic events cannot establish precision. See [v4.2 results](../planning/plans/2026-10-27-categorizer-dataset-v4-2.md).\n"
    receipts['notebook/what-failed.md']=append(WT/'notebook/what-failed.md',lesson)
    allowed=[REL,*receipts]
    changed=run(WT,'diff','--name-only').decode().splitlines()
    assert sorted(changed)==sorted(allowed),(changed,allowed)
    run(WT,'diff','--check')
    (DATA/'reports/publication_draft.json').write_text(json.dumps({'registration':REG,'notebook_append_receipts':receipts,'authorized_paths':allowed},indent=2)+'\n',encoding='utf-8')
    if '--prepare-only' in sys.argv:
        print('PREPARED FOR CONCRETE DIFF REVIEW',allowed)
        return
    publish(receipts,registered)

if __name__=='__main__':main()
