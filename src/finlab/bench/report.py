"""Markdown leaderboard with source caveats and complete slice tables."""
from pathlib import Path
from .common import DEFAULT, read, verify


def report(root: Path = DEFAULT) -> dict:
    manifest = verify(root)
    scores = read(root/'scores.json') if (root/'scores.json').exists() else {}
    lines = ['# bench-v1', '', 'Stub runs are plumbing evidence only and are excluded below. Empty leaderboard means no production results.', '',
        '| Model | Set | Completed | Accuracy | Mean seconds/example | USD |',
        '| --- | --- | --- | --- | --- | --- |']
    details = []
    for key,result in sorted(scores.items()):
        if read(root/'runs'/(key+'.meta.json'))['stub']: continue
        all_metrics = result['slices']['all']
        accuracy = all_metrics.get('field_exact',all_metrics.get('l3_accuracy'))['value']
        lines.append(f"| {result['model']} | {result['set']} | {result['completed']}/{result['total']} | {accuracy:.4f} | {result['latency_s']:.3f} | {result['cost_usd']} |")
        details.extend(['',f"## {key}",'','| Slice | Metric | Value | 95% CI | N |','| --- | --- | --- | --- | --- |'])
        for slice_name,metrics in result['slices'].items():
            for metric,entry in metrics.items():
                details.append(f"| {slice_name} | {metric} | {entry['value']:.4f} | {entry['ci95']} | {entry['n']} |")
    lines.extend(details)
    lines.extend(['','## Frozen strata','', '| Set | Joint stratum | Count |', '| --- | --- | --- |'])
    for name, counts in manifest['counts'].items():
        for key, count in counts.items(): lines.append(f'| {name} | {key} | {count} |')
    lines.extend(['','## Sanity check','', '```json',
        __import__('json').dumps(read(root/'sanity.json') if (root/'sanity.json').exists() else {'status':'unrun'},indent=2), '```',
        '', '## Limitations','',
        'All inputs are synthetic. The benchmark uses the same generator as future fine-tune training data. '
        'It measures generator agreement, not real-bank performance. The categorizer labels use weak supervision and prior review informed its test slices. '
        'LLM release review found one omission in 30 examples; capture signs are often illegible. '
        'Layout and language are correlated. Correlated examples are grouped by statement or repetition group for bootstrap intervals. '
        'Intervals use 400 clustered percentile resamples (200 for macro-F1); small groups yield unstable intervals. '
        'Unavailable metrics have no eligible examples and are omitted, never treated as passes. '
        'Hallucination is a normalized value substring diagnostic, not semantic entailment; QA and reconciliation answers are excluded. '
        'Gold endpoint accuracy does not guarantee perfect balance/evidence diagnostics. '
        'Non-streaming adapters cannot measure time to first token. Anthropic has no seed setting. '
        'Provider schema support is configured explicitly; prompt mode uses the same schema in the prompt. '
        'No model IDs, prices or licenses have been verified here.'])
    path = Path('bench/reports/bench-v1.md')
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return {'report':str(path)}
