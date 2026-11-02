"""Step 4 helpers: cross-source agreement, per-source mappable shares, false-unseen spot check, audit samples.

Reads DATA/rows/*.jsonl + label_map.yaml; writes DATA/audit/{agreement.json, audit_A_train_200.jsonl, audit_DC_slice1_200.jsonl,
false_unseen_dc_50.json}. Public data only. Audit samples carry descriptor, source label and assigned category so an
independent reviewer can judge them; the reviewer must not see model output.
"""
from __future__ import annotations

import difflib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import DATA, LabelMap  # noqa: E402


def rows():
    for p in sorted((DATA / 'rows').glob('*.jsonl')):
        with p.open(encoding='utf-8') as f:
            for line in f:
                yield json.loads(line)


def modal(c: Counter):
    return c.most_common(1)[0][0] if c else None


def main() -> None:
    lm = LabelMap(HERE / 'label_map.yaml')
    allrows = list(rows())
    out = {}
    # ---- cross-source agreement on payee groups present in both A and DC
    pure = {'A': defaultdict(Counter), 'B': defaultdict(Counter)}
    final = {'A': defaultdict(Counter), 'B': defaultdict(Counter)}
    for r in allrows:
        pc = lm.category(r['raw_description'], r['payee_group'], r['src_label'], use_overrides=False)
        pure[r['source']][r['payee_group']][pc] += 1
        final[r['source']][r['payee_group']][r['category'] or 'U'] += 1
    shared = sorted(set(pure['A']) & set(pure['B']))

    def agree(tab, weight_src):
        both = [(k, modal(tab['A'][k]), modal(tab['B'][k])) for k in shared]
        both_map = [(k, a, b) for k, a, b in both if a != 'U' and b != 'U']
        same = [x for x in both_map if x[1] == x[2]]
        w = lambda k: sum(tab[weight_src][k].values())
        return dict(shared_keys=len(shared), both_mappable=len(both_map), same=len(same),
                    key_agreement=round(len(same) / max(1, len(both_map)), 4),
                    row_weighted_agreement=round(sum(w(k) for k, _, _ in same) / max(1, sum(w(k) for k, _, _ in both_map)), 4),
                    mappable_rows_covered_by_both_mappable_A=sum(w(k) for k, _, _ in both_map))
    out['agreement_pure_map'] = agree(pure, 'A')
    out['agreement_with_overrides'] = agree(final, 'A')
    ex = [(k, modal(pure['A'][k]), modal(pure['B'][k]), sum(pure['A'][k].values()), sum(pure['B'][k].values()))
          for k in shared if modal(pure['A'][k]) != 'U' and modal(pure['B'][k]) != 'U' and modal(pure['A'][k]) != modal(pure['B'][k])]
    out['top_disagreements_pure_map'] = [dict(key=k, A=a, B=b, rows_A=na, rows_B=nb) for k, a, b, na, nb in sorted(ex, key=lambda x: -(x[3] + x[4]))[:25]]
    out['delaware_category_is_mcc_derived'] = True  # same vocabulary as DC MCC_DESCRIPTION (see sources.yaml); the 0.90 gate is formally skipped
    # ---- mappable share
    for s in 'AB':
        rs = [r for r in allrows if r['source'] == s]
        out[f'mappable_{s}'] = dict(rows=len(rs), mappable_with_overrides=round(sum(r['guide_mappable'] for r in rs) / len(rs), 4),
                                    mappable_pure_map=round(sum(lm.category(r['raw_description'], r['payee_group'], r['src_label'], False) != 'U' for r in rs) / len(rs), 4),
                                    unmappable_by_cause=dict(Counter(
                                        'family_or_key_override' if (not r['guide_mappable'] and lm.category(r['raw_description'], r['payee_group'], r['src_label'], False) != 'U')
                                        else 'source_label_U' for r in rs if not r['guide_mappable'])))
    # unmappable share of the top U source labels
    for s in 'AB':
        c = Counter(r['src_label'] for r in allrows if r['source'] == s and not r['guide_mappable'])
        out[f'top_U_labels_{s}'] = c.most_common(8)
    # ---- distinct labels / U categories used
    out['distinct_src_label'] = {s: len({r['src_label'].upper() for r in allrows if r['source'] == s}) for s in 'AB'}
    out['guide_categories_used'] = sorted({r['category'] for r in allrows if r['category']})
    out['mapped_categories_count'] = len(out['guide_categories_used'])
    # ---- false-unseen spot check: 50 DC test rows with seen=False (distinct mk2) vs closest A-train mk2
    atrain = sorted({r['mk2'] for r in allrows if r['source'] == 'A' and r['split'] == 'train' and r['mk2']})
    by_first = defaultdict(list)
    for k in atrain:
        by_first[k[:3]].append(k)
    rng = random.Random(20261102)
    unseen = sorted({r['mk2'] for r in allrows if r['split'] == 'test_dc' and not r['seen'] and r['mk2']})
    sample = rng.sample(unseen, 50)
    spot = []
    for k in sample:
        best = max(((difflib.SequenceMatcher(None, k, a).ratio(), a) for a in by_first.get(k[:3], [])), default=(0.0, None))
        spot.append(dict(dc_key=k, nearest_atrain=best[1], ratio=round(best[0], 3)))
    out['false_unseen_spot_check'] = dict(sampled=50, near_duplicate_ratio_ge_0_85=sum(s['ratio'] >= .85 for s in spot),
                                          note='automatic difflib screen (same first 3 chars); not a human judgement, entries in false_unseen_dc_50.json')
    (DATA / 'audit').mkdir(exist_ok=True)
    (DATA / 'audit' / 'false_unseen_dc_50.json').write_text(json.dumps(spot, indent=1), encoding='utf-8')
    # ---- audit samples. Round 1 files (audit_*_200.jsonl) are left untouched. Round 2 (re-audit) uses FRESH rows:
    # 200 new A-train rows disjoint from round 1 and 200 rows from DC slice 2. Blind copies hide the assigned category.
    seen_ids = set()
    old = DATA / 'audit' / 'audit_A_train_200.jsonl'
    if old.exists():
        seen_ids = {json.loads(l)['row_id'] for l in old.open(encoding='utf-8')}
    rng2 = random.Random(20261103)

    def dump2(stem, rs, n=200):
        rs = [r for r in rs if r['row_id'] not in seen_ids]
        pick = rng2.sample(rs, n)
        full = (DATA / 'audit' / f'{stem}.full.jsonl').open('w', encoding='utf-8', newline='\n')
        blind = (DATA / 'audit' / f'{stem}.blind.jsonl').open('w', encoding='utf-8', newline='\n')
        with full as f, blind as g:
            for r in pick:
                base = dict(row_id=r['row_id'], source=r['source'], raw_description=r['raw_description'], src_label=r['src_label'], amount=r['amount'])
                g.write(json.dumps(base, ensure_ascii=False) + '\n')
                f.write(json.dumps(dict(base, assigned_category=r['category'] or 'U', split=r['split']), ensure_ascii=False) + '\n')
    dump2('audit2_A_train_200', [r for r in allrows if r['source'] == 'A' and r['split'] == 'train'])
    dump2('audit2_DC_slice2_200', [r for r in allrows if r['split'] == 'dc_audit2'])
    (DATA / 'audit' / 'agreement.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
