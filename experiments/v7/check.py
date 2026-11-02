"""v7 G3 integrity checks + shortcut probe + v5-style matcher-rule probe.

Usage:  python experiments/v7/check.py BUILD_A [BUILD_B]     (BUILD_B enables the determinism comparison)

Checks: split disjointness by canonical payee group key; determinism (content hashes of two builds); Decimal-only
amounts; pair groups balance within their recorded delta; card statements reconcile per period; features are
truth-blind; then (probes, reported not gated) a cadence/amount-only HistGradientBoosting shortcut model trained on
train and scored on test_vendor, and the v5 exact matcher rule on the test pairs.
Not assessable here (needs private data or later stages): synthetic-vs-real shortcut gap, PM synthetic-tier test-group
absence.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import ledger_features  # noqa: E402
import pools  # noqa: E402
from ledger_features import OBSERVABLE, features  # noqa: E402

TRUTH = ('category', 'biz_class', 'guide_mappable', 'payee_id', 'stream_id', 'pair_group_id', 'pair_type', 'reversal_of',
         'refund_of', 'personal', 'decoy_of', 'split', 'archetype', 'ev', 'profile', 'pair_delta', 'pair_legs')
MONEY = re.compile(r'^-?\d+\.\d{2}$')
CADENCE = ['count', 'months_present', 'gap_median', 'gap_cv', 'day_of_month_circular_spread', 'amount_cv', 'amount_fixedness',
           'amount_roundness', 'amount_log', 'amount_relative_size', 'sign']
TRAIN_SIDE = ('train', 'val', 'test_archetype')


def no_float(s):
    raise ValueError(f'float literal in a money/pair field: {s}')


def read(root: Path, kind: str, strict: bool = False) -> list[dict]:
    out = []
    for f in sorted((root / kind).glob('*.jsonl')):
        with f.open(encoding='utf-8') as fh:
            for line in fh:
                out.append(json.loads(line, parse_float=no_float) if strict else json.loads(line))
    return out


def digest(root: Path) -> dict:
    d = {}
    for kind in ('rows', 'ledger_features', 'pairs'):
        d[kind] = [(f.name, hashlib.sha256(f.read_bytes()).hexdigest()) for f in sorted((root / kind).glob('*.jsonl'))]
    d['ledgers'] = hashlib.sha256((root / 'ledgers.jsonl').read_bytes()).hexdigest()
    return d


def fail(res: dict, name: str, msg: str):
    res.setdefault('failures', []).append(f'{name}: {msg}')


def main():
    roots = [Path(a) for a in sys.argv[1:3]]
    a = roots[0]
    res: dict = dict(build=str(a))
    rows = read(a, 'rows', strict=True)
    feats = read(a, 'ledger_features')
    pairs = read(a, 'pairs', strict=True)
    ledgers = [json.loads(l) for l in (a / 'ledgers.jsonl').read_text(encoding='utf-8').splitlines()]
    res['counts'] = dict(rows=len(rows), features=len(feats), pairs=len(pairs), ledger_records=len(ledgers))

    # 1. determinism
    if len(roots) > 1:
        same = digest(roots[0]) == digest(roots[1])
        res['determinism'] = dict(builds=[str(r) for r in roots], identical_content_hashes=same)
        if not same:
            fail(res, 'determinism', 'content hashes differ between builds')

    # 2. Decimal-only amounts
    bad = [r['row_id'] for r in rows if not (isinstance(r['amount'], str) and MONEY.match(r['amount']))]
    bad += [r['row_id'] for r in rows if r['pair_delta'] is not None and not (isinstance(r['pair_delta'], str) and Decimal(r['pair_delta']).is_finite())]
    bad += [p['left'] for p in pairs if not isinstance(p['delta'], str)]
    res['decimal_strings'] = dict(violations=len(bad))
    if bad:
        fail(res, 'decimal', f'{len(bad)} non-string/odd money fields, e.g. {bad[:3]}')
    if any(isinstance(r['amount'], float) for r in rows):
        fail(res, 'decimal', 'float amounts present')

    # 3. split disjointness by canonical payee group key
    by_split: dict[str, set] = defaultdict(set)
    src_rows = Counter()
    cat_split: dict[str, Counter] = defaultdict(Counter)
    grp_rows: Counter = Counter()
    wrong_side = 0
    for r in rows:
        pid = r['payee_id']
        if pid.startswith(('TPL:', 'PERSON:', 'CORP:')):
            src_rows['template' if pid.startswith('TPL:') else 'person' if pid.startswith('PERSON:') else 'fictional_landlord'] += 1
            continue
        src_rows['vendor'] += 1
        side = 'test' if r['split'] == 'test_vendor' else 'train'
        by_split[side].add(pid)
        grp_rows[pid] += 1
        cat_split[r['category'] if r['guide_mappable'] else 'UNMAPPABLE'][side] += 1
        if pools.side_of(pid) != side:
            wrong_side += 1
    overlap = by_split['train'] & by_split['test']
    res['split_disjointness'] = dict(train_side_groups=len(by_split['train']), test_vendor_groups=len(by_split['test']), overlap=len(overlap),
                                     wrong_side_rows=wrong_side, row_sources=dict(src_rows),
                                     largest_groups=[(k, v) for k, v in grp_rows.most_common(10)],
                                     test_vendor_row_share_by_category={c: round(v['test'] / max(1, v['test'] + v['train']), 3) for c, v in sorted(cat_split.items())})
    if overlap or wrong_side:
        fail(res, 'split', f'{len(overlap)} groups on both sides, {wrong_side} rows on the wrong side')

    # 4. pair groups balance
    groups: dict[str, list] = defaultdict(list)
    for r in rows:
        if r['pair_group_id']:
            groups[r['pair_group_id']].append(r)
    checked = unbalanced = onesided = 0
    zero_types = ('card_payment', 'transfer', 'loc_draw', 'loc_repay', 'reversal')
    detail = Counter()
    for g, rs in groups.items():
        if len(rs) < 2:
            onesided += 1
            continue
        checked += 1
        s = sum(Decimal(r['amount']) for r in rs)
        if s != Decimal(rs[0]['pair_delta']) or (rs[0]['pair_type'] in zero_types and s != 0):
            unbalanced += 1
            detail[rs[0]['pair_type']] += 1
    none_cat = sum(1 for r in rows if r['category'] is None or (not r['guide_mappable'] and r['category'] != 'Other'))
    res['category_none_rows'] = none_cat
    if none_cat:
        fail(res, 'category', f'{none_cat} rows with category None or unmappable-not-Other')
    res['pair_groups'] = dict(groups=len(groups), two_leg_checked=checked, one_sided=onesided, unbalanced=unbalanced, unbalanced_by_type=dict(detail),
                              one_sided_share=round(onesided / max(1, len(groups)), 3))
    if unbalanced:
        fail(res, 'pair_balance', f'{unbalanced} groups do not sum to their recorded delta')

    # 5. card statements reconcile per period
    acct_rows: dict[str, list] = defaultdict(list)
    for r in rows:
        if r['account_type'] == 'credit_card':
            acct_rows[r['account_id']].append((r['posted_date'], Decimal(r['amount'])))
    n_stmt = bad_stmt = chain_bad = 0
    last_close: dict[str, Decimal] = {}
    for m in ledgers:
        if m['parent']:
            continue
        for s in m['card_statements']:
            n_stmt += 1
            tot = sum((x for d, x in acct_rows.get(s['account_id'], []) if s['period_start'] <= d <= s['period_end']), Decimal(0))
            if Decimal(s['opening']) + tot != Decimal(s['closing']):
                bad_stmt += 1
            prev = last_close.get(s['account_id'])
            if prev is not None and prev != Decimal(s['opening']):
                chain_bad += 1
            last_close[s['account_id']] = Decimal(s['closing'])
    res['card_statements'] = dict(periods=n_stmt, not_reconciling=bad_stmt, opening_not_prior_closing=chain_bad)
    if bad_stmt or chain_bad:
        fail(res, 'card_reconcile', f'{bad_stmt} periods off, {chain_bad} broken opening/closing chains')

    # 6. features truth-blind
    src = inspect.getsource(ledger_features)
    leaked = [t for t in TRUTH if re.search(rf"\b{t}\b", re.sub(r'#.*|"""[\s\S]*?"""', '', src.split('VERSION', 1)[1]))]
    ok_reject = True
    try:
        features([{**{k: rows[0][k] for k in OBSERVABLE}, 'category': rows[0]['category']}])
        ok_reject = False
    except ValueError:
        pass
    ids = sorted({r['ledger_id'] for r in rows})[:4]
    mismatch = 0
    by_row = {f['row_id']: f for f in feats}
    for lid in ids:
        rs = [r for r in rows if r['ledger_id'] == lid]
        recomputed = features([{k: r[k] for k in OBSERVABLE} for r in rs])
        for r, f in zip(rs, recomputed):
            stored = {k: v for k, v in by_row[r['row_id']].items() if k not in ('row_id', 'ledger_id')}
            if json.loads(json.dumps(f, sort_keys=True)) != json.loads(json.dumps(stored, sort_keys=True)):
                mismatch += 1
    res['features_truth_blind'] = dict(truth_names_in_source=leaked, rejects_extra_column=ok_reject, observable=sorted(OBSERVABLE),
                                       recomputed_ledgers=ids, recompute_mismatches=mismatch)
    if leaked or not ok_reject or mismatch:
        fail(res, 'features', 'truth leakage in feature function or stored features differ from observable-only recompute')

    # 7. shortcut probe (cadence/amount only, no text)
    try:
        import numpy as np
        from sklearn.ensemble import HistGradientBoostingClassifier
        assert [f['row_id'] for f in feats] == [r['row_id'] for r in rows]
        X = np.array([[float(f[c] or 0) for c in CADENCE] for f in feats])
        split = np.array([r['split'] for r in rows])
        rng = np.random.default_rng(0)
        out = {}
        for label in ('category', 'biz_class'):
            y = np.array([r[label] or '' for r in rows])
            mask = np.array([bool(r['guide_mappable']) for r in rows]) if label == 'category' else np.ones(len(rows), bool)
            tr = np.where((split == 'train') & mask)[0]
            if len(tr) > 200_000:
                tr = rng.choice(tr, 200_000, replace=False)
            for name, te_mask in (('test_vendor', split == 'test_vendor'), ('test_archetype', split == 'test_archetype')):
                te = np.where(te_mask & mask)[0]
                if len(tr) < 50 or len(te) < 20:
                    out[f'{label}/{name}'] = None
                    continue
                m = HistGradientBoostingClassifier(max_iter=80, max_leaf_nodes=31, early_stopping=False, random_state=0).fit(X[tr], y[tr])
                maj = Counter(y[tr]).most_common(1)[0][0]
                out[f'{label}/{name}'] = dict(accuracy=round(float(m.score(X[te], y[te])), 4), majority_baseline=round(float((y[te] == maj).mean()), 4),
                                              train_rows=int(len(tr)), test_rows=int(len(te)), classes=int(len(set(y[tr]))))
        res['shortcut_probe'] = dict(features=CADENCE, text_used=False, results=out,
                                     note='synthetic only; the plan gate compares against the same model on real-train merchant-grouped CV (private, not run here)')
    except Exception as e:  # pragma: no cover
        res['shortcut_probe'] = dict(error=repr(e))

    # 8. v5 exact matcher rule on test pairs
    rid = {r['row_id']: r for r in rows}
    decoyed = {r['decoy_of'] for r in rows if r['decoy_of']}

    def rule(l: dict, r: dict) -> bool:
        lag = abs((date.fromisoformat(l['posted_date']) - date.fromisoformat(r['posted_date'])).days)
        return (Decimal(l['amount']) * Decimal(r['amount']) < 0 and l['account_id'] != r['account_id'] and
                abs(Decimal(l['amount'])) == abs(Decimal(r['amount'])) and lag <= 5)

    rule_out = {}
    for name, splits in (('test_vendor+test_archetype', ('test_vendor', 'test_archetype')), ('test_vendor', ('test_vendor',)), ('test_archetype', ('test_archetype',))):
        tp = fp = 0
        h_tp = h_fp = 0
        for p in pairs:
            if p['split'] not in splits:
                continue
            l, r = rid[p['left']], rid[p['right']]
            if not rule(l, r):
                continue
            hard = p['decoy'] or (p['label'] and l['pair_group_id'] in decoyed)
            if p['label']:
                tp += 1
                h_tp += hard
            else:
                fp += 1
                h_fp += hard
        tot = Counter()
        hit = Counter()
        for g, rs in groups.items():
            if len(rs) == 2 and rs[0]['split'] in splits:
                tot[rs[0]['pair_type']] += 1
                hit[rs[0]['pair_type']] += rule(rs[0], rs[1])
        t_all, h_all = sum(tot.values()), sum(hit.values())
        rule_out[name] = dict(precision=round(tp / max(1, tp + fp), 4), predicted=tp + fp, true_groups=t_all,
                              recall_over_all_true_groups=round(h_all / max(1, t_all), 4),
                              recall_by_type={t: round(hit[t] / tot[t], 3) for t in sorted(tot)},
                              hard_decoy_subset=dict(predicted=h_tp + h_fp, precision=round(h_tp / max(1, h_tp + h_fp), 4)))
    res['matcher_rule_v5'] = dict(rule='opposite sign, different account, equal absolute amount, |lag|<=5 d', results=rule_out)
    res['pass'] = not res.get('failures')
    out_path = a / 'check_report.json'
    out_path.write_text(json.dumps(res, indent=1, sort_keys=True), encoding='utf-8')
    print(json.dumps(res, indent=1, sort_keys=True))
    sys.exit(0 if res['pass'] else 1)


if __name__ == '__main__':
    main()
