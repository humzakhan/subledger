"""Build provisional Delaware-only E-dev; never reads mixed-source row shards."""
from __future__ import annotations

import hashlib
import json
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
# Existing public builder imports definitions only; main() is never invoked.
from experiments.public_ledgers.build import LabelMap, payee_group, window_of
from ledger_features import feature_key
from experiments.opencat.eval.manifest import freeze, verify, sha256

DATA = Path('F:/projects/finance-models-data/v7/public_ledgers')
OUT = Path('F:/projects/finance-models-data/opencat/edev-v0')
SEED = 20261116
# Three handwritten alternatives in category-guide order; no model generation.
RENAMES = [
 'Earnings|Incoming earnings|Earned income',
 'Own-account movements|Transfers between owned accounts|Internal account transfers',
 'Card balance settlement|Credit card repayments|Card account payments',
 'Grocery purchases|Supermarket shopping|Food and household groceries',
 'Restaurants and cafes|Prepared meals and coffee|Dining purchases',
 'Transit and parking|Passenger transportation|Local transport',
 'Vehicle fuel|Motor fuel|Fuel purchases',
 'Retail purchases|Merchandise shopping|General retail',
 'Home costs|Rent and mortgage|Housing expenses',
 'Utility and phone bills|Energy and connectivity|Utilities and communications',
 'Software and digital subscriptions|Digital service subscriptions|Software licences',
 'Leisure and nightlife|Recreation and entertainment|Events and leisure',
 'Trips and lodging|Travel services|Accommodation and airfare',
 'Medical and pharmacy|Healthcare purchases|Health services and medicines',
 'Grooming services|Personal grooming|Personal care services',
 'Tuition and courses|Learning expenses|Educational services',
 'Insurance premiums|Coverage premiums|Insurance costs',
 'Service fees and interest|Account charges|Fees and charged interest',
 'Taxes and public charges|Government charges|Tax payments',
 'Charitable giving and gifts|Donations and gifts|Gifts and contributions',
 'Professional service fees|Specialist services|Professional fees',
 'Cash deposits and withdrawals|ATM transactions|Cash movements',
 'Unestablished purpose|Unclassified purpose|Other purposes',
]


def digest(domain: str, key: str) -> str:
    return hashlib.sha256(f'{SEED}:{domain}:{key}'.encode('utf-8')).hexdigest()


def bucket(domain: str, key: str) -> int:
    return int(digest(domain, key), 16) % 100


