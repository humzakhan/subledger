"""v7 step 5: fidelity of simulated individual (I-profile) ledgers vs real work-split TRAIN rows.

Usage: python experiments/v7/fidelity.py BUILD_DIR [--out PATH]
Reads real TRAIN rows only (via real_targets.load_train; dev/holdout never touched). Prints aggregates only:
KS statistics (two-sample, real payee-group values vs simulated I-ledger payee-group values), rows per
account-month quantiles by account type, and the v6 descriptor shape-flag fingerprint share per flag.
Held-out stats (gap-CV, amount-CV, day-of-month spread) use real_targets' exact payee_key/min-rows rules.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'v6'))

import real_targets as rt  # noqa: E402
from fingerprint import flags  # noqa: E402


def ks(a: list[float], b: list[float]) -> float:
    a, b = sorted(a), sorted(b)
    i = j = 0
    d = 0.0
    while i < len(a) and j < len(b):
        x = min(a[i], b[j])
        while i < len(a) and a[i] <= x:
            i += 1
        while j < len(b) and b[j] <= x:
            j += 1
        d = max(d, abs(i / len(a) - j / len(b)))
    return d


def held_out(ledgers: list[list[dict]]) -> dict:
    gcv, acv, dom = [], [], []
    for rows in ledgers:
        groups = defaultdict(list)
        for r in rows:
            groups[rt.payee_key(r['desc'])].append(r)
        for k, g in groups.items():
            if not k or len(g) < rt.MIN_PAYEE_ROWS:
                continue
            ds = sorted(r['date'] for r in g)
            gaps = [(b - a).days for a, b in zip(ds, ds[1:])]
            x = rt.cv(gaps)
            if x is not None:
                gcv.append(x)
            y = rt.cv([float(abs(r['amt'])) for r in g])
            if y is not None:
                acv.append(y)
            dom.append(rt.circ_spread([d.day for d in ds]))
    return dict(gap_cv=gcv, amount_cv=acv, dom=dom)


def rows_per_month(ledgers: list[list[dict]]) -> dict:
    per = defaultdict(list)
    for rows in ledgers:
        am = defaultdict(int)
        for r in rows:
            am[(r['account'], r['atype'], r['date'].strftime('%Y-%m'))] += 1
        for (_, t, _), c in am.items():
            per[t.replace('-', '_')].append(c)
    out = {}
    for t, v in sorted(per.items()):
        q = rt.quantiles(v)
        out[t] = dict(n=len(v), p10=q[2], p50=q[10], p90=q[18])
    return out


def shape(ledgers: list[list[dict]]) -> dict:
    allr = [r for rows in ledgers for r in rows]
    names = list(flags(''))
    out = {k: round(sum(flags(r['desc'])[k] for r in allr) / len(allr), 4) for k in names}
    out['tokens_p50'] = statistics.median(len(r['desc'].split()) for r in allr)
    out['len_p50'] = statistics.median(len(r['desc']) for r in allr)
    return out


def load_sim(build: Path) -> list[list[dict]]:
    meta = {}
    for line in (build / 'ledgers.jsonl').read_text(encoding='utf-8').splitlines():
        m = json.loads(line)
        meta[m['ledger_id']] = m
    lang = {a['account_id']: a['lang'] for m in meta.values() for a in m['accounts']}
    by = defaultdict(list)
    for f in sorted((build / 'rows').glob('*.jsonl')):
        for line in f.open(encoding='utf-8'):
            r = json.loads(line)
            m = meta[r['ledger_id']]
            if m['kind'] != 'individual' or m['parent']:
                continue
            by[r['ledger_id']].append(dict(
                account=r['account_id'], atype=r['account_type'], amt=Decimal(r['amount']),
                date=date.fromisoformat(r['posted_date']), desc=r['raw_description'], lang=lang[r['account_id']]))
    return list(by.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('build', type=Path)
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    real = [rt.load_train(rt.DEF_DIR)]
    sim = load_sim(a.build)
    hr, hs = held_out(real), held_out(sim)
    res = dict(build=str(a.build), sim_ledgers=len(sim), sim_rows=sum(map(len, sim)), real_rows=len(real[0]),
               n_groups=dict(real=len(hr['gap_cv']), sim=len(hs['gap_cv'])),
               ks={k: round(ks(hr[k], hs[k]), 4) for k in hr},
               median=dict(real={k: round(statistics.median(v), 3) for k, v in hr.items()},
                           sim={k: round(statistics.median(v), 3) for k, v in hs.items()}),
               rows_per_account_month=dict(real=rows_per_month(real), sim=rows_per_month(sim)),
               fingerprint=dict(real=shape(real), sim=shape(sim),
                                sim_en_accounts_only=shape([[r for r in rows if r['lang'] == 'en'] for rows in sim])))
    print(json.dumps(res, indent=1))
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
