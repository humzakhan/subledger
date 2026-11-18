"""Compact S3 pilot report with paired ledger bootstrap comparisons."""
import json
from datetime import datetime
from pathlib import Path
from experiments.opencat.eval.score import load_episodes,load_predictions,without_replicates
from experiments.opencat.eval.metrics import metric_values
from experiments.opencat.eval.bootstrap import Prepared,paired_metrics
from experiments.opencat.prompt_version import receipt
ROOT=Path('F:/projects/finance-models-data/opencat')

def write(pilots):
    episodes=load_episodes(ROOT/'edev-v1/select/episodes.jsonl')
    predictions=[]
    for p in pilots:
        systems=load_predictions([Path(p['predictions'])],episodes)
        pred=next(iter(systems.values()))
        if len(pred)!=5120:raise ValueError('Full select scoring required')
        predictions.append(pred)
    slices={'all':episodes,'k0':[e for e in episodes if e['k']==0],
      'canonical':[e for e in episodes if e['taxonomy_id'] in ('guide23-v1','schedc-v1','t2125-v1')],
      'native':[e for e in episodes if e['taxonomy_id'] not in ('guide23-v1','schedc-v1','t2125-v1')],
      'original':[e for e in episodes if not e['rename_of']], 'renamed':[e for e in episodes if e['rename_of']]}
    for field in ('taxonomy_id','source'):
        for value in sorted({e[field] for e in episodes}):slices[value]=[e for e in episodes if e[field]==value]
    prepared=[Prepared(episodes,p) for p in predictions]
    results=[]
    for i,p in enumerate(pilots):
        values={name:metric_values(rows,predictions[i],episodes) for name,rows in slices.items()}
        comparisons={name:paired_metrics(rows,prepared[i],prepared[0],pair_context=episodes,seed=20261116) for name,rows in slices.items()}
        delta=comparisons['all']['top1'];rename=comparisons['all']['rename_robustness']['point_estimate']
        verdict='comparator' if i==0 else 'provisional keep' if delta['point_estimate']>=.01 and delta['ci90'][0]>0 and rename<=.01 else 'drop'
        results.append(dict(**p,values=values,comparisons=without_replicates(comparisons),verdict=verdict))
    lines=['# S3 batch 1: prompt-v2','',
      'Round 1: P0 OOM at 384/275,000 pairs; its resumed attempt also OOM.',
      'Round 2: cancelled; no completed pilot or statistical verdict.',
      'Neither round produced a completed comparator or statistical keep/drop evidence.','',
      'Swap verification: 4998/5120 select directions are money out (exact negative share); 1000/1000 mix pairs match episode re-renders, one swap each.',
      'Public data only. E-test/E-dev-calib untouched. No commits, pushes, new tests or full validation suite.',
      'All rates below are percentages; differences are percentage points, paired CI90 clustered by ledger (2,000 draws, seed 20261116).',
      'Keep requires all top-1 delta >=1 pp, CI90 lower >0, rename drop increase <=1 pp. Independent R1-dev veto remains pending.','',
      'P0: default negatives/descriptions on; L1: descriptions off in training and scoring; L2a: uniform same-list random negatives; L2b: lexical-confusable negatives.','',
      '| Pilot | Top-1 all / k0 | Delta all [CI90] | Rename drop | Pairs | Train wall / score seconds | Final loss | Peak GiB allocated / reserved | Verdict |',
      '|---|---:|---|---:|---:|---:|---:|---|---|']
    for p in results:
        v=p['values'];d=p['comparisons']['all']['top1'];r=p['receipt']
        lines.append(f"| {p['name']} | {100*v['all']['top1']['value']:.2f} / {100*v['k0']['top1']['value']:.2f} | {100*d['point_estimate']:+.2f} [{100*d['ci90'][0]:+.2f},{100*d['ci90'][1]:+.2f}] | {100*v['all']['rename_robustness']['value']:.2f} | {r['total_pairs']} | {r['process_wall_seconds']:.1f} / {json.loads(Path(p['predictions']).with_suffix('.metadata.json').read_text(encoding='utf-8'))['seconds']:.1f} | {r['final_loss']:.6f} | {r['peak_vram_allocated_bytes']/2**30:.3f} / {r['peak_vram_reserved_bytes']/2**30:.3f} | {p['verdict']} |")
    lines+=['','| Pilot | Slice | Top-1 | R@3 | Delta top-1 [CI90] | Delta R@3 [CI90] |','|---|---|---:|---:|---|---|']
    for p in results:
        for name,v in p['values'].items():
            ds=p['comparisons'][name]
            def delta(k):
                d=ds[k];return f"{100*d['point_estimate']:+.2f} [{100*d['ci90'][0]:+.2f},{100*d['ci90'][1]:+.2f}]"
            lines.append(f"| {p['name']} | {name} | {100*v['top1']['value']:.2f} | {100*v['top3']['value']:.2f} | {delta('top1')} | {delta('top3')} |")
    lines+=['','Settings: bf16 0.6B; r16/alpha32, seven projections, AdamW LR 0.0002; 512 max tokens; 9 GiB cap; checkpointing on.',
      'Scoring uses candidate batches of 16, max 512 tokens, for every 0.6B arm.',
      'Optimizer steps use 16 pairs, split at the padded-token budget; the final step has 8 pairs to reach exactly 275,000. BCE is normalized per pair.',
      'Final loss is mean BCE on the final 8-pair optimizer step.',
      'L2b uses highest lexical overlap, with seeded ties filling fixed group sizes.',
      'Calibration: 7,296 pairs in 623.1 wall seconds, 2.208 GiB allocated / 2.607 GiB reserved peak. All four pilots completed without OOM.',
      'Mix order is preserved. Calibration is discarded; settings and peak are in runs/s3-v2-settings.json.','Prompt contract: `'+json.dumps(receipt())+'`.','', 'Adapters:']
    lines += [f"- {p['name']}: `{p['adapter']}` (token budget {p['token_budget']})." for p in results]
    lines+=['','Historical round-1 adapter remains at `F:/projects/finance-models-data/opencat/runs/s3-p0/checkpoint/`.', 'Full machine-readable statistics: `F:/projects/finance-models-data/opencat/runs/s3-v2-results.json`. Process wall times include manifest verification and model loading; score timing includes model loading but excludes module import. CPU eval is separate.']
    if len(lines)>150:raise ValueError('Report exceeds 150 lines')
    Path('reports/opencat/s3-pilots.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    (ROOT/'runs/s3-v2-results.json').write_text(json.dumps(results,indent=2))
    with Path('notebook/timeline.md').open('a',encoding='utf-8') as f:
        f.write('\n### '+datetime.now().astimezone().date().isoformat()+' S3 prompt-v2 pilot '+results[-1]['name']+'\n\nCompleted 275,000 public mix pairs and full 5,120-episode E-dev-select scoring. Verdict: '+results[-1]['verdict']+'. See reports/opencat/s3-pilots.md; independent R1-dev veto pending.\n')
