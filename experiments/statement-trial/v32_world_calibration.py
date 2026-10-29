"""Private profiles stay in memory. Diagnostics never contain their values.

Only four fixed account files in the explicitly selected profiles directory are
opened. No source, ledger, receipt, or other private directory is traversed.
"""
from __future__ import annotations

import importlib.util
import hashlib
import json
import math
import random
import statistics
import sys
from pathlib import Path
from typing import Any
from decimal import Decimal, ROUND_HALF_UP
from statistics import NormalDist

PUBLIC = Path(__file__).resolve().parents[1] / 'real-extract'
sys.path.insert(0, str(PUBLIC))
import profile_contract as contract
import profile_check

ALIASES = ('amex-credit-card', 'tangerine-credit-card', 'tangerine-chequing-01', 'tangerine-chequing-02')


def band_draw(band: dict, rng: random.Random) -> Decimal | None:
    """Sparse/inapplicable bands stay absent; no synthetic fallback is fitted."""
    if band['source'] != 'fitted':
        return None
    lo, mid, hi = (Decimal(band[k]) for k in ('p05', 'p50', 'p95'))
    # A central draw leaves room for ordinary month-to-month variation.
    return max(lo, min(hi, mid + Decimal(str(rng.uniform(-.25, .25))) * (hi - lo)))


def joint_band_targets(bands: dict, rng: random.Random) -> dict[str, Decimal | None]:
    """Condition aggregate-band draws on a feasible positive ticket population.

    Independently chosen univariate medians need not describe any joint basket.
    Reject parameter tuples before generating a household, rather than persist a
    median that the selected spend/count cannot achieve. No observed row changes.
    """
    for attempt in range(512):
        targets = {}
        for key, band in bands.items():
            value = band_draw(band, rng)
            if value is not None and attempt >= 16:
                lo, mid, hi = (Decimal(band[k]) for k in ('p05', 'p50', 'p95'))
                value = lo + Decimal(str(rng.triangular(0, 1, float((mid-lo)/(hi-lo)) if hi > lo else .5))) * (hi-lo)
            targets[key] = value
        spend, count, median = (targets.get(k) for k in ('monthly_spend', 'rows_per_month', 'median_purchase_amount'))
        if spend is None or count is None or median is None:
            return targets
        if spend > count > 0 and count <= 215 and Decimal('1') < median <= spend / max(Decimal(1), count):
            return targets
    raise ValueError('v32_joint_profile_parameter_infeasible')


def purchase_weights(count: int, spend: Decimal, median: Decimal,
                     fixed_purchases: list[Decimal], rng: random.Random) -> list[Decimal]:
    """Draw a stratified lognormal basket from joint spend/median parameters.

    Fit the spread before creating any transactions. A common ticket multiplier
    would cancel under budget normalization; spread controls median/mean instead.
    Fixed recurring purchases participate in the same monthly median definition.
    No observed transaction or checker result is edited to fit a band.
    """
    if not 1 <= count <= 2000 or spend <= 0 or median <= 0:
        raise ValueError('purchase_parameter_bounds')
    normal = NormalDist()
    z = [normal.inv_cdf((i + rng.uniform(.15, .85)) / count) for i in range(count)]
    floor = Decimal('1')
    if spend <= floor * count:
        raise ValueError('v32_joint_basket_budget_below_minimum_tickets')

    def draw(spread: float) -> tuple[list[Decimal], Decimal]:
        weights = [Decimal(str(math.exp(spread * x))) for x in z]
        scale = (spend - floor * count) / sum(weights)
        values = [floor + scale * w for w in weights]
        middle = statistics.median(values + fixed_purchases)
        return values, middle

    low, high = 0., 6.
    for _ in range(32):
        spread = (low + high) / 2
        _, middle = draw(spread)
        if middle > median:
            low = spread
        else:
            high = spread
    weights, _ = draw((low + high) / 2)
    rng.shuffle(weights)
    return weights


class SampleMap(dict):
    """Sampled histogram with an in-memory copy of its fallback probabilities."""
    fallback: dict[str, float]


class ProfileSet(dict):
    """Only hashes, never sampled values, may be persisted as input provenance."""
    input_hashes: dict[str, str]
    root: Path
    shapes: dict
    shape_sha256: str


