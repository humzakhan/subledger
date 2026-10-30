"""Cluster estimates, paired differences, precision/coverage and privacy slices."""
from __future__ import annotations
from collections import Counter
from finlab.bench.score import interval
from finlab.bench.common import SEED
from .adapters import CATEGORIES, shape

ITERATIONS = 2000


def ratio(a: float, b: float) -> float | None:
    return a / b if b else None


def metric(rows: list[dict], name: str, threshold: float | None = None) -> float | None:
    selected = [r for r in rows if r['attempted'] and (threshold is None or r.get('confidence') is not None and r['confidence'] >= threshold)]
    correct = sum(r['correct'] for r in selected)
    if name == 'precision':
        return ratio(correct, len(selected))
    if name == 'coverage':
        return ratio(len(selected), len(rows))
    if name == 'accuracy':
        return ratio(sum(r['correct'] for r in rows), len(rows))
    if name == 'recall':
        return ratio(sum(r['pred'] is True and r['gold'] is True for r in rows), sum(r['gold'] is True for r in rows))
    if name == 'f1':
        return ratio(2*sum(r['pred'] is True and r['gold'] is True for r in rows), sum(r['gold'] is True for r in rows)+sum(r['pred'] is True for r in rows))
    if name == 'macro_f1':
        labels = {r['gold'] for r in rows}
        return ratio(sum(2*sum(r['gold'] == c and r['pred'] == c for r in rows)/max(1, sum(r['gold'] == c for r in rows)+sum(r['pred'] == c for r in rows)) for c in labels), len(labels))
    if name == 'brier':
        known = [r for r in rows if r.get('confidence') is not None]
        return ratio(sum((r['confidence']-float(r['correct']))**2 for r in known), len(known))
    if name == 'coverage_at_95':
        thresholds = sorted({r['confidence'] for r in rows if r.get('confidence') is not None})
        return max((metric(rows, 'coverage', t) for t in thresholds if (metric(rows, 'precision', t) or 0) >= .95), default=0.0)
    if name in {'row_precision','row_recall','signed_amount_exact'}:
        if name == 'signed_amount_exact':
            return ratio(sum(r['signed_correct'] for r in rows),sum(r['aligned'] for r in rows))
        return ratio(sum(r['row_tp'] for r in rows),sum(r['pred_rows' if name == 'row_precision' else 'gold_rows'] for r in rows))
    return ratio(sum(bool(r[name]) for r in rows),len(rows))


def estimate(rows: list[dict], name: str, threshold=None) -> dict:
    return interval(rows, [r['group'] for r in rows], ITERATIONS,
                    statistic=lambda sample: metric(sample, name, threshold), seed=SEED)


def summarize(rows: list[dict], component: str, baseline: list[dict] | None = None) -> dict:
    for row in rows:
        confidence = row.get('confidence')
        if confidence is not None and (type(confidence) not in (int,float) or not 0 <= confidence <= 1):
            raise ValueError('confidence_contract')
    names = ['accuracy','precision','coverage']
    names += ['macro_f1','brier','coverage_at_95'] if component == 'categorizer' else ['recall','f1'] if component == 'matcher' else ['row_precision','row_recall','signed_amount_exact','reconciles','strict_json'] if component == 'extraction' else []
    result = {'metrics': {name: estimate(rows,name) for name in names}, 'rows':len(rows), 'groups':len({r['group'] for r in rows})}
    if baseline is not None:
        if [r['group'] for r in rows] != [r['group'] for r in baseline]:
            raise ValueError('paired_group_contract')
        paired = list(zip(rows,baseline))
        def difference(sample, name):
            a,b = [metric([p[i] for p in sample],name) for i in (0,1)]
            return a-b if a is not None and b is not None else None
        result['baseline'] = {name: estimate(baseline,name) for name in names}
        result['candidate_minus_baseline'] = {name:interval(paired,[r['group'] for r in rows],ITERATIONS,statistic=lambda sample,n=name:difference(sample,n),seed=SEED) for name in names}
    thresholds = sorted({r['confidence'] for r in rows if r.get('confidence') is not None})
    # Bounded curve size; the goal-point estimator still uses all thresholds.
    thresholds = thresholds[::max(1,(len(thresholds)+49)//50)]
    result['precision_coverage'] = [{'threshold':t,'precision':estimate(rows,'precision',t),'coverage':estimate(rows,'coverage',t)} for t in thresholds]
    errors = [error for r in rows for error in (r.get('_errors', [r] if not r['correct'] else []))]
    counts = Counter(shape(r) for r in errors)
    fields = ('length','digits','store_number','fr_prefix','all_caps','truncated','amount_sign','account_type','gold','predicted','method')
    result['error_shapes'] = [{**dict(zip(fields,key)),'count':n} for key,n in sorted(counts.items(),key=lambda x:repr(x[0])) if n >= 5]
    result['suppressed_error_rows'] = sum(n for n in counts.values() if n < 5)
    result['unmapped_predictions'] = sum(r.get('unmapped',False) for r in rows)
    slices = {}
    selectors = {**{'account_'+a:lambda r,a=a:r.get('account_type')==a for a in ('credit-card','chequing','savings')},
        'seen_merchant':lambda r:r.get('seen_merchant') is True,'unseen_merchant':lambda r:r.get('seen_merchant') is False,
        'FR':lambda r:r.get('is_fr',r.get('language') in {'fr','FR'}),
        'refund':lambda r:r.get('is_refund'), 'FX':lambda r:r.get('is_fx',bool(r.get('foreign_currency'))),
        'transfer':lambda r:r.get('gold') in {'Internal transfer','Credit card payment'},
        'fee_interest':lambda r:r.get('gold')=='Fees & interest',
        'truncated':lambda r:r.get('is_truncated',r.get('truncated'))}
    for label, select in selectors.items():
        part = [r for r in rows if select(r)]
        groups = len({r['group'] for r in part})
        slices[label] = {'rows':len(part),'groups':groups,'status':'insufficient' if groups<20 else 'available',
                         'metrics':{n:estimate(part,n) for n in names} if groups>=20 else None}
    if baseline is not None:
        for label, select in selectors.items():
            paired_part = [(a,b) for a,b in zip(rows,baseline) if select(a)]
            if slices[label]['status'] == 'available':
                slices[label]['candidate_minus_baseline'] = {
                    name: interval(paired_part,[a['group'] for a,b in paired_part],ITERATIONS,
                        statistic=lambda sample,n=name: difference(sample,n),seed=SEED)
                    for name in names}
    result['slices'] = slices
    return result
