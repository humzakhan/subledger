"""Bounded fictional generator diagnosis, not unit tests or project validation."""
from __future__ import annotations
import copy
import json
import random
import time
from collections import Counter
from pathlib import Path
from v32_build import install
install()
import v32_world as world
import v32_world_calibration as calibration
import v32_world_verify as verifier
from v32_recipe import eligible_links

DATA = Path('/mnt/f/projects/finance-models-data/synthetic')


def world_gate_rows(path: Path):
    with path.open() as stream:
        for line in stream:
            yield json.loads(line)


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--households', help='comma-separated IDs for a scoped re-check')
    args = parser.parse_args()
    profiles = calibration.load_profiles(DATA.parent / 'private/real-v1/profiles')
    plan = json.loads((DATA / 'v3-full/plan.json').read_text())
    assignments = {a['id']: a for a in plan['account_assignments']}
    selected = ['h00496', 'h00605', 'h00715', 'h00917', 'h00977']
    for alias in calibration.ALIASES:
        selected += [h['hid'] for h in plan['households'] if h['profile_source'] == 'real:' + alias][:2]
    if args.households:
        selected = args.households.split(',')
        if len(selected) > 13:
            raise ValueError('probe household bound')
    result = []
    cat = world.catalogue()
    for hid in dict.fromkeys(selected):
        spec = copy.deepcopy(next(h for h in plan['households'] if h['hid'] == hid))
        original = world.Household(spec, plan['seed'], profiles)
        original.setup_accounts()
        for account in original.accounts:
            account.update(assignments[account['id']])
        attempts = []
        for attempt in range(1, 6):
            house = copy.deepcopy(original)
            derived = world.seed_for(spec['seed'], 'household-gate-attempt', 2026102832, attempt)
            house.world_attempt_seed = str(derived)
            house.rng = random.Random(derived)
            started = time.monotonic()
            try:
                house.simulate()
                house.finalize()
                world.gate_inputs.decorate_rows(house)
                gates = world.household_gate_review(house, cat)
                failures = [{k:g[k] for k in ('id','status','violations','example_unit_ids') if k in g} for g in gates if g['status'] != 'pass']
                material = verifier.household_must_fix_findings(house, plan['seed'], verifier.new_household_audit_index())
                failures.extend({'id': key, 'status': 'fail', 'violations': len(values)} for key, values in material.items())
                if any(g.get('id') in ('PROFILE-FIT', 'CHQ-BALANCE-BOUND') for g in failures):
                    import tempfile
                    import realism_gates
                    with tempfile.TemporaryDirectory(prefix='v32-profile-diagnostic-') as temp:
                        path = Path(temp)
                        world.gate_inputs.publish(house, path, world.dump, world.jsonl, world.money)
                        metrics = json.loads((path / 'gate_inputs.json').read_text())['profile_metrics']
                        failures.append({'profile_failed_metrics': [key for key in house.profile_bands
                            if realism_gates._metrics_within_profile({key: house.profile_bands[key]}, {key: metrics.get(key)})[:2] == (1, 0)]})
                        directions = {}
                        from decimal import Decimal
                        for key, band in house.profile_bands.items():
                            if band.get('source') != 'fitted' or metrics.get(key) is None or band.get('p05') is None or band.get('p95') is None:
                                continue
                            lo, hi, value = Decimal(band['p05']), Decimal(band['p95']), Decimal(metrics[key])
                            width = hi-lo
                            directions[key] = 'below' if value < lo-width/4 else 'above' if value > hi+width/4 else 'within'
                        failures.append({'directions_only': directions, 'basket_directions': dict(getattr(house, '_v32_basket_directions', {}))})
                        if any(g.get('id') == 'CHQ-BALANCE-BOUND' for g in failures):
                            bound_counts = Counter()
                            account_ids = set()
                            for unit in world_gate_rows(path / 'account_months.jsonl'):
                                a = next(a for a in house.accounts if a['id'] == unit['account'])
                                if a['product'] not in ('chequing','savings'):
                                    continue
                                balance, income = Decimal(unit['closing_balance']), Decimal(unit['monthly_income_equivalent'])
                                if balance < -income/2 or balance > income*12:
                                    bound_counts['below' if balance < -income/2 else 'above'] += 1
                                    account_ids.add(a['id'])
                            failures.append({'balance_directions': dict(bound_counts), 'account_row_kinds': {aid:dict(Counter(r['kind'] for r in house.rows if r['account'] == aid)) for aid in account_ids}, 'calibrated_account': house.calibrated_account_id})
                record = {'attempt': attempt, 'seconds': round(time.monotonic()-started, 2), 'rows': len(house.rows), 'eligible_links': eligible_links(house), 'failures': failures}
            except ValueError as exc:
                record = {'attempt': attempt, 'seconds': round(time.monotonic()-started, 2), 'exception': str(exc)}
            attempts.append(record)
            print(json.dumps({'household': hid, **record}), flush=True)
            if not record.get('exception') and not record.get('failures'):
                break
        result.append({'household': hid, 'attempts': attempts})
        dest = DATA / ('v3.2-diagnosis/generator-recheck.json' if args.households else 'v3.2-diagnosis/generator-probe.json')
        dest.write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
