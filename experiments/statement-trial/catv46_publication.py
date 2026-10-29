"""Prepare only the requested registered plan results; Git publication separate."""
from catv46_common import *
def main() -> None:
    q=json.loads((OUT/'reports/quality.json').read_text());b=json.loads((OUT/'reports/baselines.json').read_text())
    bad=[k for k,v in q['gates'].items() if not v['pass'] and k not in ('R6b','V46-9')]
    if bad:raise ValueError(('known failures prohibit implementation completion',bad))
    path=HERE.parent.parent/'planning/plans/2026-10-28-categorizer-dataset-v4-6.md'
    raw=path.read_text(encoding='utf-8');prefix=raw.split('## 9. Results')[0]
    prefix=prefix.replace('- Status: pre-registered','- Status: results recorded; independent precision review pending')
    sample=json.loads((OUT/'reports/precision_sample_receipt.json').read_text())
    audit=json.loads((OUT/'audit/run.json').read_text())
    lines=['## 9. Results','','Implementation built and measured; R6b remains pending independent review. No overall dataset acceptance is claimed. Registration 3027cb6 was pushed before code/build work.','',
        'Output: F:/projects/finance-models-data/synthetic/categorizer-v4.6. Experiment code and CATV46_NOTES.md remain uncommitted on experiment/statement-trial. Local WSL Python 3.12.14, Qwen3.5-9B, two inference slots, four native threads, sequential CPU stages. No private data, hosted inference, or new tests.','',
        '| Split | Rows |','|---|---:|',*(f'| {s} | {n} |' for s,n in q['rows_per_split'].items()),'',
        '| Split | Character L3 row | L3 macro | L2 row | L2 macro |','|---|---:|---:|---:|---:|']
    for s,m in b['char_logistic'].items():lines.append(f"| {s} | {m['accuracy_l3']:.6f} | {m['macro_l3']:.6f} | {m['accuracy_l2']:.6f} | {m['macro_l2']:.6f} |")
    lines+=['',"V46-9: **"+q['gates']['V46-9']['status']+"**. User clarified that baseline score is diagnostic, not a quality bar; population-correction evidence may qualify, and an open finding does not block construction. Section 5 is unchanged. Paired evidence: reports/population_paired_measurement.json; label-only and training-label controls: reports/regression_diagnosis.json and training_label_counterfactual.json."]
    pair=json.loads((OUT/'reports/population_paired_measurement.json').read_text())['gate']['value']
    lines+=['','Paired evidence holds the v4.6 model and predictions fixed and applies v4.3 empirical identity-frequency weights to the same shared source places:']
    for split,r in pair.items():
        p=r['identity_pair'];lines.append(f"- {split}: {p['v46_weights_accuracy']:.4%} under v4.6 weights versus {p['v43_weights_accuracy']:.4%} under v4.3 weights; {p['shared_places']} shared places, covering {p['v43_coverage']:.2%} of old rows and {p['v46_coverage']:.2%} of current rows.")
    lines+=['','The paired common-support gap closes/reverses; this does not reconstruct missing identities or prove a full-population counterfactual. L3-frequency shape alone does not close the unseen-chain gap. Label-only controls were insufficient and remain reported rather than presented as the cause.',
        '', 'Q6: local Qwen actually read all 240 separate informational rows and flagged 71 concerns. These unadjudicated model concerns are not an independent WRONG/MINOR rate. All 23 prior v4.5 Q6 concerns have recorded class-level dispositions and passing full-population checks.']
    lines+=['',f"Precision sample: {sample['rows']} rows, 50/split, SHA256 {sample['sha256']}. Implementation did not open or grade it.",'',
        '## 10. Expected vs actual','','| Gate | Verdict | Measurement |','|---|---|---|']
    for k,v in q['gates'].items():lines.append('| '+k+' | '+v['status']+' | '+json.dumps(v['value'],ensure_ascii=False).replace('|','/')+' |')
    lines+=['','## 11. Deviations and follow-ups','',
        '- Registration retained inherited Q/R gates by explicit section 7 reference; its section 5 insertion contains a stray bullet. Section 5 was never edited after registration.',
        '- Source-only retries corrected category consistency, province-qualified borough aliases and canonical city isolation before rendering. Prior-review-informed evaluation slices are development diagnostics, not untouched holdouts.',
        '- Before fitting, concrete readbacks required: frequency repair using existing audited provider events; cap/range intersection; ordinary per-leaf ceilings separated from luxury/furniture ceilings; canonical bound serialization; ambiguous raw-business rejection; grocery-market versus alcohol-only budget handling; corrected hotel/standalone-venue cohorts; and final-operator transit repetition. Failed/partial populations and receipts are archived under attempts/. No precision-sample contents or model scores selected these corrections.',
        '- Four unsupported leaves merge into supported siblings. Family service and event venue instead receive bounded indexed places-DB training support, with local audit required. Supplementary source receipts and permissions are retained locally.',
        '- Exact unchanged v4.5 audit cache records are reused read-only. Changed identity cache and source correction receipts are local; interrupted inference resumes from durable valid entries.',
        '- Under the local-only data-reading constraint, Q6 is an actual separate local Qwen informational read, explicitly attributed to that model rather than falsely claimed as an implementation-agent human read. It cannot satisfy R6b.',
        '- Full-population gates, source/category conflicts, all 23 Q6 dispositions, amount contracts, diversity, train coverage, deterministic reconstruction and matched baseline diagnosis are in reports/. Some inherited report filenames retain v45 for schema compatibility, inside the v4.6 root.',
        '- Independent 300-row WRONG/MINOR review remains the parent’s required next step. No overall completion or acceptance until it passes.']
    result='\n'.join(lines)+'\n';path.write_text(prefix+result,encoding='utf-8')
    (HERE/'CATV46_NOTES.md').write_text('# Categorizer v4.6 handoff\n\n'+result,encoding='utf-8')
    intro='''# Categorizer v4.6

Public business identities and fictional transactions are weak supervision, not reviewed gold or real-bank accuracy. The parent is frozen v4.5, supplemented by bounded indexed public places-DB training sources for family service and event venue. Source URLs, versions, retrieval dates, licenses and inherited permission evidence remain in sources.json, source record fields and contracts. Local construction grants no additional redistribution rights; this dataset is not uploaded.

Amounts are exact Decimal strings in explicit CAD/USD. Per-leaf consumer ceilings and purpose-qualified tiers are authored fictional distributions, not empirical spending or general tariffs. Subscription plans, tax scenarios and fares retain their frozen sourced points. Repeated events are not independent merchants. Parent recipes, derived shards, local audit decisions, baseline predictions and ungraded precision sample remain separate, with frozen parent/contract/code hashes and shard receipts.

Splits are content-informed development diagnostics after prior reviews, not untouched holdouts. Lookup uses train only; capped character and shuffled-label baselines use descriptor text only and save no production model. Local Qwen decisions and informational Q6 are fallible; neither schema validity nor a passing gate makes a label human gold. Independent R6b remains required. See counts.json, corrections.json, category_policy.json, v46_veto_ledger.json and regression_diagnosis.json for dimensions, source decisions, class conflicts and score interpretation.

'''
    (OUT/'reports/datasheet.md').write_text(intro+result,encoding='utf-8')
    print('Publication prepared; review and commit only registered plan.',flush=True)
if __name__=='__main__':main()
