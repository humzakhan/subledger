"""Local aggregate-only Step 0 diagnostics; never discovers private data."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import random
import re

from finlab.lab.review import CATEGORIES, merchant_key
from finlab.lab.train.trainers import Trainer

REPO = Path(__file__).resolve().parents[3]
# Distinct services have different purposes; never collapse to the parent brand.
NEVER_MERGE = ('uber eats', 'uber trip', 'uber one', 'uber', 'amzn mktp', 'amazon prime',
               'apple com bill', 'apple store', 'walmart pharmacy', 'walmart')


def merchant_key_v2(value: str) -> str:
    key = merchant_key(re.sub(r'^(?:(?:SQ|TST|PAYPAL|CLOVER)\s*\*\s*)+', '', value, flags=re.I))
    key = re.sub(r'\b(?:store|terminal|term|ref|id)\s*\d+\b', '', key)
    # Drop numeric ids but keep brands that start with a digit (1password, 7eleven).
    key = re.sub(r'\b(?:\d+|[a-z]*\d{4,}[a-z0-9]*)\b', '', key)
    key = re.sub(r'\s+(?:(?:toronto|montreal|quebec|ottawa|vancouver|calgary|edmonton|winnipeg|halifax)\s+)?(?:on|qc|bc|ab|mb|sk|ns|nb|nl|pe|nt|nu|yt)$', '', key.strip())
    key = re.sub(r'\s+[a-z]*\d[a-z0-9]*$', '', key)
    key = ' '.join(key.split())
    compact = key.replace(' ', '')
    for protected in NEVER_MERGE:
        # Service names may be glued (UBER CANADA/UBEREATS); bare brands must lead the key.
        if (' ' in protected and protected.replace(' ', '') in compact) or key == protected or key.startswith(protected + ' '):
            return protected
    return key


def load(path: Path) -> list[dict]:
    if path.stat().st_size > 32 * 1024 * 1024: raise ValueError('size_limit')
    with path.open(encoding='utf-8-sig') as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    if len(rows) > 100000: raise ValueError('row_limit')
    return rows


def write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n', encoding='utf-8')


def lexicon() -> dict:
    import yaml
    from finlab.lab.evaluate.taxonomy import L3_TO_REAL
    source = REPO / 'experiments/statement-trial/merchant_lexicon.yaml'
    data = yaml.safe_load(source.read_text(encoding='utf-8'))
    aliases = dict(zip(('groceries','dining_coffee','transportation','fuel','shopping_retail','housing','utilities_telecom','subscriptions_software','entertainment','travel','health_pharmacy','personal_care','education','insurance','gifts_donations','professional_services','other'),
                       (CATEGORIES[i] for i in (3,4,5,6,7,8,9,10,11,12,13,14,15,16,19,20,22))))
    groups = defaultdict(set)
    for brand in data['brands']:
        label = L3_TO_REAL.get(brand['category'], aliases.get(brand['category']))
        if label not in CATEGORIES: continue
        for name in [brand['canonical_name'], *brand.get('spellings', [])]:
            key = merchant_key_v2(name)
            # Mixed retailers/processors/plain Uber do not establish purpose.
            if key in {'uber','paypal','amazon','costco','walmart'}: continue
            groups[key].add(label)
    entries = {k: next(iter(v)) for k,v in sorted(groups.items()) if k and len(v)==1}
    payload = {'version': 1, 'entries': entries, 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
               'taxonomy_sha256': sha(CATEGORIES), 'crosswalk_sha256': sha(L3_TO_REAL)}
    payload['source'] = 'experiments/statement-trial/merchant_lexicon.yaml'
    payload['crosswalk'] = aliases
    return {**payload, 'sha256': sha(payload)}


def sha(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def lex_predict(row: dict, entries: dict) -> str | None:
    key = merchant_key_v2(row['raw_description'])
    hits = [(len(k), v) for k,v in entries.items() if key == k or key.startswith(k+' ')]
    if not hits: return None
    longest = max(n for n,_ in hits)
    labels = {v for n,v in hits if n == longest}
    return next(iter(labels)) if len(labels)==1 else None


def metrics(records: list[dict]) -> dict:
    n = len(records); covered = sum(r['pred'] is not None for r in records)
    correct = sum(r['pred']==r['gold'] for r in records)
    return {'rows': n, 'correct': correct, 'accuracy': correct/n if n else None,
            'coverage': covered/n if n else None, 'precision_at_coverage': correct/covered if covered else None,
            'abstained': sum(r['pred'] is None for r in records),
            'wrong': sum(r['pred'] is not None and r['pred']!=r['gold'] for r in records)}


def cv(rows: list[dict], dev: list[dict] | None = None) -> dict:
    if len({r['id'] for r in rows})!=len(rows): raise ValueError('duplicate_id')
    for r in rows + (dev or []):
        if r['gold'] not in CATEGORIES: raise ValueError('category')
    if dev is not None and ({r['statement_id'] for r in rows} & {r['statement_id'] for r in dev}):
        raise ValueError('dev_statement_overlap')
    folds = [(rows, dev)] if dev is not None else [([r for r in rows if r['statement_id']!=s], [r for r in rows if r['statement_id']==s]) for s in sorted({r['statement_id'] for r in rows})]
    if len(folds)>200: raise ValueError('fold_limit')
    if dev is None and len(folds)<2: raise ValueError('two_statements_required')
    entries = lexicon()['entries']; results = defaultdict(list)
    for train, held in folds:
        history = defaultdict(set)
        for r in train: history[r.get('merchant_key') or merchant_key(r['raw_description'])].add(r['gold'])
        if len({r['gold'] for r in train})<2: raise ValueError('two_training_classes_required')
        model = Trainer('tfidf', {'C':1., 'max_iter':200, 'threshold':.5}, 42)
        model.fit(train, [1.] * len(train))
        predictions = model.predict([{**r,'txn_id':r['id']} for r in held])
        for r,p in zip(held,predictions):
            key = r.get('merchant_key') or merchant_key(r['raw_description']); known = history.get(key,set())
            lookup = next(iter(known)) if len(known)==1 else None
            for name,pred in [('lookup',lookup),('tfidf',p['category']),('lexicon',lex_predict(r,entries))]:
                results[name].append({'gold':r['gold'],'pred':pred,'seen':key in history,'lex':lex_predict(r,entries)})
    report = {}
    for name, scored in results.items():
        errors = [r for r in scored if r['pred']!=r['gold']]
        unseen = [r for r in errors if not r['seen']]
        remaining = sum(r['lex']!=r['gold'] for r in unseen)
        report[name] = {**metrics(scored), 'errors':len(errors), 'unseen_errors':len(unseen),
            'unseen_error_fraction':len(unseen)/len(errors) if errors else 0., 'unseen_after_lexicon':remaining,
            'go':bool(errors and len(unseen)/len(errors)>=.35 and len(unseen)>=20 and remaining>=10),
            'by_seen':{k:metrics([r for r in scored if r['seen']==v]) for k,v in [('seen',True),('unseen',False)]},
            'per_class':{c:metrics([r for r in scored if r['gold']==c]) for c in CATEGORIES}}
    return {'folds':len(folds), 'go':report['tfidf']['go'], 'models':report}


def keys(rows: list[dict], out: Path) -> dict:
    before = defaultdict(list); after = defaultdict(list)
    for r in rows:
        before[merchant_key(r['raw_description'])].append(r)
        after[merchant_key_v2(r['raw_description'])].append(r)
    merges = [v for v in after.values() if len({merchant_key(r['raw_description']) for r in v})>1]
    sample = random.Random(20261031).sample(merges, min(30,len(merges)))
    write(out, {'version':2, 'never_merge':NEVER_MERGE, 'merges':sample})
    def purity(groups):
        return sum(max(Counter(r['gold'] for r in v).values()) for v in groups.values())/len(rows) if rows else None
    return {'rows':len(rows),'groups_before':len(before),'groups_after':len(after),
            'compression':1-len(after)/len(before) if before else 0.,'purity_before':purity(before),'purity_after':purity(after),
            'merged_groups':len(merges),'sampled_merges':len(sample),
            'over_merges':sum(len({r['gold'] for r in v})>1 for v in merges),
            'under_merge_proxy':sum(len(v)-1 for v in _under(after).values())}


def _under(groups: dict) -> dict:
    # Proxy only: remaining numeric/processor variants; same category alone is not identity.
    result = defaultdict(set)
    for key in groups:
        result[re.sub(r'\W|\d','',key)].add(key)
    return result


def matcher(rows: list[dict], positives: list[dict], days: int) -> dict:
    if days<0: raise ValueError('days')
    if len(rows)>10000: raise ValueError('matcher_row_limit')
    byid = {r.get('txn_id',r.get('id')):r for r in rows}
    if len(byid)!=len(rows): raise ValueError('duplicate_id')
    buckets = defaultdict(list); candidates = {}; bonus = 0
    for tid,r in byid.items():
        amount = Decimal(r['amount'])
        # Card statements record debits as positive; flip to the cardholder's cash view.
        if str(r.get('sign_convention', '')).startswith('card-debit-positive'): amount = -amount
        if not amount.is_finite(): raise ValueError('amount')
        buckets[abs(amount)].append((tid,r,amount,date.fromisoformat(r['txn_date'])))
    for bucket in buckets.values():
        for i,(aid,a,amount,adate) in enumerate(bucket):
            for bid,b,bamount,bdate in bucket[i+1:]:
                if amount*bamount>=0 or a['account']==b['account'] or abs((adate-bdate).days)>days: continue
                score = int(bool(re.search(r'payment|transfer|paiement|virement', a['raw_description']+' '+b['raw_description'], re.I)))
                candidates[frozenset((aid,bid))] = score; bonus += score
                if len(candidates)>1000000: raise ValueError('candidate_limit')
    pairs = {frozenset((p['txn_a'],p['txn_b'])) for p in positives if p.get('label', True) in (True,'positive','true')}
    if any(len(p)!=2 or not p<=byid.keys() for p in pairs): raise ValueError('positive_endpoints')
    return {'transactions':len(rows),'positives':len(pairs),'candidates':len(candidates),'keyword_bonus_candidates':bonus,
            'recall':len(pairs & candidates.keys())/len(pairs) if pairs else None,
            'candidates_per_positive':len(candidates)/len(pairs) if pairs else None}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__); sub = parser.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('cv'); p.add_argument('rows',type=Path); p.add_argument('--dev',type=Path); p.add_argument('--labels',type=Path)
    p = sub.add_parser('lexicon'); p.add_argument('--out',type=Path,required=True)
    p = sub.add_parser('keys'); p.add_argument('rows',type=Path); p.add_argument('--out',type=Path,required=True)
    p = sub.add_parser('matcher-baseline'); p.add_argument('rows',type=Path); p.add_argument('--pairs',type=Path,required=True); p.add_argument('--days',type=int,default=5)
    args = parser.parse_args()
    try:
        if args.cmd=='lexicon':
            artifact = lexicon(); write(args.out,artifact); result = {'entries':len(artifact['entries'])}
        elif args.cmd=='keys': result = keys(load(args.rows),args.out)
        elif args.cmd=='matcher-baseline': result = matcher(load(args.rows),load(args.pairs),args.days)
        else:
            if bool(args.dev)!=bool(args.labels): raise ValueError('dev_labels_together')
            dev = None
            if args.dev:
                labels = load(args.labels); mapped = {r['txn_id']:r['category'] for r in labels}
                if len(mapped)!=len(labels): raise ValueError('duplicate_labels')
                source = load(args.dev); ids = {r.get('id',r.get('txn_id')) for r in source}
                if not mapped.keys()<=ids: raise ValueError('unknown_dev_label')
                dev = [{**r,'id':r.get('id',r.get('txn_id')),'gold':mapped[r.get('id',r.get('txn_id'))]} for r in source if r.get('id',r.get('txn_id')) in mapped]
                if not dev: raise ValueError('empty_dev')
            result = cv(load(args.rows),dev)
        print(json.dumps(result,sort_keys=True))
    except (ValueError, KeyError, OSError):
        parser.exit(2,'diagnostic_input_error\n')


if __name__=='__main__': main()
