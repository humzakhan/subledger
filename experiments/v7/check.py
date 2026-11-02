"""v7 G3 integrity checks + shortcut probe + v5-style matcher-rule probe.

Usage:  python experiments/v7/check.py BUILD_A [BUILD_B]     (BUILD_B enables the determinism comparison)

Checks: split disjointness by canonical payee group key; determinism (content hashes of two builds); Decimal-only
amounts; pair groups balance within their recorded delta; card statements reconcile per period; features are
truth-blind; then (probes, reported not gated) a cadence/amount-only HistGradientBoosting shortcut model trained on
train and scored on test_vendor / test_archetype, and the v5 exact matcher rule on the test pairs.
The synthetic-vs-real shortcut gap needs the private side: see shortcut_real.py. Not assessable here: PM synthetic-tier
test-group absence.

Memory: rows, stored features and pairs are streamed shard by shard; only compact per-row state is kept (the 5M-row
full build previously did not fit when every record was materialised as a dict).
"""
from __future__ import annotations

import hashlib
import inspect
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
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
RULE_SPLITS = {'test_vendor+test_archetype': ('test_vendor', 'test_archetype'), 'test_vendor': ('test_vendor',),
               'test_archetype': ('test_archetype',)}


def no_float(s):
    raise ValueError(f'float literal in a money/pair field: {s}')


def stream(root: Path, kind: str, strict: bool = False):
    """Yield records shard by shard; nothing is materialised."""
    for f in sorted((root / kind).glob('*.jsonl')):
        with f.open(encoding='utf-8') as fh:
            for line in fh:
                yield json.loads(line, parse_float=no_float) if strict else json.loads(line)


def digest(root: Path) -> dict:
    d = {}
    for kind in ('rows', 'ledger_features', 'pairs'):
        d[kind] = [(f.name, hashlib.sha256(f.read_bytes()).hexdigest()) for f in sorted((root / kind).glob('*.jsonl'))]
    d['ledgers'] = hashlib.sha256((root / 'ledgers.jsonl').read_bytes()).hexdigest()
    return d


def fail(res: dict, name: str, msg: str):
    res.setdefault('failures', []).append(f'{name}: {msg}')


def rule(l: tuple, r: tuple) -> bool:
    """v5 exact rule on (account, cents, day ordinal): opposite sign, different account, equal |amount|, lag <= 5 days."""
    return l[1] * r[1] < 0 and l[0] != r[0] and abs(l[1]) == abs(r[1]) and abs(l[2] - r[2]) <= 5


