"""Joint fictional selected-account recipe; no IO or private values in logs."""
from __future__ import annotations
from decimal import Decimal
from datetime import date
from typing import TYPE_CHECKING
import v32_world_calibration as calibration
if TYPE_CHECKING:
    from v32_world import Household
    from v32_descriptors import Merchant


def calibrated_basket(house: Household, account: dict | None, start: date, end: date,
                      pool: dict[str, list[Merchant]], weights: dict[str, float]) -> tuple[list[dict], list[str], list[Merchant], list[Decimal]]:
    if account is None or not house.account_profile(account):
        return [], [], [], []
    targets = house.band_targets
    spend = targets.get('monthly_spend')
    count = targets.get('rows_per_month')
    median = targets.get('median_purchase_amount')
    if spend is None or count is None or spend <= 0 or count <= 0:
        return [], [], [], []
    # Partial months are scaled by the number of active calendar days.
    import calendar
    if min(end.isoformat(), account['close_date']) < max(start.isoformat(), account['open_date']):
        return [], [], [], []
    fraction = Decimal((end - start).days + 1) / Decimal(calendar.monthrange(start.year, start.month)[1])
    existing = [r for r in house.rows if r['account'] == account['id'] and start.isoformat() <= r['post_date'] <= end.isoformat()]
    fixed = [-Decimal(r['amount']) for r in existing if Decimal(r['amount']) < 0 and r['kind'] not in {'transfer', 'fx_transfer', 'card_payment', 'balance_transfer'}]
    overhead = 2 if account['product'] == 'credit_card' else 1  # interest/fee or allowance transfer
    n = max(1, min(220, round(count * fraction) - len(existing) - overhead))
    budget = max(Decimal('1'), spend * fraction - sum(fixed, Decimal(0)) - Decimal(account['monthly_fee']))
    # Preserve the sampled median jointly with total spend, rather than scaling
    # unrelated category draws afterward. Broad fitted/prior bands remain absent.
    median = median or budget / n
    basket_weights = calibration.purchase_weights(n, budget, median, fixed, house.rng)
    values = [budget * w / sum(basket_weights) for w in basket_weights]
    # Ephemeral diagnostic counts only; never serialize fitted values/bounds.
    import statistics
    from collections import Counter
    band = house.profile_bands.get('median_purchase_amount', {})
    if band.get('source') == 'fitted' and band.get('p05') is not None and band.get('p95') is not None:
        lo, hi = Decimal(band['p05']), Decimal(band['p95'])
        observed = statistics.median(values + fixed)
        direction = 'below' if observed < lo-(hi-lo)/4 else 'above' if observed > hi+(hi-lo)/4 else 'within'
        if not hasattr(house, '_v32_basket_directions'):
            house._v32_basket_directions = Counter()
        house._v32_basket_directions[direction] += 1
    categories, merchants = [], []
    for value in values:
        candidates = {k: v for k, v in weights.items()
                      if calibration.PURCHASE_BOUNDS.get(k, (Decimal('1'), Decimal('2500')))[0] <= value <= calibration.PURCHASE_BOUNDS.get(k, (Decimal('1'), Decimal('2500')))[1]
                      and k != 'cash_atm'}
        if not candidates:
            # An infeasible joint draw is retried as a household, never clipped.
            raise ValueError('v32_joint_basket_outside_category_bounds')
        category = calibration.pick(candidates, house.rng)
        choices = [m for m in pool[category] if m.processor_class != 'cafe' or value <= Decimal('20')]
        merchant = house.rng.choice(choices or pool[category])
        categories.append(category)
        merchants.append(merchant)
    return [account] * n, categories, merchants, values


def eligible_links(house: Household) -> int:
    """Same transfer predicate and refund exclusions as v3.1's public exporter."""
    from pilot_tasks import raw_row, transfer_candidate
    accounts = {a['id']: a for a in house.accounts}
    rows = {r['id']: raw_row(r, accounts[r['account']]) for r in house.rows}
    seen = set()
    count = 0
    for link in house.links:
        a, b = (rows[k] for k in link['txn_ids'])
        key = tuple(sorted(link['txn_ids']))
        if key in seen:
            continue
        seen.add(key)
        if link.get('payment_mode') == 'matcher_lookalike' or link['kind'] not in ('card_payment', 'transfer', 'fx_transfer', 'refund'):
            continue
        if Decimal(a['amount']) > 0:
            a, b = b, a
        if not Decimal(a['amount']) or not Decimal(b['amount']):
            continue
        if link['kind'] == 'refund' and link.get('refund_mode') != 'partial':
            continue
        if transfer_candidate(a, b) or link['kind'] in ('fx_transfer', 'refund'):
            count += 1
    return count
