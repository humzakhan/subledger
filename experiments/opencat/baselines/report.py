"""Render scorer values without treating intentional baseline omissions as errors."""
import json
from pathlib import Path

def write_report(folder: Path, target: Path, set_dir: Path = Path('F:/projects/finance-models-data/opencat/edev-v0/select')):
    report = json.loads((folder/'scores/report.json').read_text())
    from experiments.opencat.eval import metrics
    from .common import guard
    episodes = [json.loads(x) for x in (guard(set_dir)/'episodes.jsonl').read_text(encoding='utf-8').splitlines()]
    eligible = {}
    for file in folder.glob('*.jsonl'):
        predictions = [json.loads(x) for x in file.read_text().splitlines() if x.strip()]
        if not predictions: continue
        by_id = {p['episode_id']:p for p in predictions}
        system = predictions[0]['system']
        eligible[system] = {name:metrics.metric_values([e for e in subset if e['episode_id'] in by_id],by_id,pair_context=episodes) for name,subset in metrics.slices(episodes).items()}
    lines = ['# S0d Day-0 baselines', '', 'Public provisional Delaware E-dev-select. Headline = k=0. No training or sealed-test data used.', '',
             'Tables use predicted eligible IDs: TF-IDF excludes native/unseen; 9B uses the frozen 3,000-ID subset. Sample sizes differ. The raw shared-scorer report additionally retains full-set missing-as-wrong values. Use paired shared-ID deltas for comparisons.', '',
             '| System | Slice | n | top-1 | top-3 |', '|---|---|---:|---:|---:|']
    for system, slices in eligible.items():
        for name, values in slices.items():
            if name not in ('all','headline_k0') and not name.startswith('taxonomy:'): continue
            if system == 'tfidf' and name in ('taxonomy:native','taxonomy:unseen'): continue
            lines.append(f"| {system} | {name} | {values['top1']['n']} | {values['top1']['value']} | {values['top3']['value']} |")
    lines += ['', 'Paired ledger-bootstrap CI90 differences use only shared predicted IDs. Each system pair is retained so the best eligible baseline can be assessed on identical rows.', '',
              '| Comparison | Slice | top-1 delta | CI90 |', '|---|---|---:|---|']
    for pair,slices in report['comparisons'].items():
        for name,values in slices.items():
            if name not in ('all','headline_k0') and not name.startswith('taxonomy:'): continue
            x=values['top1']
            lines.append(f"| {pair} | {name} | {x['point_estimate']} | {x['ci90']} |")
    lines += ['', '## Runtime measurements', '']
    for file in folder.glob('*.metadata.json'):
        lines += ['```json',file.read_text().strip(),'```']
    lines += ['', 'Open questions: provisional vendor identity and proxy category mapping remain unaudited; these are government-card results, not small-business evidence. 9B ranking probabilities are unavailable (p_correct=null).']
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text('\n'.join(lines)+'\n',encoding='utf-8')
