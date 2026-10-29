"""Markdown leaderboard with source caveats and complete slice tables."""
from pathlib import Path
from .common import DEFAULT, REPO, guard, read, verify


def report(root: Path = DEFAULT) -> dict:
    manifest = verify(root)
    scores = read(guard(root/'scores.json')) if (root/'scores.json').exists() else {}
    lines = ['# bench-v1', '', 'Stub runs are plumbing evidence only and are excluded below. Empty leaderboard means no production results.', '',
        '| Model | Set | Status | Completed | Errors | Test | Unseen layout | Headline split macro / cat L3 | Row recall | Row precision | Hallucination | Strict JSON | Extracted JSON | Mean seconds/example | USD |',
        '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    details = []
    for key,result in sorted(scores.items()):
        if read(guard(root/'runs'/(key+'.meta.json')))['stub']: continue
        all_metrics = result['slices']['all']
        complete = result['completed']==result['total']
        def split_score(split: str):
            return result['slices'].get('split='+split,{}).get('field_exact',{}).get('value','N/A')
        headline = result['headline_split_macro'] if result['set']!='cat' else all_metrics['l3_accuracy']['value']
        diagnostic = ' | '.join(str(all_metrics.get(k, {}).get('value', 'N/A')) for k in ('row_recall','row_precision','hallucination_rate','strict_json_valid','extracted_json_valid'))
        lines.append(f"| {result['model']} | {result['set']} | {'complete' if complete else 'INCOMPLETE: unranked'} | {result['completed']}/{result['total']} | {result['errors']} | {split_score('test')} | {split_score('test_unseen_layout')} | {headline if complete else 'suppressed'} | {diagnostic} | {result['latency_s']:.3f} | {result['cost_usd']} |")
        details.extend(['',f"## {key}",'','| Slice | Metric | Value | 95% CI | N |','| --- | --- | --- | --- | --- |'])
        for slice_name,metrics in result['slices'].items():
            for metric,entry in metrics.items():
                value = f"{entry['value']:.4f}" if entry['value'] is not None else 'N/A'
                details.append(f"| {slice_name} | {metric} | {value} | {entry['ci95']} | {entry['n']} |")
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
        'Unseen-layout evidence comes from only two families. Both extraction few-shots come from one EN PDF layout; categorization uses no few-shots. Layout and language are correlated. Correlated examples are grouped by statement or repetition group for bootstrap intervals. '
        'Intervals use 400 clustered percentile resamples (200 for macro-F1); small groups yield unstable intervals. '
        'Unavailable hallucination metrics have null values and zero eligible examples, never passes. '
        'Hallucination is a normalized value substring diagnostic, not semantic entailment; QA and reconciliation answers are excluded. '
        'Null-everywhere baseline is reported above; hallucination is unavailable when no non-null values are emitted, including invalid JSON. Strict JSON validity is separate from extracted-object schema validity. '
        'Non-streaming adapters cannot measure time to first token. Anthropic has no seed setting. '
        'Provider schema support is configured explicitly; prompt mode uses the same schema in the prompt. '
        'Registry identity/license/price evidence is recorded in bench/models.yaml; hosted endpoints were not called. Local tuning and run caveats are in bench/LOCAL_RUNTIME.md.'])
    path = REPO / 'bench/reports/bench-v1.md'
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return {'report':str(path)}
