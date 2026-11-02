"""Render DATA/eval-public.md (public, aggregates only) from eval-public.json + receipt.json. Household metrics are NOT included."""
from __future__ import annotations

import json
from pathlib import Path

PUB = Path('F:/projects/finance-models-data/v7/public_ledgers')
e = json.loads((PUB / 'eval-public.json').read_text(encoding='utf-8'))
r = json.loads((PUB / 'receipt.json').read_text(encoding='utf-8'))
MODELS = ('M0', 'M1', 'M2', 'M2L')


def f(x, n=3):
    return '-' if x is None else f'{x:.{n}f}'


def ci(b):
    return f"[{b['lo']:+.3f}, {b['hi']:+.3f}]"


def verdict(precs, ok):
    if any(p is None or p < .93 for p in precs):
        return 'calibration fail'
    return ok


L = []
A = L.append
A('# Public business ledgers: evaluation summary (aggregates only)\n')
A('Data: State of Delaware, State Employee Credit Card Transactions (Public Domain) and the Government of the District of Columbia, '
  'Office of Contracting and Procurement, Purchase Card Transactions (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/; used as a test set only, '
  'aggregates only, no rows redistributed). Retrieved 2026-11-02; window 2023-10-01 to 2026-09-30.\n')
A(f"Label map: `experiments/public_ledgers/label_map.yaml`, {r['label_map']['status']}, sha256 `{r['label_map']['sha256']}`. "
  f"Split hash (rows) `{r['split_hash_rows']}`. Mappable share A {r['mappable_share']['A']}, DC {r['mappable_share']['B']}.\n")
A('Labels are category-level MCC maps (audit non-U error 5.3% then 1.9%), not row-level human gold. Coverage is over mappable rows unless stated; '
  'predicted Other counts as abstention; target precision 0.95; a comparison row is a "calibration fail" if any model realized precision on that set is below 0.93.\n')
A('## Thresholds (fixed on A-dev, all rows)\n')
A('| model | threshold | A-dev coverage | A-dev precision |\n|---|---|---|---|')
for m in MODELS:
    t = e['a_dev_thresholds'][m]
    A(f"| {m} | {t['t']} | {f(t['tune']['coverage'])} | {f(t['tune']['precision'])} |")
A(f"\nM2 HGB config chosen on A-dev logloss: {e['hgb']['M2']['chosen']}; M2-L: {e['hgb']['M2L']['chosen']}. Mix: {e['weights']}.\n")
A('## Results by set (coverage / realized precision / coverage over all rows)\n')
A('| set | rows | ' + ' | '.join(MODELS) + ' |\n|---|---|' + '---|' * len(MODELS))
for s, d in e['public'].items():
    A(f"| {s} | {d['M0']['rows']} | " + ' | '.join(f"{f(d[m]['coverage'])} / {f(d[m]['precision'])} / {f(d[m]['coverage_all_rows'])}" for m in MODELS) + ' |')
A('\n## Paired vendor-group bootstrap (coverage gain, 95% CI, 1000 draws)\n')
A('| set | comparison | point | CI |\n|---|---|---|---|')
for s, d in e['public_diffs'].items():
    for k, v in d.items():
        A(f"| {s} | {k} | {v['point_cov_gain']:+.4f} | {ci(v['boot']['coverage_gain'])} |")
A('\n## Section 5 rows on public data\n')
du = e['public']['DC_unseen']
pd_ = e['public_diffs']
rows = [
    ('4', 'M0 on DC unseen, coverage at 0.95 target', '0.15-0.40', f(du['M0']['coverage']), '-', [du['M0']['precision']],
     'indicative; ' + ('below range' if du['M0']['coverage'] < .15 else 'in range')),
    ('5', 'M1 - M0, DC unseen', '+0.05..+0.20', f"{pd_['DC_unseen']['M1_minus_M0']['point_cov_gain']:+.3f}", ci(pd_['DC_unseen']['M1_minus_M0']['boot']['coverage_gain']),
     [du['M0']['precision'], du['M1']['precision']], 'CI lower > 0'),
    ('6', 'M2 - M0, DC unseen', '+0.10..+0.30', f"{pd_['DC_unseen']['M2_minus_M0']['point_cov_gain']:+.3f}", ci(pd_['DC_unseen']['M2_minus_M0']['boot']['coverage_gain']),
     [du['M0']['precision'], du['M2']['precision']], 'CI lower > 0'),
    ('6b', 'M2 - M2-L, DC unseen', '+0.03..+0.15', f"{pd_['DC_unseen']['M2_minus_M2L']['point_cov_gain']:+.3f}", ci(pd_['DC_unseen']['M2_minus_M2L']['boot']['coverage_gain']),
     [du['M2L']['precision'], du['M2']['precision']], 'CI lower > 0'),
    ('9', 'M2 - M0, A-test unseen', '> 0', f"{pd_['A_test_unseen']['M2_minus_M0']['point_cov_gain']:+.3f}", ci(pd_['A_test_unseen']['M2_minus_M0']['boot']['coverage_gain']),
     [e['public']['A_test_unseen']['M0']['precision'], e['public']['A_test_unseen']['M2']['precision']], 'gain > 0'),
]
A('| row | measure | expected | actual | CI | realized precision (models) | verdict |\n|---|---|---|---|---|---|---|')
for rid, meas, exp, act, c, precs, ok in rows:
    A(f"| {rid} | {meas} | {exp} | {act} | {c} | {', '.join(f(p) for p in precs)} | {verdict(precs, ok)} |")
