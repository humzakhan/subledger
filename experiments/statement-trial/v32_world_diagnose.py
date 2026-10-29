"""Use existing aggregate calibration loader; emit counts, never profile values."""
from __future__ import annotations
import json
import random
from collections import Counter
from decimal import Decimal
from pathlib import Path
import world
import world_calibration as calibration
import realism_gates

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.1-full')


def main() -> None:
    profiles = calibration.load_profiles(Path('/mnt/f/projects/finance-models-data/private/real-v1/profiles'))
    failures = Counter()
    plan = json.loads((ROOT / 'plan.json').read_text())
    for spec in plan['households']:
        if not spec['profile_source'].startswith('real:'):
            continue
        profile = profiles[spec['profile_source'].removeprefix('real:')]
        inp = json.loads((ROOT / 'households' / spec['hid'] / 'gate_inputs.json').read_text())
        for key in ('monthly_spend', 'rows_per_month', 'median_purchase_amount', 'payment_ratio'):
            n, passed, _ = realism_gates._metrics_within_profile({key: profile.get(key)}, {key: inp['profile_metrics'].get(key)})
            if n:
                failures[key + ':evaluated'] += 1
                failures[key + ':outside'] += n - passed
    frozen = json.loads((ROOT.parent / 'v3-full/plan.json').read_text())
    spec = next(h for h in frozen['households'] if h['hid'] == 'h00496')
    house = world.Household(spec, plan['seed'], profiles)
    house.setup_accounts()
    baseline = json.loads((ROOT.parent / 'v3-full/households/h00496/world.json').read_text())
    old = {a['id']: a for a in baseline['accounts']}
    for account in house.accounts:
        assignment = next(a for a in frozen['account_assignments'] if a['id'] == account['id'])
        account.update(assignment)
        if old[account['id']].get('document_group'):
            account['document_group'] = old[account['id']]['document_group']
    derived = world.seed_for(spec['seed'], 'household-gate-attempt', 1)
    house.rng = random.Random(derived)
    try:
        house.simulate()
        result = {'simulation': 'completed'}
    except ValueError as exc:
        result = {'simulation': str(exc), 'rows': len(house.rows), 'links': len(house.links)}
        if 'cashflow_violation_without_discretionary_ticket:' in str(exc):
            account_id = str(exc).split(':')[1]
            account = next(a for a in house.accounts if a['id'] == account_id)
            balance = Decimal(account['opening'])
            history = []
            for row in sorted((r for r in house.rows if r['account'] == account_id), key=lambda r: (r['post_date'], r['id'])):
                balance += Decimal(row['amount'])
                history.append({'day': row['post_date'], 'kind': row['kind'], 'amount': row['amount'], 'balance': str(balance), 'edges': row['edge_ids']})
                if balance < 0:
                    break
            result['fictional_failure_history'] = history[-12:]
    out = {'profile_metric_counts': dict(failures), 'h00496': result}
    dest = ROOT.parent / 'v3.2-diagnosis/world.json'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps(out))


if __name__ == '__main__':
    main()