def dump(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> None:
    if OUT.exists():
        raise FileExistsError(f'Refusing to replace existing freeze: {OUT}')
    lm = LabelMap(ROOT / 'experiments/public_ledgers/label_map.yaml')
    if lm.version != 'public-map-1' or not lm.status.startswith('FROZEN'):
        raise ValueError('Expected frozen public-map-1')
    guide = []
    for line in (ROOT / 'docs/category-guide.md').read_text(encoding='utf-8').splitlines():
        if line.startswith('- ') and ': ' in line:
            label, desc = line[2:].split(': ', 1)
            guide.append(dict(cat_id=label, label=label, description=desc))
    assert len(guide) == len(RENAMES) == 23
    ledgers = {}
    with (DATA / 'ledgers.jsonl').open(encoding='utf-8') as f:
        for line in f:
            meta = json.loads(line)
            if meta['source'] == 'A':
                ledgers[(meta['unit'], meta['window'], meta['sub'])] = meta
    agency = set()
    vendors = set()
    pools = defaultdict(list)
    native_counts = Counter()
    all_native_by_ledger = defaultdict(set)
    dropped = 0
    missing_ledger = 0
    parsed = DATA / 'parsed/delaware_state_cards.jsonl'
    with parsed.open(encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            if r['source'] != 'A':
                raise ValueError('Non-Delaware parsed row')
            key = payee_group(r['raw_description'])
            agency.add(r['unit'])
            vendors.add(key)
            native_counts[r['src_label']] += 1
            w = window_of(r['posted_date'])
            initial_meta = ledgers.get((r['unit'], w, 0))
            resolved_meta = None
            if initial_meta is not None:
                sub = int(hashlib.sha256(feature_key(r['raw_description']).encode()).hexdigest(), 16) % initial_meta['k']
                resolved_meta = ledgers[(r['unit'], w, sub)]
                all_native_by_ledger[resolved_meta['ledger_id']].add(r['src_label'])
            cat = lm.category(r['raw_description'], key, r['src_label'])
            if cat == 'U':
                dropped += 1
                continue
            assert cat in {c['cat_id'] for c in guide}
            a = bucket('agency', r['unit'])
            if a < 70 or bucket('vendor', key) < 80:
                continue
            meta = resolved_meta
            if meta is None:
                missing_ledger += 1
                continue
            r.update(vendor_key=key, category=cat, ledger_id=meta['ledger_id'])
            pools['select' if a < 85 else 'calib'].append(r)
    reserved = dict(seed=SEED, vendor_key_status='provisional canon_key, not NSI brand identity',
        hash_rule="int(sha256(UTF8(f'{seed}:{domain}:{key}')).hexdigest(),16) % 100",
        agency_rule='agency domain: <70 train pool; 70..84 select; 85..99 calib',
        vendor_rule='vendor domain: <80 train vendors; 80..99 dev vendors',
        train_rule='train agencies AND train vendors; exclude every reserved agency OR vendor',
        dev_agency_units={s: sorted(u for u in agency if (70 <= bucket('agency', u) < 85 if s == 'select' else bucket('agency', u) >= 85)) for s in ('select', 'calib')},
        dev_vendor_keys=sorted(k for k in vendors if bucket('vendor', k) >= 80))
    OUT.mkdir(parents=True)
    dump(OUT / 'reserved.json', reserved)
    report = {'seed': SEED, 'rows_dropped_U': dropped, 'dev_rows_without_existing_ledger': missing_ledger,
        'reserved_agencies': {s: len(v) for s, v in reserved['dev_agency_units'].items()},
        'reserved_vendor_keys': len(reserved['dev_vendor_keys']), 'sets': {}}
    examples_report = []
    for split in ('select', 'calib'):
        by_ledger = defaultdict(list)
        for r in pools[split]:
            by_ledger[r['ledger_id']].append(r)
        selected = []
        for rows in by_ledger.values():
            selected.extend(sorted(rows, key=lambda r: digest('sample', r['src_row_hash']))[:60])
        selected = sorted(selected, key=lambda r: digest('sample', r['src_row_hash']))[:6000]
        twin_ids = {r['src_row_hash'] for r in sorted(selected, key=lambda r: digest('twin', r['src_row_hash']))[:1500]}
        contexts = {}
        native_by_ledger = {}
        for lid, rows in by_ledger.items():
            rows.sort(key=lambda r: (r['posted_date'], r['src_row_hash']))
            contexts[lid] = ([r['posted_date'] for r in rows], rows)
            native_by_ledger[lid] = all_native_by_ledger[lid]
        episodes = []
        for r in selected:
            eid = f"edev-v0-{split}-{r['src_row_hash']}"
            base = dict(episode_id=eid+'-canonical-k0', ledger_id=r['ledger_id'], source='A', jurisdiction='Delaware',
                taxonomy_id='guide23-v1', taxonomy_kind='canonical', k=0, rename_of=None,
                vendor_key=r['vendor_key'], unseen_vendor=True, candidates=guide, gold_cat_id=r['category'],
                tags=['k0', 'delaware'], text=r['raw_description'], amount=r['amount'], date=r['posted_date'],
                native_label=r['src_label'], unit=r['unit'], src_row_hash=r['src_row_hash'], examples=[])
            episodes.append(base)
            labels = sorted(native_by_ledger[r['ledger_id']] - {r['src_label']}, key=lambda x: digest('native:'+eid, x))[:29]
            for label, _ in sorted(native_counts.items(), key=lambda x: (-x[1], x[0])):
                if len(labels) >= 29:
                    break
                if label != r['src_label'] and label not in labels:
                    labels.append(label)
            labels.append(r['src_label'])
            labels.sort(key=lambda x: digest('candidate-order:'+eid, x))
            episodes.append(dict(base, episode_id=eid+'-native-k0', taxonomy_id='delaware-mcc', taxonomy_kind='native',
                candidates=[dict(cat_id=x, label=x, description='') for x in labels], gold_cat_id=r['src_label']))
            dates, history = contexts[r['ledger_id']]
            ix = bisect_left(dates, r['posted_date'])
            if int(digest('k4', r['src_row_hash']), 16) % 3 == 0 and ix >= 4:
                examples = [dict(text=x['raw_description'], amount=x['amount'], date=x['posted_date'],
                    gold_cat_id=x['category'], label=x['category'], src_row_hash=x['src_row_hash']) for x in history[ix-4:ix]]
                episodes.append(dict(base, episode_id=eid+'-canonical-k4', k=4, tags=['k4', 'delaware'], examples=examples))
            if r['src_row_hash'] in twin_ids:
                candidates = []
                for c, variants in zip(guide, RENAMES):
                    v = int(digest('rename:'+eid, c['cat_id']), 16) % 3
                    label = variants.split('|')[v]
                    desc = ['Covers: ', 'Category for: ', 'Includes: '][v] + c['description'][0].lower() + c['description'][1:]
                    candidates.append(dict(c, label=label, description=desc))
                episodes.append(dict(base, episode_id=eid+'-renamed-k0', taxonomy_kind='renamed', rename_of=base['episode_id'], candidates=candidates))
        folder = OUT / split
        folder.mkdir()
        dump(folder / 'reserved.json', reserved)
        provenance = dict(parsed_sha256=sha256(parsed), label_map_sha256=lm.sha256,
            builder_sha256=sha256(Path(__file__)), guide_sha256=sha256(ROOT / 'docs/category-guide.md'),
            seed=SEED, context_rule='Strictly earlier mapped dev-vendor rows in the same ledger and split only')
        dump(folder / 'provenance.json', provenance)
        with (folder / 'episodes.jsonl').open('w', encoding='utf-8', newline='\n') as f:
            for ep in episodes:
                f.write(json.dumps(ep, ensure_ascii=False, sort_keys=True)+'\n')
        freeze(folder, SEED, 'Provisional Delaware E-dev v0; mapped public proxy; vendor identity provisional.', sealed=False)
        verify(folder)
        report['sets'][split] = dict(sampled_rows=len(selected), episodes=len(episodes),
            counts=dict(Counter(f"{e['taxonomy_kind']}/k{e['k']}" for e in episodes)),
            ledgers=len({r['ledger_id'] for r in selected}), agencies=len({r['unit'] for r in selected}),
            eligible_rows=len(pools[split]), canonical_gold_distribution={c['cat_id']: sum(r['category']==c['cat_id'] for r in selected) for c in guide},
            manifest_sha256=sha256(folder / 'manifest.json'), verified=True)
        examples_report.extend([e for e in episodes if e['taxonomy_kind']=='canonical' and e['k']==0][:5])
    target = ROOT / 'reports/opencat/s0c-edev.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# S0c provisional frozen E-dev\n\nBuilt 2026-11-16; public Delaware only. No DC rows read. No training data built.\n\n'
        'Canonical distribution counts unique sampled base rows, excluding twins and k4 copies. '
        'U drops cover the full Delaware parsed input. Native distractors and global frequencies cover all Delaware native labels, including unmappable rows; episode gold is mapped only. '
        'Context uses only earlier dev-vendor rows, preserving train exclusion.\n\n```json\n'+json.dumps(report, indent=2)+'\n```\n\n'
        'Open questions: replace provisional two-token vendor keys with NSI identity before release? '
        'Agency grouping and government-card labels make this a proxy, with sparse or absent household classes. '
        'No model scores or mapping audit were performed.\n\n## Ten public canonical episodes\n\n```json\n'
        +json.dumps(examples_report, ensure_ascii=False, indent=2)+'\n```\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