def load_profiles(root: Path) -> dict[str, dict]:
    expected = Path('/mnt/f/projects/finance-models-data/private/real-v1/profiles') if sys.platform != 'win32' else Path('F:/projects/finance-models-data/private/real-v1/profiles')
    if root.resolve() != expected.resolve() or root.is_symlink():
        raise ValueError('profile_directory_guard')
    result = ProfileSet()
    result.input_hashes = {}
    result.root = root
    shape_path = root.parent / 'calibration/shape-v1.json'
    result.shapes = {}
    result.shape_sha256 = ''
    if shape_path.exists():
        if shape_path.is_symlink() or shape_path.parent.is_symlink() or shape_path.stat().st_size > 4 * 1024 * 1024:
            raise ValueError('shape_file_guard')
        raw_shape = shape_path.read_bytes()
        shape = json.loads(raw_shape)
        if shape.get('version') != 1 or shape.get('minimum_bin_n') != 5:
            raise ValueError('shape_contract_guard')
        from shape_profile import assert_bins
        assert_bins(shape['account_types'])
        result.shapes = shape['account_types']
        result.shape_sha256 = hashlib.sha256(raw_shape).hexdigest()
    schema = contract.schema()
    for alias in ALIASES:
        path = root / (alias + '.json')
        if path.is_symlink() or path.resolve().parent != root.resolve() or path.stat().st_size > 4 * 1024 * 1024:
            raise ValueError('profile_file_guard')
        raw = path.read_bytes()
        result.input_hashes[alias] = hashlib.sha256(raw).hexdigest()
        data = json.loads(raw.decode('utf-8'))
        profile_check.validate(data, schema, schema)
        if data['account'] != alias or data['split'] != 'work':
            raise ValueError('profile_identity_guard')
        for _, item in profile_check.parameters(data):
            low, high = item['range']
            if not (math.isfinite(low) and math.isfinite(high) and low <= high):
                raise ValueError('profile_range_guard')
        result[alias] = data
    return result


def inputs_unchanged(profiles: dict) -> bool:
    if not isinstance(profiles, ProfileSet):
        return True
    if profiles.shape_sha256:
        path = profiles.root.parent / 'calibration/shape-v1.json'
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != profiles.shape_sha256:
            return False
    for alias in ALIASES:
        path = profiles.root / (alias + '.json')
        if path.is_symlink() or path.resolve().parent != profiles.root.resolve() or path.stat().st_size > 4 * 1024 * 1024:
            return False
        if hashlib.sha256(path.read_bytes()).hexdigest() != profiles.input_hashes[alias]:
            return False
    return True


def numeric_draw(hist: list[dict], rng: random.Random, *, integer: bool = False,
                 padding: float = 0) -> float | None:
    if not hist:
        return None
    item = rng.choices(hist, [b['n'] for b in hist])[0]
    return rng.randint(math.ceil(item['lo']), math.floor(item['hi'])) if integer else rng.uniform(item['lo'], item['hi'] + padding)


def class_draw(hist: list[dict], rng: random.Random, fallback: int = 0) -> int:
    if not hist:
        return fallback
    item = rng.choices(hist, [b['n'] for b in hist])[0]
    return rng.choice(item['codes']) if item['codes'] else fallback


def shape_amount(shape: dict, kind: str, rng: random.Random) -> Decimal | None:
    fitted = shape.get('by_kind', {}).get(kind, {})
    value = numeric_draw(fitted.get('log_abs_amount', []), rng, padding=.25)
    if value is None:
        return None
    return Decimal(str(min(50000, max(.01, math.exp(min(11, value)))))).quantize(Decimal('.01'))


