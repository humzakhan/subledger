"""Bounded synthetic generation and content-free CLI reporting."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
from typing import Any

from finlab.lab.diagnose import merchant_key_v2, sha
from finlab.lab.profile import Row, account_kind, build, compare
from finlab.lab.review import CATEGORIES

HERE = Path(__file__).parent
# Illustrative transaction-frequency priors; not StatCan expenditure percentages.
WEIGHTS = [6, 3, 3, 20, 18, 7, 5, 12, 3, 5, 4, 4, 2, 3, 2, 1, 2, 1, 1, 1, 1, 2, 1]
MEDIANS = [2800, 350, 600, 65, 24, 18, 65, 70, 1650, 95, 18, 38, 320, 32, 45, 180, 110, 8, 140, 30, 180, 80, 40]

def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> Any:
    if path.stat().st_size > 128 * 1024**2:
        raise ValueError('size_limit')
    return json.loads(path.read_text(encoding='utf-8-sig'))


def rows(path: Path) -> list[dict]:
    if path.stat().st_size > 128 * 1024**2:
        raise ValueError('size_limit')
    result = []
    with path.open(encoding='utf-8-sig') as stream:
        for line in stream:
            if len(line) > 65536 or len(result) >= 500000:
                raise ValueError('row_limit')
            result.append(json.loads(line))
    return result


def write(path: Path, value: Any) -> None:
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')


def jsonl(path: Path, values: list[dict]) -> None:
    with path.open('x', encoding='utf-8') as stream:
        for value in values:
            stream.write(json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)+'\n')


def lexicon() -> dict:
    import yaml
    path = HERE / 'lexicon/merchants.yaml'
    if digest(path) != path.with_suffix('.sha256').read_text().strip():
        raise ValueError('lexicon_hash')
    result = yaml.safe_load(path.read_text(encoding='utf-8'))
    if result['taxonomy_sha256'] != sha(CATEGORIES):
        raise ValueError('taxonomy_hash')
    return result


def account_shares(profile: dict) -> dict[str, float]:
    """Retained row counts, not counts of account-month bins; unknowns use prior."""
    aliases = {'checking': 'chequing', 'card': 'credit_card', 'credit-card': 'credit_card'}
    hist = profile.get('histograms', {})
    for feature in ('account_type', 'month_account'):
        counts = Counter()
        for key, value in hist.get(feature, {}).items():
            account = aliases.get(key.split('/')[0], key.split('/')[0])
            if account == 'unknown' or account in ('credit_card', 'chequing', 'savings'):
                if not isinstance(value, (int, float)) or not 0 <= value < float('inf'):
                    raise ValueError('account_share')
                counts[account] += value
        # Profiles map unrecognized card types to unknown; then the observed split is unusable.
        if sum(counts.values()) and counts['unknown'] <= .1 * sum(counts.values()):
            return {a: counts[a] / sum(counts.values()) for a in ('credit_card', 'chequing', 'savings')}
    return dict(credit_card=.85, chequing=.12, savings=.03)


def descriptor(entry: dict, rng: Any) -> str:
    """Transaction-level formatting; frozen lexicon remains an identity inventory."""
    name = entry['name']
    processor = str(rng.choice(['', 'SQ *', 'TST*', 'PAYPAL *'], p=[.85, .05, .04, .06]))
    city, province = [('MONTREAL','QC'), ('MONTREAL','QC'), ('MONTREAL','QC'),
                      ('MONTR\u00c9AL','QC'), ('LAVAL','QC'), ('LONGUEUIL','QC'),
                      ('QUEBEC','QC'), ('TORONTO','ON'), ('OTTAWA','ON')][int(rng.integers(9))]
    case = int(rng.integers(3))
    city = city if case == 0 else city.title() if case == 1 else city.lower()
    if rng.random() < .025:
        city = city.replace('\u00c9', '\ufffd').replace('\u00e9', '\ufffd')
    style = int(rng.choice(8, p=[.35,.16,.14,.13,.06,.06,.04,.06]))
    number = str(int(rng.integers(10**9, 10**10)))
    store = str(int(rng.integers(10**int(rng.integers(2,6))))).zfill(int(rng.integers(3,7)))
    suffix = ['', ' '+city, ' '+city+' '+province,
              ' '+str(rng.choice(['','#']))+store+' '+city,
              ' '+number, ' '+number, ' HTTPS://HELP.'+str(rng.choice(['XX','PA','SERV'])),
              str(rng.choice(['  ','   ']))+city][style]
    if style == 5:
        processor = 'PAYPAL *'
    prefix = str(rng.choice(['B12 ', 'X ', 'A07 '])) if rng.random() < .04 else ''
    return prefix+processor+name+suffix


def descriptor_target(profile: dict, account: str, rng: Any) -> tuple[int, int] | None:
    """Optional v1 aggregates; suppressed or absent distributions use legacy output."""
    spec = profile.get('account_descriptors', {}).get(account_kind(account), {})
    histograms = []
    for name, cap in (('length', 80), ('tokens', 32)):
        hist = spec.get(name, {})
        if not hist:
            return None
        if len(hist) > cap or any(not str(k).isdigit() or not 1 <= int(k) <= cap
                                  or not isinstance(v, int) or not 0 < v <= 100000 for k, v in hist.items()):
            raise ValueError('descriptor_histogram')
        histograms.append(hist)
    lengths, tokens = histograms
    def sample(hist: dict) -> int:
        return int(rng.choice(list(hist), p=[v / sum(hist.values()) for v in hist.values()]))
    width, share = spec.get('column_width'), spec.get('truncation_share')
    if width is not None and share is not None:
        if not isinstance(width, int) or not 1 <= width <= 80 or not isinstance(share, (int, float)) or not 0 <= share <= 1:
            raise ValueError('descriptor_truncation')
        length = width if rng.random() < share else sample({k:v for k,v in lengths.items() if int(k) != width} or lengths)
    else:
        length = sample(lengths)
    feasible = {k:v for k,v in tokens.items() if int(k) <= (length + 1) // 2}
    return length, sample(feasible) if feasible else 1


# Bank-generated lines (payroll, transfers, payments, fees) carry no merchant location.
UNLOCATED = {'Income', 'Internal transfer', 'Credit card payment', 'Fees & interest', 'Government & taxes'}


def targeted_descriptor(desc: str, target: tuple[int, int], rng: Any, located: bool = True) -> str:
    """Extend the descriptor with optional ordered fields, then slice mid-word.

    Fields are only appended while shorter than the sampled length; bounded
    random field subsets are searched for the sampled token count.
    """
    length, tokens = target
    best = desc[:length]
    error = abs(len(best.split()) - tokens)
    for _ in range(48):
        if not error:
            break
        fields = []
        if located:
            fields += [str(rng.choice(['MONTREAL QC', 'LAVAL QC', 'TORONTO ON', 'QC'])),
                       str(rng.choice(['STORE ', '#', ''])) + str(int(rng.integers(1, 10000)))]
        fields.append(str(rng.choice(['REF ', 'PHONE ', ''])) + str(int(rng.integers(10**5, 10**10))))
        line = desc
        for field in fields:
            if len(line) >= length:
                break
            if rng.random() < .7:
                line += ' ' + field
        candidate = line[:length]
        delta = abs(len(candidate.split()) - tokens)
        if delta < error:
            best, error = candidate, delta
    return best


def generate(profile_path: Path, persons: int, months: int, seed: int, out: Path) -> dict:
    import numpy as np
    if not 2 <= persons <= 1000 or not 1 <= months <= 36 or persons * months > 10000 or seed < 0:
        raise ValueError('generation_limit')
    profile = load(profile_path)
    if profile.get('contract') != 'finlab.profile.v1':
        raise ValueError('profile_contract')
    inventory = lexicon()
    by_cat = {c: [e for e in inventory['entries'] if e['category'] == c] for c in CATEGORIES}
    # Convert household expenditure shares to approximate transaction frequency
    # using authored typical amounts; remaining categories are explicit assumptions.
    spend = [0, 0, 0, 10.7, 5.0, 9.0, 6.8, 10, 32.1, 5, 2, 5, 4, 3, 1, 1, 2, .5, .5, 1, .5, .5, .9]
    prior = np.array([spend[i] / MEDIANS[i] for i in range(len(CATEGORIES))])
    prior[:3] = [.002, .003, .003]
    prior /= prior.sum()
    observed = profile.get('histograms', {}).get('category', {})
    weights = np.array([max(prior[i] * .25, observed.get(c, 0)) for i,c in enumerate(CATEGORIES)], dtype=float)
    weights /= weights.sum()
    # Suppressed category bins still receive a public-prior floor after normalization.
    weights = .8 * weights + .2 * prior
    shares = account_shares(profile)
    children = np.random.SeedSequence(seed).spawn(persons)
    all_rows: list[dict] = []; pairs: list[dict] = []
    for person, child in enumerate(children):
        rng = np.random.Generator(np.random.PCG64(child))
        mix = rng.dirichlet(60 * weights)
        # Reserve ~1% for multi-field airline/hotel descriptors, including when
        # small/suppressed profiles have almost no travel observations.
        travel = CATEGORIES.index('Travel')
        mix[travel] = 0
        mix *= .99 / mix.sum()
        mix[travel] = .01
        group = f'p{person:05d}'
        split = 'val' if person % 5 == 0 else 'train'
        max_length = {a: int(rng.integers(23, 41)) if a == 'credit_card' else int(rng.integers(35, 61)) for a in shares}
        recurring: dict[str, tuple[dict, Decimal]] = {}
        pools: dict[str, list[dict]] = defaultdict(list)
        def amount(category: str) -> Decimal:
            qs = profile.get('amount_quantiles', {}).get(category, {}) if category not in ('Housing','Income') else {}
            vals = sorted(Decimal(v) for v in qs.values())
            if vals:
                v = vals[int(rng.integers(len(vals)))] * Decimal(str(rng.uniform(.85, 1.15)))
            else:
                v = Decimal(str(rng.lognormal(np.log(MEDIANS[CATEGORIES.index(category)]), .55)))
            return max(Decimal('.01'), v.quantize(Decimal('.01')))
        def emit(category: str, account: str, day: date, value: Decimal, entry: dict | None = None, refund: bool = False, explicit: str | None = None) -> dict:
            entry = entry or by_cat[category][int(rng.integers(len(by_cat[category])))]
            desc = explicit or descriptor(entry, rng)
            if refund: desc = 'REMBOURSEMENT '+desc
            target = descriptor_target(profile, account, rng)
            desc = targeted_descriptor(desc, target, rng, category not in UNLOCATED) if target else desc[:max_length[account]]
            # Supplementary travel fields survive the primary descriptor column cap.
            if category == 'Travel':
                desc += f' YUL YYZ TICKET {int(rng.integers(10**12, 10**13))} HOTEL REF {int(rng.integers(100000, 1000000))}'
            if account == 'credit_card' and category == 'Travel' and rng.random() < .3:
                currency, word, low, high = [
                    ('USD','DOLLAR','1.36','1.43'), ('MXN','PESO','.070','.078'),
                    ('EUR','EURO','1.45','1.55'), ('GBP','POUND','1.70','1.80')][int(rng.integers(4))]
                country = {'USD':'UNITED STATES ', 'MXN':'MEXICAN ', 'EUR':'', 'GBP':'BRITISH '}
                rate = (Decimal(low)+(Decimal(high)-Decimal(low))*Decimal(str(rng.random()))).quantize(Decimal('.00001'))
                original = (abs(value)/rate).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
                posted = (original*rate).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
                value = posted.copy_sign(value)
                desc += f" {(country[currency] if rng.random() < .5 else '')}{word}{original} @ {rate}"
            raw = -value if account != 'credit_card' else value
            item = dict(id=f'{group}r{len(all_rows):08d}', group=group, statement_id=f'{group}-{account}-{day:%Y%m}', raw_description=desc, gold=category, amount=str(raw), txn_date=day.isoformat(), account=f'{group}-{account}', account_type=account, sign_convention='card-debit-positive' if account == 'credit_card' else 'bank-debit-negative', merchant_key=merchant_key_v2(desc), split=split, refund=refund)
            all_rows.append(item)
            return item
        for month in range(months):
            start = date(2024 + month // 12, month % 12 + 1, 1)
            # Reserve 1-2 large bank flows; ordinary rows fill residual account shares.
            flows = ['Income'] + (['Housing'] if rng.random() < .7 else [])
            ordinary = int(rng.integers(28, 43))
            # Most people settle the card and move money between own accounts monthly.
            settlement = rng.random() < .90
            reserved = Counter(chequing=len(flows) + (4 if settlement else 0), credit_card=4 if settlement else 0, savings=2 if settlement else 0)
            total = ordinary + sum(reserved.values())
            residual = [max(0., shares[a]*total-reserved[a]) for a in shares]
            probabilities = np.array(residual) / sum(residual)
            for c in flows:
                if c not in recurring:
                    recurring[c] = (by_cat[c][int(rng.integers(len(by_cat[c])))], amount(c))
                entry, val = recurring[c]
                emit(c, 'chequing', start + timedelta(days=2), -val if c == 'Income' else val, entry)
            for _ in range(ordinary):
                c = str(rng.choice(CATEGORIES, p=mix))
                if c in ('Internal transfer','Credit card payment','Housing','Income'): continue
                # v1 lacks per-category duplicate ratios; optional extension takes precedence.
                dup = profile.get('duplicate_ratio_by_category', {}).get(c, .65)
                if not isinstance(dup, (float,int)) or not 0 <= dup <= 1: raise ValueError('duplicate_ratio')
                if pools[c] and rng.random() < dup:
                    entry = pools[c][int(rng.integers(len(pools[c])))]
                else:
                    entry = by_cat[c][int(rng.integers(len(by_cat[c])))]; pools[c].append(entry)
                day = start + timedelta(days=int(rng.integers(1, 25)))
                account = str(rng.choice(list(shares), p=probabilities))
                val = amount(c)
                emit(c, account, day, val, entry)
                if rng.random() < .04:
                    emit(c, account, day + timedelta(days=int(rng.integers(1, 4))), -val, entry, True)
            for c, target in ([('Internal transfer','savings'), ('Credit card payment','credit_card')] if settlement else []):
                val = amount(c); day = start + timedelta(days=18)
                a = emit(c, 'chequing', day, val)
                b = emit(c, target, day + timedelta(days=int(rng.integers(6))), -val)
                pairs.append(dict(left=a['id'], right=b['id'], label=1, kind='owned_settlement', group=group, split=split))
                # Controlled lookalikes: same magnitude wrong purpose, near amount,
                # and near-date wrong-account pair with no linked event.
                n = emit('Shopping & retail', 'credit_card', day, -val, refund=True)
                near = emit(c, target, day, -(val * Decimal('1.005')).quantize(Decimal('.01')))
                wrong = emit(c, 'chequing', day + timedelta(days=1), -val)
                for endpoint, kind in [(n,'same_amount_wrong_purpose'), (near,'near_amount'), (wrong,'wrong_accounts')]:
                    pairs.append(dict(left=a['id'], right=endpoint['id'], label=0, kind=kind, group=group, split=split))
    all_rows.sort(key=lambda r:(r['group'],r['txn_date'],r['account'],r['id']))
    pairs.sort(key=lambda r:(r['left'],r['right']))
    out.mkdir(parents=True, exist_ok=False)
    (out/'categorizer').mkdir(); (out/'matcher').mkdir()
    for split in ('train','val'): jsonl(out/f'categorizer/{split}.jsonl', [r for r in all_rows if r['split']==split])
    jsonl(out/'matcher/pairs.jsonl', pairs)
    counts = dict(rows=len(all_rows), pairs=len(pairs), persons=persons, months=months)
    receipt = dict(contract='finlab.synth5.v1', seed=seed, child_spawn_keys=[list(c.spawn_key) for c in children], bit_generator='PCG64', versions={n:importlib.metadata.version(n) for n in ('numpy','scikit-learn','pyyaml')}, python=platform.python_version(), lock_sha256=digest(HERE.parents[3]/'uv.lock'), profile_sha256=digest(profile_path), lexicon_sha256=digest(HERE/'lexicon/merchants.yaml'), taxonomy_sha256=sha(CATEGORIES), counts=counts, account_shares=shares, categories=dict(Counter(r['gold'] for r in all_rows)), files={str(p.relative_to(out)):digest(p) for p in sorted(out.rglob('*.jsonl'))}, code_sha256={p.name:digest(p) for p in sorted(HERE.glob('*.py'))})
    write(out/'receipt.json', receipt)
    (out/'README.md').write_text('Fictional v5 rows. Person split fixed before generation. No human gold or real-bank accuracy claim. See package README for priors, limits and commands. Receipt pins inputs, code, versions and seeds.\n', encoding='utf-8')
    return counts


def dataset(out: Path) -> list[dict]:
    return rows(out/'categorizer/train.jsonl') + rows(out/'categorizer/val.jsonl')


def sample_raw(out: Path, n: int, seed: int) -> dict:
    """Explicit raw-output opt-in for a receipted fictional dataset."""
    import numpy as np
    if not 1 <= n <= 1000 or seed < 0:
        raise ValueError('sample_limit')
    receipt = load(out / 'receipt.json')
    if receipt.get('contract') != 'finlab.synth5.v1':
        raise ValueError('sample_contract')
    for split in ('train', 'val'):
        name = f'categorizer/{split}.jsonl'
        if digest(out / name) != receipt['files'][str(Path(name))]:
            raise ValueError('sample_hash')
    data = dataset(out)
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed)))
    indices = rng.choice(len(data), min(n, len(data)), replace=False)
    return {'descriptors': [data[int(i)]['raw_description'] for i in indices]}


def normalized(row: dict) -> Decimal:
    value = Decimal(row['amount'])
    return -value if row['sign_convention'] == 'card-debit-positive' else value


# Public statement boilerplate emitted by the generator; overlap here is not a leak.
PUBLIC_WORDS = ('montreal montréal laval longueuil quebec québec toronto ottawa gatineau sherbrooke canada united states mexican '
                'https help hotel ticket airline routing carrier class passenger number reference payment received thank internet '
                'deposit withdrawal transfer from chequing savings account points purchases dollar peso euro pound',)
BOILERPLATE = ('united states dollar', 'us us dollar', 'payment received thank you', 'payment thank you', 'paiement carte merci')


def gate(out: Path, leak: Path | None, scrub: Path | None = None) -> dict:
    data = dataset(out); failures = Counter(); ids = {}; groups = {}
    for r in data:
        try:
            for key in ('id','group','statement_id','raw_description','gold','amount','txn_date','account','account_type','sign_convention','merchant_key','split'):
                if not isinstance(r[key], str) or not r[key]: raise ValueError('schema')
            val = Decimal(r['amount'])
            if not val.is_finite() or abs(val) > Decimal('1e15') or val == 0: raise ValueError('amount')
            date.fromisoformat(r['txn_date'])
            if r['gold'] not in CATEGORIES: raise ValueError('category')
            if r['account_type'] not in ('chequing','savings','credit_card'): raise ValueError('account')
            expected = 'card-debit-positive' if r['account_type']=='credit_card' else 'bank-debit-negative'
            if r['sign_convention'] != expected: raise ValueError('sign_convention')
            if r['merchant_key'] != merchant_key_v2(r['raw_description']): raise ValueError('merchant_key')
            if r['split'] not in ('train','val') or groups.get(r['group'],r['split']) != r['split']: raise ValueError('split')
            groups[r['group']] = r['split']
            if r['id'] in ids: raise ValueError('duplicate_id')
            ids[r['id']] = r
            if r['gold'] not in ('Internal transfer','Credit card payment','Cash & ATM','Other'):
                income = r['gold']=='Income'
                refund = r.get('refund',False)
                if not isinstance(refund,bool): raise ValueError('refund')
                if (normalized(r)>0) != (income != refund): raise ValueError('sign')
        except (KeyError, ValueError, TypeError, ArithmeticError): failures['rows'] += 1
    pairs = rows(out/'matcher/pairs.jsonl')
    for p in pairs:
        try:
            a,b = ids[p['left']],ids[p['right']]
            if p['label'] not in (0,1) or a['group']!=b['group'] or a['split']!=b['split']: raise ValueError('pair_schema')
            if p['label']==1 and (abs(normalized(a))!=abs(normalized(b)) or normalized(a)*normalized(b)>=0 or a['account']==b['account'] or abs((date.fromisoformat(a['txn_date'])-date.fromisoformat(b['txn_date'])).days)>5 or a['gold']!=b['gold'] or a['gold'] not in ('Internal transfer','Credit card payment')): raise ValueError('pair')
        except (KeyError, ValueError, TypeError, ArithmeticError): failures['pairs'] += 1
    leaked: set[str] = set()
    if leak:
        real = rows(leak)
        spellings = [s.casefold() for e in lexicon()['entries'] if not e['fictional'] for s in e['spellings']]
        public_tokens = set(re.findall(r'\w{4,}', ' '.join([*spellings, *PUBLIC_WORDS])))
        public_text = sorted(set(re.findall(r'\w+', ' '.join([*spellings, *PUBLIC_WORDS]))))
        real_tokens = set(); grams = set(); recurring = set(); histories = defaultdict(list)
        for r in real:
            text = r['raw_description'].casefold()
            # Truncated public words (MONTR, QUEBE) are public too.
            real_tokens.update(t for t in set(re.findall(r'\w{4,}',text))-public_tokens
                               if not t.isdigit() and not any(w.startswith(t) for w in public_tokens))
            grams.update(g for g in (text[i:i+8] for i in range(len(text)-7))
                         if re.search(r'[^\W\d_]{3}', g) and not any(g.strip() in s for s in (*spellings, *BOILERPLATE))
                         and not all(len(t) <= 2 or any(t in w for w in public_text) for t in re.findall(r'[^\W\d_]+', g)))
            histories[(r.get('gold',r.get('category')),r.get('merchant_key',merchant_key_v2(text)),r.get('account',''))].append((date.fromisoformat(r['txn_date']),Decimal(r['amount'])))
        for (category, _, _), history in histories.items():
            history.sort()
            for i, (day, value) in enumerate(history):
                for earlier, previous in reversed(history[:i]):
                    if (day-earlier).days>35: break
                    if (day-earlier).days>=25 and value==previous:
                        recurring.add((category,abs(value)))
        for r in data:
            text = r['raw_description'].casefold()
            hit = False
            if set(re.findall(r'\w{4,}',text)) & real_tokens: failures['leak_tokens'] += 1; hit = True
            if any(text[i:i+8] in grams for i in range(len(text)-7)): failures['leak_substrings'] += 1; hit = True
            if (r['gold'],abs(Decimal(r['amount']))) in recurring: failures['leak_amounts'] += 1; hit = True
            if hit: leaked.add(r['id'])
        if scrub is not None:
            return write_scrub(out, scrub, data, pairs, leaked, failures)
    return dict(rows=len(data), pairs=len(pairs), flagged=sum(failures.values()), failures=dict(failures))



def write_scrub(out: Path, dest: Path, data: list[dict], pairs: list[dict], leaked: set[str], failures: Counter) -> dict:
    # Drop leak-flagged rows and every pair touching them; the receipt records what was removed.
    kept = [r for r in data if r['id'] not in leaked]
    kept_pairs = [p for p in pairs if p['left'] not in leaked and p['right'] not in leaked]
    dest.mkdir(parents=True, exist_ok=False); (dest/'categorizer').mkdir(); (dest/'matcher').mkdir()
    for split in ('train','val'): jsonl(dest/f'categorizer/{split}.jsonl', [r for r in kept if r['split']==split])
    jsonl(dest/'matcher/pairs.jsonl', kept_pairs)
    receipt = json.loads((out/'receipt.json').read_text(encoding='utf-8'))
    receipt['scrub'] = dict(source_receipt_sha256=digest(out/'receipt.json'), removed_rows=len(leaked), removed_pairs=len(pairs)-len(kept_pairs), flags=dict(failures))
    receipt['counts'] = {**receipt['counts'], 'rows': len(kept), 'pairs': len(kept_pairs)}
    receipt['categories'] = dict(Counter(r['gold'] for r in kept))
    receipt['files'] = {str(p.relative_to(dest)):digest(p) for p in sorted(dest.rglob('*.jsonl'))}
    write(dest/'receipt.json', receipt)
    return dict(rows=len(kept), pairs=len(kept_pairs), removed_rows=len(leaked), flagged=0, failures={})


def masked(data: list[dict], real: bool) -> list[dict]:
    # Match spans once, longest first, preserving processor prefixes/suffixes.
    entries = lexicon()['entries']
    names = {e['name'] for e in entries} | {e['name'][:18] for e in entries}
    # Both sources use precisely the same per-row key-token masking.
    boilerplate = {'store','terminal','term','ref','id','toronto','montreal','montr\u00e9al','quebec','qu\u00e9bec','ottawa','laval','longueuil','on','qc','bc','ab','sq','tst','paypal','ca','com','bill'}
    public = re.compile('|'.join(re.escape(s) for s in sorted(names,key=lambda s:(-len(s),s))),re.I)
    result = []
    for r in data:
        tokens = {t for t in re.findall(r'[^\W\d_]{2,}',r.get('merchant_key','')) if t.casefold() not in boilerplate}
        text = public.sub('[MERCHANT]', r['raw_description'])
        if tokens:
            pattern = re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(t) for t in sorted(tokens,key=lambda t:(-len(t),t)))+r')(?!\w)',re.I)
            text = pattern.sub('[MERCHANT]', text)
        text = re.sub(r'\[MERCHANT\](?:[\W_]*\[MERCHANT\])+', '[MERCHANT]', text)
        result.append({**r, 'raw_description':text})
    return result



def profile_rows(data: list[dict]) -> list[Row]:
    return [Row(r['raw_description'],Decimal(r['amount']),date.fromisoformat(r['txn_date']),r['account_type'],r['gold'],r.get('merchant_key') or merchant_key_v2(r['raw_description'])) for r in data]


def realism(real_path: Path, out: Path, seed: int) -> dict:
    import numpy as np
    from finlab.lab.profile.realism import realism as adversary
    real = rows(real_path); synth = dataset(out)
    rng = np.random.Generator(np.random.PCG64(seed))
    # Balanced, bounded sample; keep full statement groups for the real baseline.
    statements = sorted({r['statement_id'] for r in real}); rng.shuffle(statements)
    if len(statements)<2: raise ValueError('insufficient_statements')
    left = set(statements[:len(statements)//2])
    a = [r for r in real if r['statement_id'] in left]; b = [r for r in real if r['statement_id'] not in left]
    if len(synth)>min(len(real),10000): synth = [synth[i] for i in sorted(rng.choice(len(synth),min(len(real),10000),replace=False))]
    if len(real)>10000: raise ValueError('realism_row_limit')
    masked_real, masked_synth = masked(real,True),masked(synth,False)
    # Include amount/date shapes, never numeric identities in discriminator text.
    def shaped(data: list[dict]) -> list[Row]:
        return profile_rows([{**r,'raw_description':r['raw_description']+' '+re.sub(r'\d','9',r['amount'])+' '+re.sub(r'\d','9',r['txn_date'])} for r in data])
    baseline = adversary(shaped(masked(a,True)),shaped(masked(b,True)),seed)
    score = adversary(shaped(masked_real),shaped(masked_synth),seed)
    distances = compare(build(profile_rows(real)),build(profile_rows(synth)))
    baseline_distances = compare(build(profile_rows(a)),build(profile_rows(b)))
    baseline_js = {f['feature']:f['distance'] for f in baseline_distances['features'] if f['metric']=='JS_bits'}
    js_checks = {f['feature']:f['distance'] <= baseline_js[f['feature']]+.10 for f in distances['features'] if f['metric']=='JS_bits' and f['feature'] in baseline_js}
    return dict(masked=score, real_vs_real=baseline, unmasked=adversary(shaped(real),shaped(synth),seed), masked_gate=score['auc']<=baseline['auc']+.10, js_gate=bool(js_checks) and all(js_checks.values()), js_checks=js_checks, compare=distances, baseline_compare=baseline_distances)


def blind(real_path: Path, out: Path, dest: Path, seed: int) -> dict:
    import numpy as np
    rng = np.random.Generator(np.random.PCG64(seed)); sample = []
    for label, data in [('real',masked(rows(real_path),True)),('synthetic',masked(dataset(out),False))]:
        if len(data)<10: raise ValueError('insufficient_blind_rows')
        for index in rng.choice(len(data),50,replace=len(data)<50):
            r = data[index]
            sample.append((label,dict(raw_description=r['raw_description'], amount_shape=re.sub(r'\d','9',r['amount']), date_shape=re.sub(r'\d','9',r['txn_date']))))
    rng.shuffle(sample); dest.mkdir(parents=True,exist_ok=False)
    jsonl(dest/'rows.jsonl',[dict(id=i,**r) for i,(_,r) in enumerate(sample)])
    jsonl(dest/'answer-key.jsonl',[dict(id=i,source=label) for i,(label,_) in enumerate(sample)])
    return dict(rows=100, real_available=len(rows(real_path)), real_sampling_with_replacement=len(rows(real_path))<50)

