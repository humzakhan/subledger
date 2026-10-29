"""Prepare reviewable main-worktree documents from measured local receipts only.

Does not commit, push, or inspect the independent precision sample contents.
"""
from pathlib import Path
import csv
import hashlib
import json
import os

DRIVE=Path('F:/') if os.name=='nt' else Path('/mnt/f')
OUT=DRIVE/'projects/finance-models-data/synthetic/categorizer-v4.5'
WORKTREE=DRIVE/'projects/fml-catv45-publication'
HERE=Path(__file__).resolve().parent

def read(name: str) -> dict:
    return json.loads((OUT/name).read_text(encoding='utf-8'))

def table(gates: dict) -> str:
    lines=['| Gate | Measured result | Verdict |','|---|---|---|']
    for key,value in gates.items():
        lines.append('| '+key+' | '+json.dumps(value['value'],ensure_ascii=False).replace('|','/')+' | '+value['status']+' |')
    return '\n'.join(lines)

def append(path: Path,text: str) -> None:
    old=path.read_bytes();nl='\r\n' if b'\r\n' in old else '\n'
    with path.open('ab') as f:f.write(text.replace('\n',nl).encode('utf-8'))

def main() -> None:
    q=read('reports/quality.json');a=read('reports/llm_audit.json');new=read('reports/v45_new_gates.json');review=read('reports/self_review.json')
    sample=read('reports/precision_sample_receipt.json');base=read('reports/baselines.json');rep=read('reports/reproducibility.json');preserve=read('reports/preservation.json')
    if not review.get('agent_read_complete') or review['sample_rows']!=240:raise ValueError('actual Q6 read required before publication')
    if sample['rows']!=300 or any(n!=50 for n in sample['per_split'].values()):raise ValueError('precision draw incomplete')
    if not all(preserve.values()):raise ValueError('parent preservation failure')
    pilot=read('audit/pilot.json');prefix=read('audit/pilot_prefix.json');compact=read('audit/pilot_compact.json');run=read('audit/run.json');capacity=read('reports/capacity_restoration.json')
    rows='\n'.join(['| Split | Rows |','|---|---:|',*(f'| {s} | {n} |' for s,n in sorted(q['rows_per_split'].items()))])
    comparisons=list(csv.DictReader((OUT/'reports/baseline_comparison.csv').open(encoding='utf-8')))
    bt=['| Split | Model | v4.3 L3 row / macro; L2 row / macro | v4.5 L3 row / macro; L2 row / macro |','|---|---|---|---|']
    def score(r: dict,v: str) -> str:
        return ' / '.join(f"{float(r[v+'_'+k]):.6f}" for k in ('accuracy_l3','macro_l3'))+'; '+' / '.join(f"{float(r[v+'_'+k]):.6f}" for k in ('accuracy_l2','macro_l2'))
    for r in comparisons:bt.append(f"| {r['split']} | {r['model']} | {score(r,'v43')} | {score(r,'v45')} |")
    counts={k:v for k,v in new['audit_verdict_counts'].items() if not k.startswith('l3:') or k=='l3:DROP'}
    results=f'''## 9. Results

**Not accepted: independent R6b WRONG/MINOR measurements are missing (FAIL).** The implementation agent did not read or judge precision_sample.jsonl. The parent owns that review.

Registration `256c3ea` pushed before implementation/build. Seed 202610279, assignment lineage 202610274. Output `F:/projects/finance-models-data/synthetic/categorizer-v4.5/`. Local WSL Python 3.12.14. One local Qwen server (four slots) during audit; after releasing it, at most two independent CPU measurements at once, alongside the sibling v3.2 build. No new unit tests, full-project validation, private data, hosted inference or places DB scan/mutation. Experiment scripts and CATV45_NOTES.md remain uncommitted. V4.3/v4.4 preservation: `{json.dumps(preserve,sort_keys=True)}`.

Built {sum(q['rows_per_split'].values()):,} rows from {a['retained_merchant_parents']:,} retained physical source parents and {a['retained_nonmerchant_parents']:,} nonmerchant recipe parents. Repeated events are not independent merchants.

{rows}

### Local merchant audit

Qwen3.5-9B Q4_K_M, SHA256 `{a['model']['sha256']}`, prompt `{a['model']['prompt_version']}`, temperature zero. No exemptions. {new['gates']['R16']['value']['valid_audited']:,}/{new['gates']['R16']['value']['expected']:,} distinct post-rule input identities have valid JSON. Every emitted merchant event references a valid, payable, applied verdict. Same-L2 siblings only; non-payable/DROP removed; clean names accepted only as original token subsequences. The taxonomy supplies labels and source aliases rather than separate prose descriptions; those exact YAML fields are in every sibling prompt. Inherited 338 bookkeeping rules remain; 324 active leaves exclude 14 ancestor entries.

First 500: {pilot['seconds']:.3f}s, {pilot['identities_per_second']:.4f}/s. Prefix pilot 500: {prefix['seconds']:.3f}s, {prefix['identities_per_second']:.4f}/s. Final ordinary/compact pilot 500: {compact['seconds']:.3f}s, {compact['identities_per_second']:.4f}/s. Final resumed phase: {run['queried']:,} newly queried, {run['cached_at_start']:,} already cached, {run['seconds']:.3f}s, {run['identities_per_second']:.4f}/s. Earlier pilots/paused phases are separately recorded in audit/. Their completed decisions were retained. These are operational throughput measurements under a shared local workload, not paired model-quality comparisons.

Per-identity verdict/action counts: `{json.dumps(counts,sort_keys=True)}`. Full per-L3 counts: reports/v45_new_gates.json. Source exclusions/relabels and identity conflicts: reports/llm_audit.json. Per-leaf/tier Decimal ticket intervals and typical-ticket scaling: contracts/tickets.json; floor effects: `{json.dumps(new['ticket_floor_effects'],sort_keys=True)}`. Exact provider prices and region-correct fare/pass/reload contracts remain separate.

### Baselines

Full-population train-only lookup; unchanged capped character TF-IDF/logistic and shuffled-label control (120k train, 10k/evaluation, char 3-5, 20k features, liblinear one-vs-rest, four native threads, no search or saved model). Macro values average recalls over observed truth classes. Populations differ; this is synthetic development evidence, not matched real-bank accuracy or untouched holdouts.

{chr(10).join(bt)}

### Reviews and deterministic reconstruction

Q6 informational self-review: all {review['sample_rows']} separate rows actually read, {len(review['unrealistic'])} flagged ({review['unrealistic_rate']:.4%}); complete records in reports/self_review.json. Q6 cannot satisfy R6b. No generation policy changes follow this final read.

Independent precision sample: `F:/projects/finance-models-data/synthetic/categorizer-v4.5/reports/precision_sample.jsonl`, {sample['rows']} merchant events, 50/split, with amount/currency/path/provenance; SHA256 `{sample['sha256']}`. WRONG and MINOR remain unmeasured. Target <=2% WRONG and <=3% MINOR.

Independent deterministic 1% reconstruction: {sum(rep['subset_counts'].values()):,} rows, {len(rep['first'])} shard hashes, identical={rep['identical']}. Audit caches are frozen evidence; this does not claim bitwise LLM/GPU reproducibility.

## 10. Expected vs actual

{table(q['gates'])}

## 11. Deviations and follow-ups

- V4.3 is the frozen parent/policy basis. V4.4 explicit_l3_contract was not reused. Operating regions, nonconsumer scope, listing cleanup, whole-chain diversity and fare products were retained as separate, reviewable pieces.
- Ordinary, prefix-cached, bundled-MTP and compact-output execution layouts were measured before selecting ordinary compact decoding for comparable speed with lower GPU memory use. All completed decisions use the same main model, audit instructions and output-value schema; request hashes/layout/decoder provenance are recorded. No hosted inference or exemptions.
- Scope/leaf guards, direct-provider ownership protection and authored leaf/tier amount intervals were frozen before the first emitted row or baseline. Repetition allocation was revised after structural readback as disclosed below. All initial post-rule identities remained audited. No precision-sample-content tuning.
- Source preflight attempt 1 had 60 held chains, zero nonleaf parents and general-retail frequency 31.76% below the unchanged target (limit 30%). It stopped before any rendered row or score. The inherited capacity policy restored bounded events only on already-audited train parents: `{json.dumps(capacity,sort_keys=True)}`. Labels, identity partitions, evaluation budgets and target weights stayed fixed. The failed source attempt is archived in attempts/preflight-1/; final source preflight is separately recorded.
- A second source-only coverage forecast had 124/133 accepted L3s at 200 train rows (93.23%). The inherited train-floor policy restored only existing audited train parents, with a 220-row buffer for descriptor exclusions. Six leaves have no surviving train parent and remain explicit shortfalls; evaluation identities were not moved to fill them. Both source attempts precede all rendered rows, baselines and review draws.
- First full readback found 25 listing-pattern matches from five model name edits that reintroduced a vertical-bar delimiter, plus one missing zero-count veto-ledger entry. The edits were rejected in favor of the already-cleaned source display and the ledger was made explicit. The first render/receipts are archived in attempts/render-1/. No baseline fit had run; the independent precision draw was not read or judged. An earlier partial informational Q6 read did not choose these mechanical corrections. Final Q6 was read against the final build.
- A later structural check found that missing chain IDs let a repeated normalized payee escape the chain cap (7/105 French rows). R18 was strengthened to include conservative normalized-payee fallback groups. A fixed 10,000-event French physical quota uses only already-audited parents, exact 1% place/3% group bounds and ten designs per retained source. No identity was moved between splits or added from outside the frozen pool. Counts remain repeated fictional events, not 10,000 independent merchants. Earlier baseline work was not used to select these constraints; final population baselines were rerun.
- Aggregation of the next build exposed Q2: extra chain holdouts shared 235 city groups with train. That population, completed baselines and informational read are archived in attempts/render-3/. Shared-city held branches were dropped, then complete audited evaluation identity components outside training cities were assigned to the chain slice. A source-only retry stopped at the bounded allocator's convergence limit: its conservative 0.9%/2.8% margins were infeasible for the sparse chain support. The same capacity-checked exact 1%/3% physical quota used for French is applied to held chains, with 10,000 fictional events and no fabricated identities. No training identity/city, merchant label/name or ticket interval was selected from scores or Q6 flags. Source city-overlap preflight and the pipeline's pre-baseline leakage stop are now explicit. Final measurements and Q6 were repeated after this structural correction. Full partition accounting: reports/chain_city_isolation.json and reports/chain_quota.json.
- Evaluations are content-informed development diagnostics because prior v4.3/v4.4 reviews informed this revision. No untouched-holdout claim. Source scarcity, drops and class-floor effects remain visible in local reports.
- R6b is FAIL until the parent independently measures WRONG and MINOR. Q6 flags remain informational; model/schema validity is not human gold. Any other failing gate is listed above without relaxation. No new tests or full-project validation were run.
'''
    plan=WORKTREE/'planning/plans/2026-10-28-categorizer-dataset-v4-5.md';old=plan.read_bytes();prefix_bytes=old.split(b'## 9.')[0]
    prefix_bytes=prefix_bytes.replace(b'- Status: pre-registered',b'- Status: results recorded; R6b FAIL pending independent measurement')
    nl='\r\n' if b'\r\n' in old else '\n';plan.write_bytes(prefix_bytes+results.replace('\n',nl).encode('utf-8'))
    marker='## 2026-10-28: v4.5 measured results'
    for filename,text in [('what-failed.md',f'Rules whack-a-mole -> local per-identity audit remains a precision hypothesis until parent R6b review. V4.4 independently failed (13/300 WRONG, 19 MINOR). V4.5 has {new["gates"]["R16"]["value"]["valid_audited"]:,} schema-valid audited identities, but independent WRONG/MINOR rates are missing: FAIL.'),('techniques.md',f'V4.5 local Qwen9B audit: {new["gates"]["R16"]["value"]["valid_audited"]:,} identities, no exemptions, same-L2 decisions, original-token name edits, active-leaf guard and measured repetition caps. First 500 {pilot["identities_per_second"]:.4f}/s; final phase {run["identities_per_second"]:.4f}/s. Frozen source/caches, per-leaf/tier Decimal intervals, explicit fare products, recorded Q6, independent R6b pending.')]:
        path=WORKTREE/'notebook'/filename
        if marker in path.read_text(encoding='utf-8'):raise ValueError('result notebook entry already exists')
        append(path,'\n\n'+marker+'\n\n'+text+' See [v4.5 plan](../planning/plans/2026-10-28-categorizer-dataset-v4-5.md).\n')
    (HERE/'CATV45_NOTES.md').write_text('# Categorizer v4.5 handoff\n\n'+results,encoding='utf-8')
    print('Prepared main-worktree plan/notebook diffs and local notes; review before commit.')

if __name__=='__main__':main()