def shape_cents(value: Decimal, shape: dict, kind: str, rng: random.Random) -> Decimal:
    hist = shape.get('by_kind', {}).get(kind, {}).get('cents', [])
    if not hist:
        return value
    cents = class_draw(hist, rng, 2)
    ending = Decimal('0') if cents == 0 else Decimal('.99') if cents == 1 else Decimal(rng.randint(1, 98)) / 100
    return max(Decimal('.01'), abs(value) // 1 + ending).copy_sign(value)


def purchase_category_weights(shapes: dict, allowed: set[str]) -> dict[str, int]:
    """Aggregate the content-free shape-v1 category bins into fixed purchase weights."""
    if shapes:
        from gate4_realism import CATEGORIES
        counts: dict[str, int] = {}
        for account_shape in shapes.values():
            histogram = account_shape.get('by_kind', {}).get('purchases', {}).get('category', [])
            for item in histogram:
                if not item.get('codes'):
                    continue
                index = item['codes'][0]
                if not isinstance(index, int) or not 0 <= index < len(CATEGORIES):
                    continue
                category = contract.CATEGORY_KEYS.get(CATEGORIES[index])
                if category in allowed:
                    counts[category] = counts.get(category, 0) + int(item['n'])
        if sum(counts.values()):
            return counts
    # v3-full purchase shares are the fixed fallback when shape-v1 is absent.
    return {key: value for key, value in {
        'cash_atm': 4362, 'dining_coffee': 24994, 'education': 2045,
        'entertainment': 2820, 'fuel': 1121, 'gifts_donations': 2420,
        'groceries': 15057, 'health_pharmacy': 1863, 'other': 11231,
        'personal_care': 2116, 'professional_services': 2009,
        'shopping_retail': 16884, 'subscriptions_software': 3698,
        'transportation': 5305, 'travel': 1901, 'utilities_telecom': 2174,
    }.items() if key in allowed}


PURCHASE_MEDIANS = {
    'groceries': Decimal('60'), 'fuel': Decimal('45'),
    'dining_coffee': Decimal('35'), 'shopping_retail': Decimal('35'),
    'travel': Decimal('150'), 'education': Decimal('45'),
    'subscriptions_software': Decimal('15'), 'health_pharmacy': Decimal('25'),
    'transportation': Decimal('45'), 'professional_services': Decimal('75'),
    'utilities_telecom': Decimal('100'), 'entertainment': Decimal('25'),
    'personal_care': Decimal('30'), 'insurance': Decimal('90'),
    'gifts_donations': Decimal('35'), 'government_taxes': Decimal('50'),
    'other': Decimal('35'), 'cash_atm': Decimal('60'),
}
PURCHASE_BOUNDS = {
    'groceries': (Decimal('5'), Decimal('600')), 'fuel': (Decimal('5'), Decimal('200')),
    'dining_coffee': (Decimal('2'), Decimal('250')), 'shopping_retail': (Decimal('2'), Decimal('2500')),
    'travel': (Decimal('10'), Decimal('6000')), 'education': (Decimal('5'), Decimal('1000')),
    'subscriptions_software': (Decimal('1'), Decimal('100')), 'health_pharmacy': (Decimal('2'), Decimal('400')),
    'transportation': (Decimal('2'), Decimal('300')), 'professional_services': (Decimal('5'), Decimal('2000')),
    'utilities_telecom': (Decimal('10'), Decimal('800')), 'entertainment': (Decimal('3'), Decimal('500')),
    'personal_care': (Decimal('2'), Decimal('500')), 'insurance': (Decimal('10'), Decimal('1000')),
    'gifts_donations': (Decimal('2'), Decimal('1500')), 'government_taxes': (Decimal('5'), Decimal('5000')),
    'other': (Decimal('1'), Decimal('2500')),
}


def _shape_purchase_median(shape: dict) -> Decimal | None:
    bins = shape.get('by_kind', {}).get('purchases', {}).get('log_abs_amount', [])
    if not bins:
        return None
    ordered = sorted(bins, key=lambda item: (item['lo'] + item['hi']) / 2)
    total = sum(item['n'] for item in ordered)
    target = (total - 1) / 2
    seen = 0
    for item in ordered:
        if seen + item['n'] > target:
            return Decimal(str(math.exp((item['lo'] + item['hi']) / 2)))
        seen += item['n']
    return None


def purchase_amount(category: str, processor_class: str, shape: dict | None,
                    rng: random.Random, currency: str = 'CAD',
                    fx_rate: str | Decimal = Decimal('1')) -> Decimal:
    """Draw a positive, category-plausible ticket; calibrated rows retain pooled shape."""
    if category == 'cash_atm':
        unit = rng.choices((20, 10, 5), (90, 7, 3))[0]
        steps = rng.choices((1, 2, 3, 4, 5, 6, 8, 10), (4, 20, 13, 18, 10, 10, 16, 9))[0]
        rate = Decimal(str(fx_rate))
        if rate <= 0:
            raise ValueError('purchase_fx_rate')
        value = Decimal(unit * steps) * rate
        denomination = Decimal('20') if currency == 'MXN' else Decimal('5')
        return (value / denomination).quantize(Decimal('1'), rounding=ROUND_HALF_UP) * denomination
    median = PURCHASE_MEDIANS.get(category, Decimal('35'))
    coffee_ticket = category == 'dining_coffee' and processor_class == 'cafe'
    if coffee_ticket:
        median = Decimal('5')
    fitted = shape_amount(shape, 'purchases', rng) if shape and not coffee_ticket else None
    reference = _shape_purchase_median(shape) if shape and not coffee_ticket else None
    if fitted is not None and reference:
        value = fitted * median / reference
    else:
        # A broad bounded ticket population includes small purchases and larger
        # baskets; the former narrow cafe Gaussian overconcentrated first digits.
        if coffee_ticket:
            value = Decimal(str(math.exp(rng.uniform(math.log(2), math.log(20)))))
        else:
            low, high = PURCHASE_BOUNDS.get(category, (Decimal('1'), Decimal('2500')))
            for _ in range(64):
                value = Decimal(str(rng.lognormvariate(math.log(float(median)), 1.2)))
                if low <= value <= high:
                    break
            else:
                value = median
    low, high = PURCHASE_BOUNDS.get(category, (Decimal('1'), Decimal('2500')))
    if coffee_ticket:
        low, high = Decimal('2'), Decimal('20')
    rate = Decimal(str(fx_rate))
    if rate <= 0:
        raise ValueError('purchase_fx_rate')
    low, high = low * rate, high * rate
    value = min(high, max(low, value * rate)).quantize(Decimal('.01'))
    if shape:
        value = shape_cents(value, shape, 'purchases', rng)
    if value % 1 != Decimal('.99') and rng.random() < .004:
        value = value // 1 + Decimal('.99')
    return min(high, max(low, value)).quantize(Decimal('.01'))


def thin_purchase_indices(categories: list[str], amounts: list[Decimal],
                          spend_budget: Decimal, essential_categories: set[str],
                          rng: random.Random) -> list[int]:
    """Keep all essentials and randomly thin other sampled tickets to budget.

    Amounts are never rescaled. Inclusion is random and amount-independent;
    overspending subsets are thinned again until they fit the remaining cap.
    """
    if len(categories) != len(amounts) or spend_budget < 0:
        raise ValueError('purchase_budget_inputs')
    essential = [i for i, category in enumerate(categories) if category in essential_categories]
    discretionary = [i for i, category in enumerate(categories) if category not in essential_categories]
    room = max(Decimal(0), spend_budget - sum((amounts[i] for i in essential), Decimal(0)))
    gross = sum((amounts[i] for i in discretionary), Decimal(0))
    if gross <= room or not discretionary:
        return list(range(len(categories)))
    if room <= 0 or gross <= 0:
        return essential
    rate = min(1.0, float(room / gross))
    kept = [i for i in discretionary if rng.random() < rate]
    kept_total = sum((amounts[i] for i in kept), Decimal(0))
    while kept and kept_total > room:
        removed = rng.choice(kept)
        kept.remove(removed)
        kept_total -= amounts[removed]
    return sorted((*essential, *kept))


def thin_cashflow_purchase_indices(categories: list[str], amounts: list[Decimal],
                                   account_ids: list[str], essential_categories: set[str],
                                   deposit_rooms: dict[str, Decimal],
                                   card_rooms: dict[str, Decimal],
                                   card_headrooms: dict[str, Decimal],
                                   payment_source_id: str, payment_cash_room: Decimal,
                                   rng: random.Random) -> list[int]:
    """Thin discretionary tickets until deposit and each card stay fundable.

    ``deposit_room`` is the deposit account's month-end headroom above its
    permitted lower bound, after committed non-purchase rows. Each card room
    includes existing limit headroom plus only the payment funds the deposit
    account can actually reserve for that card. Ticket values are never scaled.
    """
    if not (len(categories) == len(amounts) == len(account_ids)) or any(room < 0 for room in deposit_rooms.values()):
        raise ValueError('cashflow_purchase_inputs')
    essential = [i for i, category in enumerate(categories) if category in essential_categories]
    discretionary = [i for i, category in enumerate(categories) if category not in essential_categories]
    kept = list(range(len(categories)))

    def totals(indices: list[int]) -> tuple[Decimal, dict[str, Decimal]]:
        deposits: dict[str, Decimal] = {}
        for i in indices:
            if account_ids[i] in deposit_rooms:
                deposits[account_ids[i]] = deposits.get(account_ids[i], Decimal(0)) + amounts[i]
        cards: dict[str, Decimal] = {}
        for i in indices:
            if account_ids[i] in card_rooms:
                cards[account_ids[i]] = cards.get(account_ids[i], Decimal(0)) + amounts[i]
        return deposits, cards

    def over_accounts(indices: list[int]) -> set[str]:
        deposits, cards = totals(indices)
        over = ({account for account, value in deposits.items() if value > deposit_rooms[account]}
                | {account for account, value in cards.items() if value > card_rooms[account]})
        cash_required = deposits.get(payment_source_id, Decimal(0)) + sum(
            (max(Decimal(0), value - card_headrooms[account]) for account, value in cards.items()), Decimal(0))
        if cash_required > payment_cash_room:
            over.add(payment_source_id)
            over.update(account for account, value in cards.items() if value > card_headrooms[account])
        return over

    # Drop the largest discretionary charge first, preserving every essential
    # ticket and avoiding a synthetic amount-dependent inclusion probability.
    while over_accounts(kept) and discretionary:
        over = over_accounts(kept)
        candidates = [i for i in discretionary if account_ids[i] in over and
                      (account_ids[i] != payment_source_id or
                       sum((amounts[j] for j in kept if account_ids[j] == payment_source_id), Decimal(0)) > deposit_rooms[payment_source_id] or
                       any(account_ids[j] in card_headrooms and
                           sum((amounts[k] for k in kept if account_ids[k] == account_ids[j]), Decimal(0)) > card_headrooms[account_ids[j]]
                           for j in kept))]
        if not candidates:
            break  # Essential demand alone exceeds an account's available room.
        largest = max(candidates, key=lambda i: (amounts[i], i))
        discretionary.remove(largest)
        kept.remove(largest)
    # Essentials can exceed a small card's remaining limit. Re-route feasibility
    # is handled by the caller; keep their amounts intact here.
    return sorted(kept)


def fictional_profiles() -> dict[str, dict]:
    """Fit the public fixture in a temporary directory; no private reads."""
    import tempfile
    spec = importlib.util.spec_from_file_location('fictional_profile_fixture', PUBLIC / 'fictional_profile.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory(prefix='world-fictional-') as tmp:
        root = Path(tmp)
        module.fixture(root)
        data = module.calibration.work_inputs(root)
        card = module.calibration.fit_account(data, 'amex-credit-card')
        cheque = module.calibration.fit_account(data, 'tangerine-chequing-01')
    result = {}
    for alias in ALIASES:
        result[alias] = {**(card if 'credit-card' in alias else cheque), 'account': alias}
    return result


def jitter(value: Any, rng: random.Random) -> Any:
    """Draw every parameter inside its declared inclusive range, in memory only."""
    if isinstance(value, dict):
        if set(value) == {'value', 'range', 'observations', 'source', 'reason'}:
            low, high = value['range']
            return rng.uniform(low, high)
        result = {k: jitter(v, rng) for k, v in value.items()}
        if value and all(isinstance(v, dict) and 'range' in v and 'value' in v for v in value.values()):
            sampled = SampleMap(result)
            sampled.fallback = {k: v['value'] for k, v in value.items()}
            return sampled
        return result
    if isinstance(value, list):
        result = [jitter(v, rng) for v in value]
        for key in ('weight', 'probability'):
            if result and all(isinstance(v, dict) and key in v for v in result) and sum(v[key] for v in result) == 0:
                for original, sampled in zip(value, result):
                    sampled[key] = original[key]['value']
        return result
    return value


def pick(hist: dict[str, float], rng: random.Random) -> str:
    # Normalize jittered histograms; use the stored vector for a zero draw.
    keys, weights = list(hist), list(hist.values())
    total = sum(weights)
    if total == 0 and isinstance(hist, SampleMap):
        weights = [hist.fallback[k] for k in keys]
        total = sum(weights)
    return rng.choices(keys, [v / total for v in weights] if total > 0 else None)[0]


def moment(item: dict[str, float], rng: random.Random, low: int, high: int) -> int:
    return max(low, min(high, round(rng.gauss(item['mean'], item['sd']))))


def amount(profile: dict, category: str, sign: str, rng: random.Random) -> str:
    components = profile['amounts']['by_category_sign'][category][sign]
    weights = [c['weight'] for c in components]
    c = rng.choices(components, weights if sum(weights) else None)[0]
    # Physical outcome bounds stop extreme lognormal tails; parameters themselves
    # remain inside their profile ranges. Money is constructed from a raw string.
    result = min(50000.0, max(0.01, math.exp(min(15, rng.gauss(c['log_mean'], c['log_sd'])))))
    if rng.random() < profile['amounts']['round_amount_rate']:
        result = max(1, round(result))
    return str(result)


def posting_lag(profile: dict, rng: random.Random) -> int:
    key = pick(profile['timing']['posting_lag'], rng)
    # Runtime contract caps posting delays at seven calendar days. Unsupported
    # negative/long fitted bins are projected to that physical range.
    bounds = {'negative': (0, 0), 'zero': (0, 0), 'one': (1, 1), 'two': (2, 2),
              'three': (3, 3), 'four_seven': (4, 7), 'eight_thirty': (7, 7), 'over_thirty': (7, 7)}
    return rng.randint(*bounds[key])
