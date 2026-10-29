"""Bounded aggregate-only inventory of joint recipe feasibility, no simulation."""
from __future__ import annotations
import json
from collections import Counter
from pathlib import Path
from v32_build import install
install()
import v32_world as world
import v32_world_calibration as calibration


def main() -> None:
    data = Path('/mnt/f/projects/finance-models-data')
    profiles = calibration.load_profiles(data / 'private/real-v1/profiles')
    plan = json.loads((data / 'synthetic/v3-full/plan.json').read_text())
    counts = Counter()
    failures = []
    for spec in plan['households']:
        if not spec['profile_source'].startswith('real:'):
            continue
        counts['calibrated_households'] += 1
        try:
            house = world.Household(spec, plan['seed'], profiles)
            for key in ('monthly_spend','rows_per_month','median_purchase_amount'):
                value = house.band_targets.get(key)
                counts[key + (':not_fitted' if value is None else ':nonpositive' if value <= 0 else ':positive')] += 1
        except ValueError as exc:
            if str(exc) != 'v32_joint_profile_parameter_infeasible':
                raise
            failures.append(spec['hid'])
    result = {'counts': dict(counts), 'infeasible_households': failures, 'profile_values_exposed': False}
    path = data / 'synthetic/v3.2-diagnosis/parameter-inventory.json'
    path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
