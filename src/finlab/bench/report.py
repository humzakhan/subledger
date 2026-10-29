"""Markdown leaderboard with source caveats and complete slice tables."""
from pathlib import Path
from .common import DEFAULT, REPO, guard, read, verify


def report(root: Path = DEFAULT) -> dict:
    manifest = verify(root)
    scores = read(guard(root/'scores.json')) if (root/'scores.json').exists() else {}
    lines = ['# bench-v1', '', 'Stub runs are plumbing evidence only and are excluded below. Full and core300 have different case mixes; compare models on matching sets. Cat uses the same frozen, seeded, stratified 1,000-row subset for every model. Mean seconds/example sums recorded attempt durations (including retries and configured pacing), divided by unique attempted examples; it is not wall-clock throughput under concurrency.', '',
        '| Model | Set | Status | Completed | Errors | Test | Unseen layout | Headline split macro / cat L3 | Row recall | Row precision | Hallucination | Strict JSON | Extracted JSON | Mean seconds/example | USD |',
        '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    details = []
    for key,result in sorted(scores.items()):
        if read(guard(root/'runs'/(key+'.meta.json')))['stub']: continue
        all_metrics = result['slices']['all']
        complete = result['completed']==result['total']
        ranked = complete and not result.get('partial', False)
        status = 'PARTIAL subset: unranked' if result.get('partial') else ('complete' if complete else 'INCOMPLETE: unranked')
        def split_score(split: str):
            return result['slices'].get('split='+split,{}).get('field_exact',{}).get('value','N/A')
        headline = result['headline_split_macro'] if result['set']!='cat' else all_metrics['l3_accuracy']['value']
        diagnostic = ' | '.join(str(all_metrics.get(k, {}).get('value', 'N/A')) for k in ('row_recall','row_precision','hallucination_rate','strict_json_valid','extracted_json_valid'))
        lines.append(f"| {result['model']} | {result.get('label', result['set'])} | {status} | {result['completed']}/{result['total']} | {result['errors']} | {split_score('test')} | {split_score('test_unseen_layout')} | {headline if ranked else 'suppressed'} | {diagnostic} | {result['latency_s']:.3f} | {result['cost_usd']} (unknown: {result.get('unknown_cost_examples', 0)}) |")
        details.extend(['',f"## {key}",'','| Slice | Metric | Value | 95% CI | N |','| --- | --- | --- | --- | --- |'])
        for slice_name,metrics in result['slices'].items():
            for metric,entry in metrics.items():
                value = f"{entry['value']:.4f}" if entry['value'] is not None else 'N/A'
                details.append(f"| {slice_name} | {metric} | {value} | {entry['ci95']} | {entry['n']} |")
    lines.extend(['', '## Recorded tokens per example', '',
        'Endpoint-reported usage from returned responses, including malformed JSON. Unknown usage is excluded, never replaced with zero. Retry attempts without returned usage are not included. P95 uses nearest rank. Prompt usage includes the full prompt, even when local prefix caching accelerates processing. These are usage measurements, not API price estimates.', '',
        '| Model | Set | Prompt known/missing | Prompt mean / median / P95 | Completion known/missing | Completion mean / median / P95 | Total known prompt / completion |',
        '| --- | --- | --- | --- | --- | --- | --- |'])
    for key, result in sorted(scores.items()):
        if read(guard(root/'runs'/(key+'.meta.json')))['stub']: continue
        usage = result.get('token_usage', {})
        prompt, completion = usage.get('tokens_in', {}), usage.get('tokens_out', {})
        def usage_summary(entry: dict) -> str:
            return ' / '.join(f'{entry[k]:.2f}' if entry.get(k) is not None else 'N/A'
                              for k in ('mean', 'median', 'p95'))
        lines.append(f"| {result['model']} | {result.get('label', result['set'])} | {prompt.get('known_examples', 0)}/{prompt.get('missing_examples', 0)} | {usage_summary(prompt)} | {completion.get('known_examples', 0)}/{completion.get('missing_examples', 0)} | {usage_summary(completion)} | {prompt.get('total', 'N/A')} / {completion.get('total', 'N/A')} |")
    if (root/'openrouter-budget.sqlite').exists():
        from .openrouter import Budget, CAMPAIGN_CAP
        spend = Budget(root).summary()
        lines.extend(['', '## OpenRouter campaign spend', '',
            f'Actual returned usage costs; unresolved attempts retain their full reservation. The shared admission cap is ${CAMPAIGN_CAP} including pending/unknown exposure.', '',
            '| Model | Actual USD | Unresolved attempts | Reserved USD for unresolved attempts |',
            '| --- | --- | --- | --- |'])
        for model, entry in sorted(spend.items()):
            lines.append(f"| {model} | {entry['actual_usd']} | {entry['unknown_attempts']} | {entry['held_usd']} |")
        from decimal import Decimal
        total = sum((Decimal(entry['actual_usd']) for entry in spend.values()), Decimal(0))
        lines.append(f'| TOTAL returned usage | {total} | | |')
        admission = Budget(root).campaign_summary()
        if admission['last_reconciled_key_usage_usd'] is not None:
            lines.append('Last quiescent key debit: $'+admission['last_reconciled_key_usage_usd']+'. Global admission exposure (including subsequent pending attempts): $'+admission['admission_exposure_usd']+'. Original failed-attempt reservations remain in the audit ledger; account-covered unknown costs are not counted twice in global admission. Per-model costs above remain returned-usage totals; individual failed-attempt costs stay unresolved.')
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
        'Registry identity/license/price evidence is recorded in bench/models.yaml; OpenRouter calls, when present, are recorded separately from local runs. Local tuning and run caveats are in bench/LOCAL_RUNTIME.md.'])
    path = REPO / 'bench/reports/bench-v1.md'
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return {'report':str(path)}
