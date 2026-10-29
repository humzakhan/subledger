"""Write measured handoff without grading the precision sample."""
from catv47_patch import *
def main():
 from catv47_samples import main as draw_samples
 draw_samples()
 from catv47_pilot_gates import main as verify_pilot
 verify_pilot()
 counts=json.loads((OUT/'reports/counts.json').read_text());actions=json.loads((OUT/'reports/actions.json').read_text());g=json.loads((OUT/'reports/gates.json').read_text());execution=json.loads((OUT/'reports/inherited_execution.json').read_text());pres=json.loads((OUT/'reports/frozen_row_readback.json').read_text());baseline=json.loads((OUT/'reports/baselines.json').read_text()) if (OUT/'reports/baselines.json').exists() else {}
 lines=['## 9. Results','','Local incremental patch artifacts are present. This is not dataset acceptance: the new precision sample has no independent WRONG/MINOR judgments.','','| Split | v4.6 | v4.7 | Dropped |','|---|---:|---:|---:|']
 for s,c in sorted(counts.items()):lines.append(f"| {s} | {c['before']} | {c['after']} | {c['before']-c['after']} |")
 lines+=['','| Defect action | Rows |','|---|---:|'];totals=collections.Counter()
 for a in actions.values():totals.update(a)
 for k,n in sorted(totals.items()):lines.append(f'| {k} | {n} |')
 lines+=['','## 10. Expected vs actual','','| Gate | Status |','|---|---|']
 for k,v in sorted(g.items()):lines.append(f"| {k} | {v['status']} |")
 lines+=['','Complete measurements: local reports/gates.json, inherited_execution.json, actions.json, counts.json, contradictions.json, frozen_row_readback.json and b2b_audit.json. Gate errors and historical-contract mismatches remain failures or unresolved, never passes.','','| Split | Character L3 | L3 macro | L2 | L2 macro |','|---|---:|---:|---:|---:|']
 for s,b in baseline.get('char_logistic',{}).items():lines.append(f"| {s} | {b['accuracy_l3']:.6f} | {b['macro_l3']:.6f} | {b['accuracy_l2']:.6f} | {b['macro_l2']:.6f} |")
 lines+=['','Baselines are train-only report diagnostics, with inherited character/shuffle settings, at most four native threads. Changes in population and labels prevent direct causal comparisons with v4.6. Lookup metrics are in reports/lookup.json.','','## 11. Deviations and limitations','','- New furniture_and_home_store leaf is an explicit experimental taxonomy extension because the inherited taxonomy had no furniture/home leaf. The old fixed contract-count gate may therefore fail. Cafe maps to coffee_shop; vehicle_service maps to automotive_service.','','- Official administrative type lists were added through a second val-first drop-only pass; postal mappings use only the three user-supplied aliases. Remaining administrative assertions are conservatively rejected, including cases where the administrative and postal names might coincide. This is not a comprehensive verified postal-city gazetteer.','','- Ambiguous names are dropped rather than rewritten. A remaining burger source-cohort contradiction was resolved by dropping ambiguous non-QSR siblings while retaining explicit QSR labels; reports/cohort_consistency_filter.json records every removed row ID. A full-source-category/chain majority resolves residual mappings; see contradictions.json for retained conflicts. Amount redraws use authored triangular fictional distributions, not empirical spending measurements.','','- Cue-only Qwen audit reads 12 public identity records. It is not human gold. R14 still checks equality with old v4.6 audit labels; requested deterministic leaf corrections retain the original audit evidence and therefore fail that equality. The historical 240-row Q6 review and rerender reproducibility are not falsely inherited as new passes. See inherited_execution.json for all attempted gate stages and exact errors.','','- Repetition cap is five per merchant identity per split. French-QC leaf shares use physical-merchant train rows as their denominator, with +2 percentage points tolerance: comparing this merchant-only slice against all train bank-entry rows reduced the pilot to 44 rows; the explicit conditional denominator retains a viable sample. Final French-QC counts appear in the results table. Drop-only enforcement can reduce coverage and leave older minimum-count and distribution gates failing. Frozen IDs and unrelated-field preservation are independently read back, with original shard hashes.','','- Independent 300-row sample: reports/precision_sample.jsonl, seed 20261028747, 50 per split, no implementation grading. Pilot: reports/pilot_precision_sample.jsonl (100 val rows). Prior reviewed rates: v4.6 WRONG 3.7%, MINOR 9.3%; v4.5 WRONG 1.3%, MINOR 9.3%. Target remains WRONG <=2%, MINOR <=3%.','','- Code and CATV47_NOTES.md remain uncommitted on experiment/statement-trial. No private files, uploads or hosted inference. v4.6 artifacts are read-only inputs.']
 text='\n'.join(lines)+'\n';(Path(__file__).resolve().parent/'CATV47_NOTES.md').write_text('# Categorizer v4.7 handoff\n\n'+text,encoding='utf-8');(OUT/'reports/results.md').write_text(text,encoding='utf-8');(OUT/'reports/datasheet.md').write_text('Public business identities with fictional transactions; weak supervision, not human gold. Source and license records remain inherited in sources.json; no redistribution permission is inferred. Review-informed splits are development diagnostics, not untouched holdouts. Parent v4.6 is immutable.\n\n'+text,encoding='utf-8')
 plan=Path('/mnt/f/projects/fml-catv47-plan/planning/plans/2026-10-28-categorizer-dataset-v4-7.md');prefix=plan.read_text(encoding='utf-8-sig').split('## 9. Results')[0];plan.write_text(prefix+'\n'+text,encoding='utf-8-sig')
 dump(OUT/'reports/code_sha256.json',{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).resolve().parent.glob('catv47_*.py')})
 receipt=json.loads((OUT/'reports/patch_receipt.json').read_text());receipt.update(contract_version='catv47-patch-1',contract_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'contracts').iterdir() if p.is_file()},rows=counts,final_shards=json.loads((OUT/'reports/shard_sha256.json').read_text()),parent_shards_report_sha256=hashlib.sha256((OUT/'reports/parent_shard_sha256.json').read_bytes()).hexdigest(),precision_sample_sha256=hashlib.sha256((OUT/'reports/precision_sample.jsonl').read_bytes()).hexdigest(),code_sha256=json.loads((OUT/'reports/code_sha256.json').read_text()));dump(OUT/'reports/patch_receipt.json',receipt)
 print('HANDOFF',counts,{k:v['status'] for k,v in g.items()},execution,flush=True)
if __name__=='__main__':main()