def main():
    import numpy as np
    roots = [Path(a) for a in sys.argv[1:3]]
    a = roots[0]
    res: dict = dict(build=str(a))
    ledgers = [json.loads(l) for l in (a / 'ledgers.jsonl').read_text(encoding='utf-8').splitlines()]
    first_ids = sorted({m['ledger_id'] for m in ledgers})[:4]

    # 1. determinism
    if len(roots) > 1:
        same = digest(roots[0]) == digest(roots[1])
        res['determinism'] = dict(builds=[str(r) for r in roots], identical_content_hashes=same)
        if not same:
            fail(res, 'determinism', 'content hashes differ between builds')

    # ---- one streaming pass over rows + stored features (aligned), keeping compact state only
    intern: dict[str, int] = {}

    def code(v: str) -> int:
        return intern.setdefault(v, len(intern))

    bad: list = []
    by_split: dict[str, set] = defaultdict(set)
    src_rows = Counter()
    cat_split: dict[str, Counter] = defaultdict(Counter)
    grp_rows: Counter = Counter()
    wrong_side = n_rows = n_feats = none_cat = float_amounts = 0
    groups: dict[str, list] = defaultdict(list)    # pair_group_id -> [(Decimal, account, cents, ordinal, type, delta, split)]
    acct_rows: dict[str, list] = defaultdict(list)  # credit-card account -> [(date, Decimal)]
    rid: dict[str, tuple] = {}                      # row_id -> (account, cents, ordinal, pair_group_id)
    decoyed: set = set()
    x_chunks: list = []
    chunk: list = []
    lab_cat, lab_biz, lab_map, lab_split = [], [], [], []
    first_rows: dict[str, list] = defaultdict(list)
    first_feats: dict[str, list] = defaultdict(list)
    feat_iter = stream(a, 'ledger_features')
    for r in stream(a, 'rows', strict=True):
        f = next(feat_iter, None)
        if f is None or f['row_id'] != r['row_id']:
            fail(res, 'alignment', f"stored feature stream is not aligned with rows at {r['row_id']}")
            break
        n_rows += 1
        n_feats += 1
        amt = r['amount']
        if not (isinstance(amt, str) and MONEY.match(amt)):
            bad.append(r['row_id'])
        if r['pair_delta'] is not None and not (isinstance(r['pair_delta'], str) and Decimal(r['pair_delta']).is_finite()):
            bad.append(r['row_id'])
        float_amounts += isinstance(amt, float)
        pid = r['payee_id']
        if pid.startswith(('TPL:', 'PERSON:', 'CORP:')):
            src_rows['template' if pid.startswith('TPL:') else 'person' if pid.startswith('PERSON:') else 'fictional_landlord'] += 1
        else:
            src_rows['vendor'] += 1
            side = 'test' if r['split'] == 'test_vendor' else 'train'
            by_split[side].add(pid)
            grp_rows[pid] += 1
            cat_split[r['category'] if r['guide_mappable'] else 'UNMAPPABLE'][side] += 1
            wrong_side += pools.side_of(pid) != side
        none_cat += r['category'] is None or (not r['guide_mappable'] and r['category'] != 'Other')
        cents = int(amt.replace('.', ''))
        ordinal = date.fromisoformat(r['posted_date']).toordinal()
        rid[r['row_id']] = (r['account_id'], cents, ordinal, r['pair_group_id'])
        if r['decoy_of']:
            decoyed.add(r['decoy_of'])
        if r['pair_group_id']:
            groups[r['pair_group_id']].append((Decimal(amt), r['account_id'], cents, ordinal, r['pair_type'], r['pair_delta'], r['split']))
        if r['account_type'] == 'credit_card':
            acct_rows[r['account_id']].append((r['posted_date'], Decimal(amt)))
        if r['ledger_id'] in first_ids:
            first_rows[r['ledger_id']].append(r)
            first_feats[r['ledger_id']].append(f)
        chunk.append([float(f[c] or 0) for c in CADENCE])
        if len(chunk) >= 200_000:
            x_chunks.append(np.array(chunk))
            chunk = []
        lab_cat.append(code(r['category'] or ''))
        lab_biz.append(code(r['biz_class'] or ''))
        lab_map.append(bool(r['guide_mappable']))
        lab_split.append(code(r['split']))
    if chunk:
        x_chunks.append(np.array(chunk))
    if next(feat_iter, None) is not None:
        fail(res, 'alignment', 'more stored feature records than rows')
    res['counts'] = dict(rows=n_rows, features=n_feats, ledger_records=len(ledgers))

    # 3. split disjointness by canonical payee group key
    overlap = by_split['train'] & by_split['test']
    res['split_disjointness'] = dict(train_side_groups=len(by_split['train']), test_vendor_groups=len(by_split['test']), overlap=len(overlap),
                                     wrong_side_rows=wrong_side, row_sources=dict(src_rows),
                                     largest_groups=[(k, v) for k, v in grp_rows.most_common(10)],
                                     test_vendor_row_share_by_category={c: round(v['test'] / max(1, v['test'] + v['train']), 3) for c, v in sorted(cat_split.items())})
    if overlap or wrong_side:
        fail(res, 'split', f'{len(overlap)} groups on both sides, {wrong_side} rows on the wrong side')

    # 4. pair groups balance
    checked = unbalanced = onesided = 0
    zero_types = ('card_payment', 'transfer', 'loc_draw', 'loc_repay', 'reversal')
    detail = Counter()
    for g, rs in groups.items():
        if len(rs) < 2:
            onesided += 1
            continue
        checked += 1
        total = sum(x[0] for x in rs)
        if total != Decimal(rs[0][5]) or (rs[0][4] in zero_types and total != 0):
            unbalanced += 1
            detail[rs[0][4]] += 1
    res['category_none_rows'] = int(none_cat)
    if none_cat:
        fail(res, 'category', f'{none_cat} rows with category None or unmappable-not-Other')
    res['pair_groups'] = dict(groups=len(groups), two_leg_checked=checked, one_sided=onesided, unbalanced=unbalanced, unbalanced_by_type=dict(detail),
                              one_sided_share=round(onesided / max(1, len(groups)), 3))
    if unbalanced:
        fail(res, 'pair_balance', f'{unbalanced} groups do not sum to their recorded delta')

    # 5. card statements reconcile per period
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
        sample = first_rows[first_ids[0]][0]
        features([{**{k: sample[k] for k in OBSERVABLE}, 'category': sample['category']}])
        ok_reject = False
    except ValueError:
        pass
    mismatch = 0
    for lid in first_ids:
        rs = first_rows[lid]
        recomputed = features([{k: r[k] for k in OBSERVABLE} for r in rs])
        for f, stored_full in zip(recomputed, first_feats[lid]):
            stored = {k: v for k, v in stored_full.items() if k not in ('row_id', 'ledger_id')}
            if json.loads(json.dumps(f, sort_keys=True)) != json.loads(json.dumps(stored, sort_keys=True)):
                mismatch += 1
    res['features_truth_blind'] = dict(truth_names_in_source=leaked, rejects_extra_column=ok_reject, observable=sorted(OBSERVABLE),
                                       recomputed_ledgers=first_ids, recompute_mismatches=mismatch)
    if leaked or not ok_reject or mismatch:
        fail(res, 'features', 'truth leakage in feature function or stored features differ from observable-only recompute')
    first_rows.clear()
    first_feats.clear()

    # 7. shortcut probe (cadence/amount only, no text)
    try:
        from sklearn.ensemble import HistGradientBoostingClassifier
        x = np.concatenate(x_chunks)
        x_chunks.clear()
        inv = {v: k for k, v in intern.items()}
        split = np.array(lab_split)
        mask_map = np.array(lab_map)
        rng = np.random.default_rng(0)
        out = {}
        for label, codes in (('category', lab_cat), ('biz_class', lab_biz)):
            y = np.array([inv[c] for c in codes])
            mask = mask_map if label == 'category' else np.ones(len(y), bool)
            tr = np.where((split == intern['train']) & mask)[0]
            if len(tr) > 200_000:
                tr = rng.choice(tr, 200_000, replace=False)
            for name in ('test_vendor', 'test_archetype'):
                te = np.where((split == intern.get(name, -1)) & mask)[0]
                if len(tr) < 50 or len(te) < 20:
                    out[f'{label}/{name}'] = None
                    continue
                model = HistGradientBoostingClassifier(max_iter=80, max_leaf_nodes=31, early_stopping=False, random_state=0).fit(x[tr], y[tr])
                maj = Counter(y[tr]).most_common(1)[0][0]
                out[f'{label}/{name}'] = dict(accuracy=round(float(model.score(x[te], y[te])), 4), majority_baseline=round(float((y[te] == maj).mean()), 4),
                                              train_rows=int(len(tr)), test_rows=int(len(te)), classes=int(len(set(y[tr]))))
        res['shortcut_probe'] = dict(features=CADENCE, text_used=False, results=out,
                                     note='synthetic only; the plan gate compares against the same model on real-train merchant-grouped CV (private, shortcut_real.py)')
        del x
    except Exception as e:  # pragma: no cover
        res['shortcut_probe'] = dict(error=repr(e))

    # 8. pair candidates (Decimal-string deltas) and the v5 exact matcher rule on test pairs
    n_pairs = bad_delta = 0
    acc = {name: Counter() for name in RULE_SPLITS}
    for p in stream(a, 'pairs', strict=True):
        n_pairs += 1
        bad_delta += not isinstance(p['delta'], str)
        if p['split'] not in ('test_vendor', 'test_archetype'):
            continue
        l, r = rid[p['left']], rid[p['right']]
        if not rule(l, r):
            continue
        hard = bool(p['decoy'] or (p['label'] and l[3] in decoyed))
        for name, sp in RULE_SPLITS.items():
            if p['split'] in sp:
                acc[name]['tp' if p['label'] else 'fp'] += 1
                acc[name]['h_tp' if p['label'] else 'h_fp'] += hard
    res['counts']['pairs'] = n_pairs
    res['decimal_strings'] = dict(violations=len(bad) + bad_delta + int(float_amounts))
    if res['decimal_strings']['violations']:
        fail(res, 'decimal', f'{len(bad)} odd money fields (e.g. {bad[:3]}), {bad_delta} non-string pair deltas, {float_amounts} float amounts')

    rule_out = {}
    for name, sp in RULE_SPLITS.items():
        k = acc[name]
        tot, hit = Counter(), Counter()
        for rs in groups.values():
            if len(rs) == 2 and rs[0][6] in sp:
                tot[rs[0][4]] += 1
                hit[rs[0][4]] += rule(rs[0][1:4], rs[1][1:4])
        t_all, h_all = sum(tot.values()), sum(hit.values())
        rule_out[name] = dict(precision=round(k['tp'] / max(1, k['tp'] + k['fp']), 4), predicted=k['tp'] + k['fp'], true_groups=t_all,
                              recall_over_all_true_groups=round(h_all / max(1, t_all), 4),
                              recall_by_type={t: round(hit[t] / tot[t], 3) for t in sorted(tot)},
                              hard_decoy_subset=dict(predicted=k['h_tp'] + k['h_fp'], precision=round(k['h_tp'] / max(1, k['h_tp'] + k['h_fp']), 4)))
    res['matcher_rule_v5'] = dict(rule='opposite sign, different account, equal absolute amount, |lag|<=5 d', results=rule_out)
    res['pass'] = not res.get('failures')
    (a / 'check_report.json').write_text(json.dumps(res, indent=1, sort_keys=True), encoding='utf-8')
    print(json.dumps(res, indent=1, sort_keys=True))
    sys.exit(0 if res['pass'] else 1)


if __name__ == '__main__':
    main()