v = e['variant_bank_style']
A('\nRow 8 (bank-style variant, M2, thresholds unchanged): ' + '; '.join(
    f"{s}: raw {f(e['public'][s]['M2']['coverage'])} / {f(e['public'][s]['M2']['precision'])} -> variant {f(v[s]['M2']['coverage'])} / {f(v[s]['M2']['precision'])} "
    f"(coverage drop {e['public'][s]['M2']['coverage'] - v[s]['M2']['coverage']:+.3f})" for s in ('DC', 'DC_unseen')) + f". {e['variant_note']}.\n")
A('Row 7 (household dev) is private and not reported here.\n')
A('## M2 versus M0 by ledger size (rows per month)\n')
A('| set:bucket | rows | M0 cov | M2 cov | M2-L cov | M2-M0 | M2-M2L | M0 prec | M2 prec |\n|---|---|---|---|---|---|---|---|---|')
for k, b in e['size_buckets'].items():
    A(f"| {k} | {b['rows']} | {f(b['M0_cov'])} | {f(b['M2_cov'])} | {f(b['M2L_cov'])} | {b['M2_minus_M0']:+.3f} | {b['M2_minus_M2L']:+.3f} | {f(b['M0_prec'])} | {f(b['M2_prec'])} |")
A('\n## M2 on DC: per-category precision and recall\n')
A('| category | rows | recall | precision |\n|---|---|---|---|')
for c, d in e['M2_DC_per_category'].items():
    A(f"| {c} | {d['rows']} | {f(d['recall'])} | {f(d['precision'])} |")
if 'posthoc_unseen_tuned' in e:
    p = e['posthoc_unseen_tuned']
    A('\n## Post-hoc supplement (not pre-registered): thresholds tuned on A-dev unseen rows only\n')
    A('| model | threshold | A-dev unseen coverage | precision |\n|---|---|---|---|')
    for m in MODELS:
        t = p['thresholds'][m]
        A(f"| {m} | {t['t']} | {f(t['tune']['coverage'])} | {f(t['tune']['precision'])} |")
    A('\n| set | ' + ' | '.join(MODELS) + ' |\n|---|' + '---|' * len(MODELS))
    for s, d in p['sets'].items():
        A(f'| {s} | ' + ' | '.join(f"{f(d[m]['coverage'])} / {f(d[m]['precision'])}" for m in MODELS) + ' |')
    A('\n| set | comparison | point | CI |\n|---|---|---|---|')
    for s, d in p['diffs'].items():
        for k, x in d.items():
            A(f"| {s} | {k} | {x['point_cov_gain']:+.4f} | {ci(x['boot']['coverage_gain'])} |")
A('\n## Caveats\n')
A('- Government p-card vendors, US, USD; no income side, no Canadian bank formats, no small-business mix. Not evidence of bank coverage.\n'
  '- Delaware and DC share the MCC vocabulary, so the label map is not independent of the label source; labels describe the merchant, not the purchase.\n'
  '- Identical-content rows (6.0% A, 7.9% DC) are kept as genuine repeats.\n'
  '- `seen` = PM synthetic lookup, v7 pools, A-train and household train keys, all as merchant_key_v2 of the descriptor truncated to 50 characters.\n')
(PUB / 'eval-public.md').write_text('\n'.join(L), encoding='utf-8')
print('written', len(L))
