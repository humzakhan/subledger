"""Markdown leaderboard with source caveats and complete slice tables."""
from pathlib import Path
from .common import DEFAULT, REPO, guard, read, verify


TIERS = (
    ('Ours - local instruct baselines', ('qwen3.5-4b-instruct','qwen3.5-9b-instruct')),
    ('Size peers - dense <=35B or small-active MoE', ('gpt-oss-20b-openrouter','gpt-oss-120b-openrouter','gemma-4-26b-a4b-openrouter','gemma-4-31b-openrouter','qwen3.8-27b-openrouter')),
    ('Popular closed models - official OpenRouter results', ('gpt-6-luna-openrouter','claude-haiku-5.5-openrouter','claude-sonnet-5.5-openrouter')),
    ('Large references - not size peers', ('deepseek-v4.1-flash-openrouter','glm-5.3-openrouter')),
    ('Frontier-scale references - not peers', ('qwen3.8-2.4t-a95b-openrouter','kimi-k3-openrouter')),
)

def _tier(model: str) -> tuple[int, int]:
    for index, (_, models) in enumerate(TIERS):
        if model in models: return index, models.index(model)
    return len(TIERS), 0


def report(root: Path = DEFAULT) -> dict:
    manifest = verify(root)
    scores = read(guard(root/'scores.json')) if (root/'scores.json').exists() else {}
    lines = ['# bench-v1', '',
        'Use core300 rows for matched extraction comparisons. The local core300 rows reuse existing full-run predictions on exactly the frozen core300 IDs: scoring only, with no new inference. Their tokens and latency come from those full-run examples. Full local results are retained. Cat uses the same seeded, stratified 1,000-row subset (250 per split) for every model.', '',
        'Popular closed-model results are official OpenRouter comparisons. DeepSeek and GLM are large references; Qwen 2.4T is a frontier-scale reference, not a peer. The cancelled Qwen cat run is partial. Kimi and the proposed additional small peers were not run. API inference and balance polling stopped at the final user wrap-up instruction.', '',
        'Mean seconds/example sums recorded attempt durations, including retries and pacing, divided by unique attempted examples; it is not concurrent wall-clock throughput. Partial runs are unranked; diagnostic rates retain the requested-set denominator.', '']
    header = ['| Model | Set | Status | Completed | Errors | Test | Unseen layout | Headline split macro / cat L3 | Row recall | Row precision | Hallucination | Strict JSON | Extracted JSON | Mean seconds/example | USD |',
        '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    details = []
    current_tier = None
    ordered = sorted(scores.items(), key=lambda item: (_tier(item[1]['model']), {'core300':0,'full':1,'cat':2}.get(item[1]['set'],3), item[0]))
    for key,result in ordered:
        source = result.get('source_run',key)
        if read(guard(root/'runs'/(source+'.meta.json')))['stub']: continue
        tier = _tier(result['model'])[0]
        if tier!=current_tier:
            lines.extend(['', '## '+(TIERS[tier][0] if tier<len(TIERS) else 'Other results'), '', *header])
            current_tier = tier
        all_metrics = result['slices']['all']
        complete = result['completed']==result['total']
        ranked = complete and not result.get('partial', False)
        status = 'PARTIAL subset: unranked' if result.get('partial') else ('complete' if complete else 'PARTIAL run: unranked')
        def split_score(split: str):
            return result['slices'].get('split='+split,{}).get('field_exact',{}).get('value','N/A')
        headline = result['headline_split_macro'] if result['set']!='cat' else all_metrics['l3_accuracy']['value']
        headline_ci = result.get('headline_cat_l3_interval' if result['set']=='cat' else 'headline_split_macro_interval')
        if headline_ci and headline_ci.get('ci95') is not None:
            headline = str(headline)+' '+str(headline_ci['ci95'])
        diagnostic = ' | '.join(str(all_metrics.get(k, {}).get('value', 'N/A')) for k in ('row_recall','row_precision','hallucination_rate','strict_json_valid','extracted_json_valid'))
        model_label = result['model'] + (' - reference (frontier-scale), not a peer' if _tier(result['model'])[0]==4 else '')
        lines.append(f"| {model_label} | {result.get('label', result['set'])} | {status} | {result['completed']}/{result['total']} | {result['errors']} | {split_score('test')} | {split_score('test_unseen_layout')} | {headline if ranked else 'suppressed'} | {diagnostic} | {result['latency_s']:.3f} | {result['cost_usd']} (unknown: {result.get('unknown_cost_examples', 0)}) |")
        details.extend(['',f"## {key}",'','| Slice | Metric | Value | 95% CI | N |','| --- | --- | --- | --- | --- |'])
        if result.get('derived_from'):
            provenance=result['derived_from']
            details.extend(['', 'Scoring-only source `'+provenance['run']+'`; prediction SHA256 `'+provenance['prediction_sha256']+'`; core300 SHA256 `'+provenance['selection_sha256']+'`. No new inference.'])
        for slice_name,metrics in result['slices'].items():
            for metric,entry in metrics.items():
                value = f"{entry['value']:.4f}" if entry['value'] is not None else 'N/A'
                details.append(f"| {slice_name} | {metric} | {value} | {entry['ci95']} | {entry['n']} |")
    lines.extend(['', '## Recorded tokens per example', '',
        'Endpoint-reported usage from returned responses, including malformed JSON. Unknown usage is excluded, never replaced with zero. Retry attempts without returned usage are not included. P95 uses nearest rank. Prompt usage includes the full prompt, even when local prefix caching accelerates processing. These are usage measurements, not API price estimates.', '',
        '| Model | Set | Prompt known/missing | Prompt mean / median / P95 | Completion known/missing | Completion mean / median / P95 | Total known prompt / completion |',
        '| --- | --- | --- | --- | --- | --- | --- |'])
    for key, result in sorted(scores.items()):
        if read(guard(root/'runs'/(result.get('source_run',key)+'.meta.json')))['stub']: continue
        usage = result.get('token_usage', {})
        prompt, completion = usage.get('tokens_in', {}), usage.get('tokens_out', {})
        def usage_summary(entry: dict) -> str:
            return ' / '.join(f'{entry[k]:.2f}' if entry.get(k) is not None else 'N/A'
                              for k in ('mean', 'median', 'p95'))
        model_label = result['model'] + (' - reference (frontier-scale), not a peer' if _tier(result['model'])[0]==4 else '')
        lines.append(f"| {model_label} | {result.get('label', result['set'])} | {prompt.get('known_examples', 0)}/{prompt.get('missing_examples', 0)} | {usage_summary(prompt)} | {completion.get('known_examples', 0)}/{completion.get('missing_examples', 0)} | {usage_summary(completion)} | {prompt.get('total', 'N/A')} / {completion.get('total', 'N/A')} |")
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
