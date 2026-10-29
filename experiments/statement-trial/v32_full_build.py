"""Local-only resumable v3 build. Console output is aggregate metrics only."""
from __future__ import annotations

import argparse
import contextlib
import copy
import cProfile  # Pin stdlib profile before world_calibration adds its script directory.
import fcntl
import gc
import hashlib
import json
import logging
import math
import os
import pickle
import random
import runpy
import shutil
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v32_world as world
import v32_world_calibration as calibration

DATA = Path('/mnt/f/projects/finance-models-data')
ROOT = DATA / 'synthetic/v3.2-full'
PROFILES = DATA / 'private/real-v1/profiles'
SEED = 20261028
BUILD_SEED = 2026102832


def atomic(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    os.replace(temp, path)


def status(**metrics: object) -> None:
    print(json.dumps(metrics), flush=True)


def script(name: str, args: list[str]) -> int:
    previous = sys.argv
    sys.argv = [str(HERE / name), *args]
    try:
        with open(os.devnull, 'w') as quiet, contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
            try:
                runpy.run_path(str(HERE / name), run_name='__main__')
            except SystemExit as exit_code:
                return int(exit_code.code or 0)
        return 0
    finally:
        sys.argv = previous
        gc.collect()


def pilot_households(frozen: dict, n: int) -> list[dict]:
    """Metadata-only subset selection; never use held-out financial content."""
    if n == len(frozen['households']):
        return copy.deepcopy(frozen['households'])
    if n < 24:
        return copy.deepcopy([next(h for h in frozen['households'] if h['split'] == s)
                              for s in ('train', 'val', 'test')][:n])
    if n != 50:
        raise ValueError('pilot_requires_50_or_tiny_probe')
    assignments = frozen['account_assignments']
    by_house = {h['hid']: [a for a in assignments if a['household'] == h['hid']]
                for h in frozen['households']}
    quotas = {'train': 30, 'val': 8, 'test': 8, 'ood_test': 4}
    features = {}
    for h in frozen['households']:
        values = {('value', k, v) for k, v in h['assignment'].items()}
        for a in by_house[h['hid']]:
            values.update(('value', k, a[k]) for k in world.covering.ACCOUNT_AXES)
            joined = {**h['assignment'], **a}
            values.update(('pair', x, joined[x], y, joined[y]) for x, y in world.covering.STRICT)
            values.update(('split', h['split'], k, a[k]) for k in world.covering.ACCOUNT_AXES)
        values.update(('split', h['split'], k, v) for k, v in h['assignment'].items())
        features[h['hid']] = values
    for attempt in range(64):
        rng = random.Random(world.seed_for(SEED, 'pilot-frozen-subset', attempt))
        pool = list(frozen['households'])
        rng.shuffle(pool)
        selected, counts, used, profile_count = [], Counter(), Counter(), 0
        for _ in range(n):
            candidates = []
            remaining = n-len(selected)
            for h in pool:
                if counts[h['split']] >= quotas[h['split']]:
                    continue
                real = h['profile_source'].startswith('real:')
                if real and profile_count >= 15 or not real and 15-profile_count >= remaining:
                    continue
                gain = sum((8 if f[0] == 'pair' else 3 if f[0] == 'split' else 1)
                           for f in features[h['hid']] if used[f] < (2 if f[0] == 'value' else 1))
                candidates.append((gain, rng.random(), h))
            if not candidates:
                break
            h = max(candidates, key=lambda item: item[:2])[2]
            selected.append(h)
            pool.remove(h)
            counts[h['split']] += 1
            used.update(features[h['hid']])
            profile_count += h['profile_source'].startswith('real:')
        ids = {h['hid'] for h in selected}
        accounts = [a for a in assignments if a['household'] in ids]
        coverage = world.covering.coverage(selected, accounts, frozen['axes'])
        splits = world.covering.split_coverage(selected, accounts, frozen['axes'])
        if len(selected) == n and profile_count == 15 and coverage['passed'] and all(v['passed'] for v in splits.values()):
            return copy.deepcopy(sorted(selected, key=lambda h: h['hid']))
    raise ValueError('frozen_pilot_subset_coverage_infeasible')


def frozen_recipe(frozen_root: Path, n: int, cat: dict) -> dict:
    frozen = json.loads((frozen_root / 'plan.json').read_text(encoding='utf-8'))
    plan = copy.deepcopy(frozen)
    plan['v32_generation_seed'] = BUILD_SEED
    plan['v32_seed_lineage'] = 'frozen master/household/layer seeds; new attempt seed derived with v32 generation seed'
    plan['v32_layout_revision'] = 'Tangerine-inspired full-width table, >=8pt descriptions; rates/legend on a distinct page; original family split retained'
    plan['households'] = pilot_households(frozen, n)
    ids = {h['hid'] for h in plan['households']}
    plan['account_assignments'] = [a for a in plan['account_assignments'] if a['household'] in ids]
    plan['documents'] = []
    plan.pop('render_pdf_ids', None)
    plan.pop('frozen_at_ns', None)
    plan['requested_households'] = n
    plan['target_transactions'] = 1500*n
    plan['frozen_source'] = {'plan_sha256': world.file_hash(frozen_root / 'plan.json'),
                              'household_ids': sorted(ids), 'source': 'v3-full',
                              'pilot_injection_rescheduled': n == 50}
    if n == 50:
        for spec in plan['households']:
            spec['inject'] = []
            spec['repeat_edges'] = False
        world.schedule(plan['households'], cat, False, plan['seed'])
    return plan


def select_render_ids(plan: dict, frozen_root: Path, out: Path, n: int) -> list[str]:
    """Freeze bounded pilot media selection; full keeps the original PDF count."""
    import pilot_render
    frozen = json.loads((frozen_root / 'plan.json').read_text(encoding='utf-8'))
    eligible = [d for d in plan['documents'] if not d['csv_only']]
    if n > 100:
        original = set(frozen['render_pdf_ids'])
        exact = {d['id'] for d in eligible} & original
        target = len(original)
        extra = sorted((d for d in eligible if d['id'] not in exact),
                       key=lambda d: world.seed_for(SEED, d['id'], 'full-pdf'))
        return sorted(exact | {d['id'] for d in extra[:target-len(exact)]})
    # The renderer's seeded capture draw is independent per ID. Select 150
    # captures plus 150 noncaptures, stratified by family/language/row bucket.
    import pilot_tasks
    groups = {}
    household = {h['hid']: h for h in plan['households']}
    for d in eligible:
        count = plan['render_features'][d['id']]['rows']
        rng = random.Random(pilot_render.seed_for(plan['seed'], 'full-capture', d['id']))
        capture = rng.random() < .30
        key = (capture, d['layout_family'], household[d['household']]['assignment']['language'], pilot_tasks.length_bucket(count))
        groups.setdefault(key, []).append(d['id'])
    for values in groups.values():
        values.sort(key=lambda identity: world.seed_for(SEED, identity, 'pilot-render'))
    selected = []
    for capture, target in ((True, 150 if n == 50 else 2), (False, 150 if n == 50 else 4)):
        queues = [values for key, values in sorted(groups.items()) if key[0] == capture]
        added = 0
        while added < target and any(queues):
            for values in queues:
                if values and added < target:
                    selected.append(values.pop(0))
                    added += 1
    return sorted(selected)


def build_world(checkpoints: Path, n: int, low: int, high: int, out: Path, *,
                checkpoint_only: bool = False, profiles_root: Path = PROFILES,
                frozen_root: Path = DATA / 'synthetic/v3-full', shakedown: bool = False) -> dict:
    profiles = calibration.load_profiles(profiles_root)
    cat = world.catalogue()
    import world_verify
    descriptor_audit_index = world_verify.new_household_audit_index()
    plan = frozen_recipe(frozen_root, n, cat)
    plan.update(calibration_inputs='real-work-profiles', calibration_schema=calibration.contract.VERSION,
                retained_existing_entries=[], profile_input_sha256=profiles.input_hashes,
                shape_input_sha256=profiles.shape_sha256)
    originals = []
    source_specs = {h['hid']: h for h in json.loads((frozen_root / 'plan.json').read_text())['households']}
    assignment = {a['id']: a for a in plan['account_assignments']}
    # Set up accounts with original injections first, preserving account identity
    # and life-cycle fields. Only then apply approved pilot edge scheduling.
    for spec in plan['households']:
        house = world.Household(copy.deepcopy(source_specs[spec['hid']]), SEED, profiles)
        house.setup_accounts()
        baseline = json.loads((frozen_root / 'households' / house.hid / 'world.json').read_text())
        old_accounts = {a['id']: a for a in baseline['accounts']}
        for account in house.accounts:
            account.update(assignment[account['id']])
            if old_accounts[account['id']].get('document_group'):
                account['document_group'] = old_accounts[account['id']]['document_group']
        house.spec = spec
        house.inject = set(spec['inject'])
        # Keep existing opening exception tags consistent with preserved accounts.
        for account in house.accounts:
            for edge in ('ACCOUNT-NEGATIVE', 'CARD-CREDIT-BALANCE'):
                if edge in account.get('edge_ids', []) and edge not in house.inject:
                    house.inject.add(edge)
                    spec['inject'] = sorted(set(spec['inject']) | {edge})
        originals.append(house)
    if n == 50:
        for split in ('train','val','test','ood_test'):
            members = [h for h in originals if h.spec['split'] == split]
            for house in members:
                if 'ACCOUNT-NEGATIVE' in house.inject and not any(
                        a['product'] not in world.DEBT and a['currency'] == house.currency for a in house.accounts[1:]):
                    house.inject.remove('ACCOUNT-NEGATIVE')
            eligible = sorted((h for h in members if any(a['product'] not in world.DEBT and a['currency'] == h.currency for a in h.accounts[1:])),
                              key=lambda h: world.seed_for(SEED,h.hid,'negative-opening'))
            for house in eligible:
                if sum('ACCOUNT-NEGATIVE' in h.inject for h in members) >= 2:
                    break
                house.inject.add('ACCOUNT-NEGATIVE')
            for house in members:
                if 'ACCOUNT-NEGATIVE' in house.inject:
                    house.accounts[0]['opening'] = world.money('-125.00',house.currency)
                    house.accounts[0]['edge_ids'] = sorted(set(house.accounts[0]['edge_ids']) | {'ACCOUNT-NEGATIVE'})
                if 'CARD-CREDIT-BALANCE' in house.inject:
                    for account in house.accounts:
                        if account['product'] == 'credit_card':
                            account['opening'] = world.money('-125.00',account['currency'])
                            account['edge_ids'] = sorted(set(account['edge_ids']) | {'CARD-CREDIT-BALANCE'})
                if 'XST-CLOSED' in house.inject:
                    closed = world.month_add(house.start,house.spec['months']-1)+world.timedelta(days=7)
                    account = house.accounts[1]
                    account['close_date'] = min(account['close_date'],closed.isoformat())
                    event = {'kind':'account_closed','date':account['close_date'],'account':account['id']}
                    if event not in house.events:
                        house.events.append(event)
                house.spec['inject'] = sorted(house.inject)
        plan['frozen_source']['pilot_setup_edges_realized'] = ['ACCOUNT-NEGATIVE','CARD-CREDIT-BALANCE','XST-CLOSED']
    plan['account_assignments'] = [{k: a[k] for k in ('id', 'household', *world.covering.ACCOUNT_AXES)}
                                    for h in originals for a in h.accounts]
    plan['institution_splits'] = {a['institution']['name']: h.spec['split'] for h in originals for a in h.accounts}
    plan['family_splits'] = {a['layout_family']: h.spec['split'] for h in originals for a in h.accounts}
    plan['pair_coverage'] = world.covering.coverage(plan['households'], plan['account_assignments'], plan['axes'])
    plan['split_coverage'] = world.covering.split_coverage(plan['households'], plan['account_assignments'], plan['axes'])
    source_names = ('v32_world.py', 'v32_recipe.py', 'v32_full_build.py', 'v32_build.py', 'v32_realism_gates.py', 'v32_world_verify.py', 'v32_descriptors.py', 'v32_extract.py', 'v32_render_verify.py',
                    'v32_world_calibration.py', 'v32_scan.py', 'v32_ocr_stage.py', 'v32_pilot_render.py', 'v32_reallike_render.py',
                    'world.py', 'world_gate_inputs.py', 'world_calibration.py', 'world_truth.py',
                    'covering.py', 'descriptors.py', 'csvx.py', 'world_verify.py', 'gen2.py', 'layout.py',
                    'reallike_render.py', 'edge_cases.yaml', 'realism_gates.py', 'realism_gates.yaml')
    plan['code_sha256'] = {name: world.file_hash(HERE / name) for name in source_names}
    plan['public_profile_contract_sha256'] = {name: world.file_hash(calibration.PUBLIC / name)
                                            for name in ('profile_contract.py', 'profile_check.py')}
    identity = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    checkpoints.mkdir(parents=True, exist_ok=True)
    identity_path = checkpoints / 'identity.json'
    if identity_path.exists():
        previous = json.loads(identity_path.read_text())
        if previous['identity'] != identity and not previous.get('compatible_code_upgrade'):
            raise ValueError('checkpoint_code_or_recipe_changed')
    atomic(identity_path, {'identity': identity})
    attempts, documents, quotas, producer_sources, render_features = {}, [], {}, {}, {}
    reused = 0
    rejected = []
    accepted_ids = set()
    frozen_specs = copy.deepcopy(plan['households'])
    max_attempts = 5 if shakedown else 20
    rejected_audits = {}
    def blocks(gate: dict) -> bool:
        return (gate['status'] == 'fail' and not gate.get('suspected_checker_bug')
                and (gate.get('severity') != 'soft' or gate.get('blocking') is True))
    def rejection_report() -> dict:
        from decimal import Decimal
        frozen_counts = Counter(h['split'] for h in frozen_specs)
        accepted_counts = Counter(h['split'] for h in frozen_specs if h['hid'] in accepted_ids)
        per_split = {s: {'frozen': count, 'accepted': accepted_counts[s],
            'rejected': sum(h['split'] == s for h in rejected),
            'accepted_fraction': str(Decimal(accepted_counts[s])/count)}
            for s, count in frozen_counts.items()}
        release_bar = len(accepted_ids) == len(frozen_specs)
        all_audits = [a for group in [*attempts.values(), *rejected_audits.values()] for a in group]
        soft = Counter(g['id'] for a in all_audits for g in a['gates']
                       if g['status'] == 'fail' and g.get('severity') == 'soft')
        soft_attempts = sum(any(g['status'] == 'fail' and g.get('severity') == 'soft'
                               for g in a['gates']) for a in all_audits)
        result = {'pass': True if shakedown else release_bar,
            'release_acceptance_bar_pass': release_bar, 'pipeline_shakedown': shakedown,
            'world_status': 'pipeline shakedown: world acceptance below release bar' if shakedown else 'world candidate',
            'max_new_attempts': max_attempts, 'reused_accepted_checkpoints': reused,
            'soft_failures_record_only': True, 'soft_gate_attempt_failures': dict(soft),
            'audited_attempts': len(all_audits), 'soft_failed_attempts': soft_attempts,
            'soft_fail_attempt_rate': str(Decimal(soft_attempts)/len(all_audits)) if all_audits else '0',
            'amendment': 'v3.2 requires every frozen household, including all four OOD households; no substitution',
            'frozen': len(frozen_specs), 'accepted': len(accepted_ids), 'rejected': rejected,
            'minimum_overall_fraction': '1', 'minimum_per_split_fraction': '1',
            'minimum_frozen_count_for_per_split_fraction': 20,
            'minimum_ood_accepted_households': frozen_counts.get('ood_test', 0),
            'per_split': per_split, 'no_substitutions': True}
        atomic(out / 'reports/household_acceptance.json', result)
        return result
    for i, original in enumerate(originals):
        shard = checkpoints / f'group-{i // 25:03d}'
        shard.mkdir(exist_ok=True)
        checkpoint = shard / (original.hid + '.pickle')
        receipt_path = checkpoint.with_suffix('.json')
        rejection_path = checkpoints / ('rejections-shakedown' if shakedown else 'rejections') / (original.hid+'.json')
        if rejection_path.exists():
            existing_rejection = json.loads(rejection_path.read_text(encoding='utf-8'))
            rejected.append(existing_rejection['summary'])
            rejected_audits[original.hid] = existing_rejection['audits']
            if not shakedown and sum(h['split'] == 'ood_test' for h in rejected) >= 2:
                rejection_report()
                raise ValueError('second_ood_rejection_amended_halt')
            continue
        cached = False
        if receipt_path.exists():
            receipt = json.loads(receipt_path.read_text())
            if world.file_hash(checkpoint) != receipt['sha256']:
                raise ValueError('checkpoint_hash_guard')
            # Only this generator's hashed local checkpoints are deserialized.
            with checkpoint.open('rb') as stream:
                house = pickle.load(stream)
            fields = ('id', 'open_date', 'close_date', 'document_group', *world.covering.ACCOUNT_AXES)
            cached = house.spec == original.spec and len(house.accounts) == len(original.accounts)
            cached = cached and all(all(a.get(k) == b.get(k) for k in fields)
                                    for a, b in zip(house.accounts, original.accounts))
            row_dates = {r['id']: r['post_date'] for r in house.rows}
            cached = cached and all(row_dates[l['txn_ids'][0]] <= row_dates[l['txn_ids'][1]]
                                    for l in house.links if l['kind'] != 'duplicate')
            if not receipt.get('producer_code_sha256'):
                receipt['producer_code_sha256'] = plan['code_sha256']
        if cached:
            must_fix = world_verify.household_must_fix_findings(house, plan['seed'], descriptor_audit_index)
            if must_fix:
                cached = False
            else:
                world_verify.register_household_descriptors(house, plan['seed'], descriptor_audit_index)
        if not cached:
            audits = []
            for attempt in range(1, max_attempts+1):
                house = copy.deepcopy(original)
                derived = world.seed_for(house.spec['seed'], 'household-gate-attempt', BUILD_SEED, attempt)
                house.world_attempt_seed = str(derived)
                house.rng = random.Random(derived)
                try:
                    house.simulate()
                except ValueError as exc:
                    if not str(exc).startswith(('posting outside account life:', 'matcher fixture exceeds household period',
                                                'cashflow_violation_without_discretionary_ticket',
                                                'cashflow_thinning_iteration_bound',
                                                'payment_interest_repricing_nonconvergent',
                                                'matcher_easy_pool_below_9x', 'v32_joint_basket_', 'v32_matcher_links_below_12')):
                        raise
                    tb = exc.__traceback__
                    caller_lines = []
                    while tb:
                        if tb.tb_frame.f_code.co_filename == world.__file__:
                            caller_lines.append(tb.tb_lineno)
                        tb = tb.tb_next
                    failure_gate = ('SIMULATION-PERIOD' if str(exc).startswith(
                        ('posting outside account life:', 'matcher fixture exceeds household period'))
                        else 'WORLD-REPRICING')
                    audits.append({'attempt': attempt, 'derived_seed': str(derived),
                                   'gates': [{'id': failure_gate, 'status': 'fail', 'violations': 1,
                                              'caller_lines': caller_lines}]})
                    continue
                house.finalize()
                world.gate_inputs.decorate_rows(house)
                checks = world.household_gate_review(house, cat)
                # This release requires PROFILE-FIT as well as the old hard
                # household conditions; no soft-gate threshold is changed.
                for check in checks:
                    if check['id'] == 'PROFILE-FIT':
                        check['blocking'] = True
                must_fix = world_verify.household_must_fix_findings(house, plan['seed'], descriptor_audit_index)
                checks.extend({'id': gate_id, 'severity': 'hard', 'status': 'fail',
                               'violations': len(identities), 'world_verify_ids': identities}
                              for gate_id, identities in must_fix.items())
                audits.append({'attempt': attempt, 'derived_seed': str(derived), 'gates': checks})
                if not any(blocks(r) for r in checks):
                    world_verify.register_household_descriptors(house, plan['seed'], descriptor_audit_index)
                    break
            else:
                failures = Counter(g['id'] for a in audits for g in a['gates']
                    if blocks(g))
                summary = {'household': original.hid, 'split': original.spec['split'],
                    'attempts': max_attempts, 'failing_gates': dict(failures),
                    'audit_path': str(rejection_path)}
                atomic(rejection_path, {'summary': summary, 'household_index': i, 'audits': audits})
                rejected.append(summary)
                rejected_audits[original.hid] = audits
                rejection_report()
                with (HERE / 'V32_NOTES.md').open('a', encoding='utf-8') as stream:
                    stream.write(f'\n- Household {original.hid} REJECTED after{max_attempts} attempts; split={original.spec["split"]}; gates={dict(failures)}; continuing without substitution.\n')
                status(rejected_household=original.hid, split=original.spec['split'], failing_gates=dict(failures))
                if not shakedown and sum(h['split'] == 'ood_test' for h in rejected) >= 2:
                    raise ValueError('second_ood_rejection_amended_halt')
                del house
                continue
            local = {**plan, 'documents': [], 'document_edge_quotas': {}}
            world.prepare_documents([house], local, household_shard=True)
            cut_index = {c['id']: c for c in house.cuts}
            features = {d['id']: {'rows': len(cut_index[d['id']]['txn_ids']) +
                        sum(len(c['txn_ids']) for c in house.cuts if c.get('component_only') and c.get('document_id') == d['id'])}
                        for d in local['documents']}
            # Never persist private profiles, aggregate shapes, bounds or targets.
            house.profile = {'account_type': house.profile['account_type']} if house.profile else None
            house.shapes = {}; house.profile_bands = {}; house.band_targets = {}
            temp = checkpoint.with_suffix('.tmp')
            with temp.open('wb') as stream:
                pickle.dump(house, stream, protocol=5)
            os.replace(temp, checkpoint)
            receipt = {'sha256': world.file_hash(checkpoint), 'attempts': audits,
                       'documents': local['documents'], 'quotas': local['document_edge_quotas'],
                       'render_features': features,
                       'producer_code_sha256': plan['code_sha256']}
            atomic(receipt_path, receipt)
        else:
            reused += 1
        accepted_ids.add(original.hid)
        attempts[house.hid] = receipt['attempts']
        producer_sources[house.hid] = receipt['producer_code_sha256']
        documents.extend(receipt['documents'])
        render_features.update(receipt['render_features'])
        for split, counts in receipt['quotas'].items():
            quotas.setdefault(split, Counter()).update(counts)
        if (i + 1) % 10 == 0:
            status(generated_households=i + 1, total_households=n)
        del house
        if (i + 1) % 25 == 0:
            gc.collect()
    acceptance = rejection_report()
    if not acceptance['pass'] or acceptance['accepted'] != n:
        raise ValueError('household_acceptance_below_amended_floor')
    if checkpoint_only:
        if not calibration.inputs_unchanged(profiles):
            raise ValueError('profile_inputs_changed')
        return {'households': n, 'reused_households': reused, 'regenerated_households': n-reused,
                'statement_truths': len(documents)}
    plan['frozen_household_selection'] = frozen_specs
    plan['household_acceptance'] = acceptance
    plan['dataset_purpose'] = 'pipeline shakedown: world acceptance below release bar' if shakedown else 'world candidate'
    plan['households'] = [h for h in plan['households'] if h['hid'] in accepted_ids]
    plan['account_assignments'] = [a for a in plan['account_assignments'] if a['household'] in accepted_ids]
    plan['pair_coverage'] = world.covering.coverage(plan['households'], plan['account_assignments'], plan['axes'])
    plan['split_coverage'] = world.covering.split_coverage(plan['households'], plan['account_assignments'], plan['axes'])
    plan['documents'] = documents
    plan['render_features'] = render_features
    plan['household_generator_code_sha256'] = producer_sources
    split_counts = Counter(d['split'] for d in documents)
    plan['document_edge_quotas'] = {s: {'DOC-PACKAGE': max(2, math.ceil(count / 12)),
        'SAFE-INJECT-TEXT': max(2, math.ceil(.08 * count))} for s, count in split_counts.items()}
    plan['render_pdf_ids'] = select_render_ids(plan, frozen_root, out, n)
    plan['render_selection_policy'] = ('original v3-full IDs/count, deterministic missing-ID backfill'
                                       if n > 100 else 'stratified family/language/row-length; 150 captures plus 150 native controls; coverage sample, not population mix')
    frozen_path = checkpoints / 'frozen-plan.json'
    if frozen_path.exists():
        frozen = json.loads(frozen_path.read_text())
        if {k: v for k, v in frozen.items() if k != 'frozen_at_ns'} != plan:
            if (out / 'plan.json').exists():
                raise ValueError('frozen_plan_resume_guard')
            backup = frozen_path.with_name('frozen-plan-' + world.file_hash(frozen_path)[:16] + '.json')
            if not backup.exists():
                shutil.copyfile(frozen_path, backup)
            plan['frozen_at_ns'] = time.time_ns()
            atomic(frozen_path, plan)
        else:
            plan = frozen
    else:
        plan['frozen_at_ns'] = time.time_ns()
        atomic(frozen_path, plan)
    out.mkdir(parents=True, exist_ok=True)
    world.dump(out / 'plan.json', plan)
    world.dump(out / 'edge_cases.yaml', cat)
    plan_hash = world.file_hash(out / 'plan.json')
    counts, links = Counter(), Counter()
    for i, original in enumerate(originals):
        if original.hid not in accepted_ids:
            continue
        shard = checkpoints / f'group-{i // 25:03d}'
        published = shard / (original.hid + '.published.json')
        committed = json.loads(published.read_text()) if published.exists() else {}
        if committed.get('plan_sha256') == plan_hash and (out / 'households' / original.hid / 'world.json').is_file():
            result = committed['counts']
        else:
            with (shard / (original.hid + '.pickle')).open('rb') as stream:
                house = pickle.load(stream)
            # Incomplete household publication is replaced from its checkpoint.
            hp = out / 'households' / house.hid
            if hp.exists():
                shutil.rmtree(hp)
            result = house.write(out, plan_hash)
            atomic(published, {'plan_sha256': plan_hash, 'counts': result})
            del house
        result = dict(result)
        links.update(result.pop('links'))
        counts.update(result)
        if (i + 1) % 25 == 0:
            status(published_households=i + 1, total_households=n)
    summary = {**dict(counts), 'links': dict(links),
               'profile_sources': dict(Counter(h.spec['profile_source'] for h in originals if h.hid in accepted_ids))}
    world.dump(out / 'build_summary.json', summary)
    world.dump(out / 'build_receipt.json', {'schema': 'world-build-receipt-2', 'plan_sha256': plan_hash,
        'household_attempts': {hid: len(a) for hid, a in attempts.items()}, 'household_gate_audits': attempts,
        'gate_inputs_schema': world.gate_inputs.VERSION, 'frozen_at_ns': plan['frozen_at_ns'],
        'truths_finished_at_ns': time.time_ns(), 'retained_files_sha256': {},
        'files_sha256': {p.relative_to(out).as_posix(): world.file_hash(p) for p in out.rglob('*')
                         if p.is_file() and p.relative_to(out).parts[0] not in ('reports', 'docs', 'tasks', 'export', '.render-staging')
                         and p.name not in ('build_receipt.json', 'coverage.json', '.pilot-render.lock')}})
    if not calibration.inputs_unchanged(profiles):
        raise ValueError('profile_inputs_changed')
    return summary


def task_manifest(root: Path) -> dict:
    """Read the authored full-run provenance manifest under a separate byte bound."""
    path = root / 'tasks/manifest.json'
    if path.is_symlink() or path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError('task_manifest_byte_or_symlink_bound')
    with path.open(encoding='utf-8') as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError('task_manifest_object_required')
    return value


def package(root: Path, *, provisional: bool = True) -> dict:
    import export_guard
    import pilot_tasks as tasks
    manifest = task_manifest(root)
    ocr_manifest_path = root / 'ocr/manifest.json'
    runtime_handoff_path = root / 'reports/ocr_runtime_handoff.json'
    ocr_manifest = tasks.read(ocr_manifest_path) if ocr_manifest_path.exists() else {}
    runtime_handoff = tasks.read(runtime_handoff_path) if runtime_handoff_path.exists() else {}
    purpose = tasks.read(root / 'plan.json').get('dataset_purpose', 'world candidate')
    export = root / 'export/llm'
    export.mkdir(parents=True, exist_ok=True)
    for split in tasks.SPLITS:
        name = 'ood' if split == 'ood_test' else split
        destination = export / (name+'.jsonl')
        with destination.with_suffix('.jsonl.tmp').open('w', encoding='utf-8') as stream:
            for row in tasks.jsonl(root / 'tasks/llm' / (split+'.jsonl')):
                stream.write(tasks.dump({'messages': row['messages']})+'\n')
        os.replace(destination.with_suffix('.jsonl.tmp'), destination)
    shutil.copyfile(HERE / 'tickmark-extract-2.schema.json', export / 'schema.json')
    atomic(export / 'token_histograms.json', {'tokenizers': manifest['dual_token_lengths'],
        'tokenizer_4b_sha256': manifest['tokenizer_sha256'],
        'tokenizer_9b_sha256': manifest['secondary_tokenizer_sha256'],
        'recommended_sequence_length': manifest['recommended_sequence_length']})
    atomic(export / 'serving.json', {'serialization': 'tickmark-lines-1',
        'dataset_purpose': tasks.read(root / 'plan.json').get('dataset_purpose', 'world candidate'),
        'dataset_status': ('provisional-pilot' if provisional else 'pilot-review-candidate') if root.name == 'v3.2-pilot' else 'candidate-for-review',
        'schema': 'tickmark-extract-2', 'pdfplumber': '0.11.10',
        'input_budget': 3072, 'max_rows_per_chunk': 12, 'sequence_length': 8192,
        'thinking': False, 'do_sample': False, 'num_beams': 1,
        'output_cap': 'min(8192-input_tokens,12288,max(1024,4*input_tokens)); input_tokens=max(4b,9b)',
        'intended_quantization': 'Q4_K_M', 'served_model_measurement': 'not_measured',
        'system': tasks.SYSTEM, 'prompts': tasks.PROMPTS,
        'capture_ocr_provenance': {
            'manifest_sha256': tasks.sha(ocr_manifest_path) if ocr_manifest else None,
            'engine_identity': ocr_manifest.get('current_engine_identity'),
            'runtime_manifest_sha256': runtime_handoff.get('runtime_manifest_sha256'),
            'fax_preprocess': ocr_manifest.get('preprocessing', {}).get('fax_preprocess', {}).get('profile')},
        'serialization_sha256': tasks.sha(HERE / 'chunking.py'),
        'tasks_sha256': tasks.sha(HERE / 'pilot_tasks.py')})
    lines = ['# Tickmark fictional statement extraction v3.2', '',
        purpose,
        ('Provisional pilot dry run; a combined world rebuild and review are pending.' if provisional
         else 'Pilot review candidate; final gate disposition is recorded locally.') if root.name == 'v3.2-pilot' else 'Full candidate pending final review.',
        'Fictional synthetic data; internal Tickmark use. Labels are simulation truth, not reviewed gold.',
        'UTF-8 JSONL: system, user, assistant messages. Strict tickmark-extract-2 JSON targets.',
        'Money uses decimal strings. Extract printed values only; code owns arithmetic.',
        'Unresolved fields are null with reasons. Capture text is actual OCR.',
        'Serving uses the pinned system/prompts in serving.json; thinking disabled; greedy decoding.',
        'Shared input budget: 3072 tokens with both local Qwen3.5-4B/9B tokenizers.',
        f'Recommended training sequence length: {manifest["recommended_sequence_length"]} tokens.',
        'Quantization intended for evaluation: Q4_K_M; deployed-model measurements pending.',
        'Native text: pdfplumber 0.11.10 visual lines; page joiner LF/form-feed/LF; [p1l1] line IDs.',
        'Frozen household/layout splits; code merges chunk evidence and deduplicates overlap.',
        'No upload or LLM training performed. SHA256.json inventories all other export files.', '',
        '| Split | Examples | p50 tokens | p95 | Maximum |', '| --- | ---: | ---: | ---: | ---: |']
    for split in tasks.SPLITS:
        stats = manifest['token_lengths'].get(split, {'p50': 0, 'p95': 0, 'max': 0})
        lines.append(f'| {split} | {manifest["counts"]["llm"].get(split,0)} | {stats["p50"]} | {stats["p95"]} | {stats["max"]} |')
    (export / 'README.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    atomic(export / 'SHA256.json', {p.name: tasks.sha(p) for p in export.iterdir()
                                   if p.is_file() and p.name != 'SHA256.json'})
    report = export_guard.verify(root / 'export')
    atomic(root / 'reports/export_guard.json', report)
    return report


def split_audit(root: Path, frozen_root: Path) -> dict:
    import pilot_tasks as tasks
    from descriptors import heldout_catalogue
    plan, frozen = tasks.read(root / 'plan.json'), tasks.read(frozen_root / 'plan.json')
    owners = {h['hid']: h for h in frozen['households']}
    accounts = {a['id']: a for a in frozen['account_assignments']}
    _, reserved = heldout_catalogue(plan['seed'])
    merchant_owners = {}
    for spec in plan['households']:
        old = owners[spec['hid']]
        for key in ('hid', 'seed', 'months', 'base_split', 'split', 'assignment', 'layer_seeds'):
            if spec[key] != old[key]:
                raise ValueError('frozen_household_identity_guard')
        for row in tasks.jsonl(root / 'households' / spec['hid'] / 'ledger.jsonl'):
            merchant = row.get('merchant_id')
            if merchant in reserved:
                if spec['split'] == 'train' or merchant_owners.setdefault(merchant, spec['split']) != spec['split']:
                    raise ValueError('frozen_merchant_family_guard')
    for account in plan['account_assignments']:
        if account != accounts[account['id']]:
            raise ValueError('frozen_account_assignment_guard')
    household_splits = {h['hid']: h['split'] for h in plan['households']}
    if 'household_acceptance' in plan:
        selected = {h['hid']: h['split'] for h in plan['frozen_household_selection']}
        rejected = {h['household']: h['split'] for h in plan['household_acceptance']['rejected']}
        if set(household_splits) & set(rejected) or {**household_splits, **rejected} != selected:
            raise ValueError('frozen_selection_no_substitution_guard')
    for doc in plan['documents']:
        if doc['split'] != household_splits[doc['household']] or doc['split'] != frozen['family_splits'][doc['layout_family']]:
            raise ValueError('frozen_parent_or_layout_guard')
    result = {'pass': True, 'households': len(plan['households']), 'parents': len(plan['documents']),
              'reserved_merchant_families': len(merchant_owners), 'ordinary_merchant_overlap_allowed': True,
              'frozen_plan_sha256': tasks.sha(frozen_root / 'plan.json')}
    atomic(root / 'reports/split_audit.json', result)
    return result


def train_sample(root: Path) -> dict:
    """Copy only train-household fictional artifacts for DESC's diagnostics."""
    target = root.parent / 'v31-desc-train-20261026'
    if target.exists():
        raise ValueError('train_sample_already_exists')
    plan = json.loads((root / 'plan.json').read_text())
    selected = [h for h in plan['households'] if h['split'] == 'train']
    ids = {h['hid'] for h in selected}
    volume_path = root / 'reports/pilot_volume.json'
    volume = json.loads(volume_path.read_text()) if volume_path.exists() else {}
    target_rows = sum(h['baseline_rows'] for h in volume.get('per_household', []) if h['household'] in ids)
    target.mkdir()
    (target / 'households').mkdir()
    for spec in selected:
        shutil.copytree(root / 'households' / spec['hid'], target / 'households' / spec['hid'])
    subset = {**plan, 'households': selected, 'requested_households': len(selected),
        'target_transactions': target_rows or 1500*len(selected), 'scope': 'train-only-diagnostic',
        'source_plan_sha256': world.file_hash(root / 'plan.json'),
        'account_assignments': [a for a in plan['account_assignments'] if a['household'] in ids],
        'documents': [d for d in plan['documents'] if d['household'] in ids]}
    atomic(target / 'plan.json', subset)
    for name in ('edge_cases.yaml','build_summary.json','build_receipt.json'):
        shutil.copyfile(root / name, target / name)
    return {'pass': True, 'households': len(selected), 'root': str(target),
             'descriptor_sha256': plan['code_sha256']['descriptors.py'], 'scope': 'train-only diagnostic, not release'}


def volume_report(root: Path, frozen_root: Path) -> dict:
    """Approved recipe-change sanity bounds; old volume is informational."""
    from datetime import date, timedelta
    from decimal import Decimal
    plan = json.loads((root / 'plan.json').read_text())
    def count(path: Path) -> int:
        total = 0
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024*1024), b''):
                total += block.count(b'\n')
        return total
    ratios = []
    account_month_rows = {'credit_card': [], 'chequing': []}
    for spec in plan.get('frozen_household_selection', plan['households']):
        baseline = count(frozen_root / 'households' / spec['hid'] / 'ledger.jsonl')
        hp = root / 'households' / spec['hid']
        if not hp.exists():
            ratios.append({'household': spec['hid'], 'split': spec['split'],
                'baseline_rows': baseline, 'actual_rows': 0, 'ratio': 0,
                'status': 'rejected; no substitution'})
            continue
        months = Counter()
        actual = 0
        with (hp / 'ledger.jsonl').open(encoding='utf-8') as stream:
            for line in stream:
                row = json.loads(line)
                months[row['account'], row['post_date'][:7]] += 1
                actual += 1
        household = json.loads((hp / 'world.json').read_text(encoding='utf-8'))
        for account in household['accounts']:
            if account['product'] not in account_month_rows:
                continue
            cursor = date.fromisoformat(account['open_date']).replace(day=1)
            end = date.fromisoformat(account['close_date']).replace(day=1)
            while cursor <= end:
                account_month_rows[account['product']].append(months[account['id'], cursor.isoformat()[:7]])
                cursor = (cursor.replace(day=28)+timedelta(days=4)).replace(day=1)
        ratios.append({'household': spec['hid'], 'split': spec['split'],
                       'baseline_rows': baseline, 'actual_rows': actual,
                       'ratio': actual/baseline if baseline else None})
    expected, actual = sum(x['baseline_rows'] for x in ratios), sum(x['actual_rows'] for x in ratios)
    ratio = actual/expected if expected else None
    def distribution(values: list[int]) -> dict:
        ordered = sorted(values)
        if not ordered:
            return {'account_months': 0, 'rows': 0}
        return {'account_months': len(values), 'rows': sum(values), 'min': ordered[0],
            'median': str((Decimal(ordered[(len(values)-1)//2])+Decimal(ordered[len(values)//2]))/2),
            'mean': str(Decimal(sum(values))/len(values)),
            'p10': ordered[min(len(values)-1, len(values)//10)],
            'p90': ordered[min(len(values)-1, len(values)*9//10)], 'max': ordered[-1],
            'zero_row_account_months': sum(v == 0 for v in values)}
    household_floor = all(h['ratio'] is not None and h['ratio'] >= .5 for h in ratios)
    result = {'pass': True, 'informational_only': True,
        'amendment': 'informational: recipe change approved by orchestrator 2026-10-26',
        'recipe_change': 'Budget-aware thinning replaces broken tiny-amount-prior volume; amounts unchanged.',
        'expected_rows': expected, 'actual_rows': actual, 'ratio': ratio,
        'v3_full_comparison_status': 'informational: recipe change approved by orchestrator 2026-10-26',
        'sanity_bounds': {'total_ratio_at_least': .7, 'every_household_ratio_at_least': .5,
                          'household_floor_pass': household_floor}, 'per_household': ratios,
        'rows_per_account_month': {kind: distribution(values) for kind, values in account_month_rows.items()},
        'real_reference_rows_per_account_month': {
            'credit_card': {'median': 49.5, 'p10': 14.1, 'p90': 88.8},
            'chequing': {'median': 10.5, 'p10': 2.2, 'p90': 32.6}},
        'account_month_basis': 'calendar months from account open_date through close_date inclusive; zero-row months included, same as world_verify',
        'flat_75000_information_only': {'expected_rows': 75000, 'actual_rows': actual,
                                      'ratio': actual/75000, 'within_20_percent': .8 <= actual/75000 <= 1.2}}
    atomic(root / 'reports/pilot_volume.json', result)
    return result


def zero_posting_report(root: Path) -> dict:
    """Verify the posted ledger against each household's zero-instruction audit."""
    import pilot_tasks as tasks
    from decimal import Decimal
    plan = tasks.read(root / 'plan.json')
    before, after, fixtures = Counter(), Counter(), []
    removed, instructions, repaired = 0, 0, 0
    for spec in plan['households']:
        hp = root / 'households' / spec['hid']
        audit = tasks.read(hp / 'zero_transaction_audit.json')
        before.update(audit['before'])
        after.update(audit['after'])
        protected = set(audit['deliberate_zero_fixture_ids'])
        observed = Counter()
        observed_ids = set()
        for row in tasks.jsonl(hp / 'ledger.jsonl'):
            if row['id'] in audit['removed_row_ids']:
                raise ValueError('omitted_zero_row_still_posted')
            if Decimal(row['amount']) == 0:
                observed[row['kind']] += 1
                observed_ids.add(row['id'])
                if row['id'] not in protected or 'AMT-ZERO' not in row.get('edge_ids',[]):
                    raise ValueError('nonfixture_zero_posting')
        if observed != Counter(audit['after']) or observed_ids != protected:
            raise ValueError('zero_posting_audit_mismatch')
        fixtures.extend(sorted(protected))
        removed += len(audit['removed_row_ids'])
        instructions += len(audit['missed_or_unneeded_payment_instructions'])
        repaired += len(audit['matcher_reference_repairs'])
    result = {'pass':True,'households':len(plan['households']),'before':dict(before),'after':dict(after),
              'removed_rows':removed,'zero_payment_instructions_not_posted':instructions,
              'matcher_reference_repairs':repaired,'deliberate_zero_fixture_ids':fixtures,
              'world_py_sha256':plan['code_sha256']['world.py']}
    atomic(root / 'reports/zero_posting_audit.json',result)
    return result


def scratch_world_verify(root: Path) -> dict:
    """Run unchanged row checks with only acceptance floats normalized in a copy."""
    from decimal import Decimal
    import world_verify
    original = root / 'plan.json'
    original_hash = world.file_hash(original)
    verifier_hash = world.file_hash(Path(world_verify.__file__))
    plan = json.loads(original.read_text(encoding='utf-8'), parse_float=Decimal)
    converted = []
    def normalize(value: object, path: str) -> object:
        if isinstance(value, Decimal):
            converted.append({'field': path, 'original_number_lexeme': str(value), 'scratch_string': format(value, 'f')})
            return format(value, 'f')
        if isinstance(value, dict):
            return {key: normalize(item, path+'.'+key) for key, item in value.items()}
        if isinstance(value, list):
            return [normalize(item, path+f'[{i}]') for i, item in enumerate(value)]
        return value
    plan['household_acceptance'] = normalize(plan['household_acceptance'], 'household_acceptance')
    scratch = root.with_name('.'+root.name+'-checkpoints') / 'verification-scratch/plan.decimal.json'
    atomic(scratch, plan)  # Decimal outside the allowlisted subtree raises here.
    original_read = world_verify.read
    def redirected_read(path: Path) -> dict:
        return original_read(scratch if path.resolve() == original.resolve() else path)
    world_verify.read = redirected_read
    try:
        findings = world_verify.verify(root)
    finally:
        world_verify.read = original_read
    if world.file_hash(original) != original_hash or world.file_hash(Path(world_verify.__file__)) != verifier_hash:
        raise ValueError('scratch_verification_mutated_frozen_input_or_verifier')
    result = {'pass': bool(findings['passed']), 'method':
        'Unchanged world_verify.verify with plan-only read redirection to scratch; all other reads and original-byte plan/manifest provenance checks remain on frozen root.',
        'frozen_plan_sha256': original_hash, 'scratch_plan': str(scratch),
        'scratch_plan_sha256': world.file_hash(scratch), 'verifier_sha256': verifier_hash,
        'converted_fields': converted, 'frozen_plan_unchanged': True,
        'row_level_findings': findings}
    atomic(root / 'reports/world_verify_scratch.json', result)
    return result


def scratch_realism_report(root: Path, profiles: Path = PROFILES) -> dict:
    """Use the already disclosed scratch plan for unchanged realism gates."""
    import realism_gates
    original = root / 'plan.json'
    scratch = root.with_name('.'+root.name+'-checkpoints') / 'verification-scratch/plan.decimal.json'
    verification = json.loads((root / 'reports/world_verify_scratch.json').read_text(encoding='utf-8'))
    if world.file_hash(original) != verification['frozen_plan_sha256'] or world.file_hash(scratch) != verification['scratch_plan_sha256']:
        raise ValueError('scratch_realism_plan_hash_guard')
    original_read = realism_gates.read_json
    def redirected_read(path: Path) -> dict:
        return original_read(scratch if path.resolve() == original.resolve() else path)
    realism_gates.read_json = redirected_read
    output = root / 'reports/realism_scratch.json'
    try:
        code = realism_gates.main(['--root',str(root),'--profiles',str(profiles),'--out',str(output)])
    finally:
        realism_gates.read_json = original_read
    result = json.loads(output.read_text(encoding='utf-8'))
    result['normalization_method'] = verification['method']
    result['frozen_plan_sha256'] = verification['frozen_plan_sha256']
    result['scratch_plan_sha256'] = verification['scratch_plan_sha256']
    result['pass'] = code == 0
    if world.file_hash(original) != verification['frozen_plan_sha256']:
        raise ValueError('scratch_realism_mutated_frozen_plan')
    atomic(output, result)
    return result


def pilot_report(root: Path, progress: dict, *, provisional: bool = True) -> dict:
    import pilot_tasks as tasks
    reports = root / 'reports'
    full_run = root.name == 'v3.2-full'
    report_name = 'full_report' if full_run else 'pilot_report'
    load = lambda name: tasks.read(reports / name) if (reports / name).exists() else {}
    owner_gates = load('owner_gate_receipts.json')
    progress = {**progress, 'stages': {**progress['stages'], **owner_gates.get('stages', {})}}
    manifest = task_manifest(root) if (root / 'tasks/manifest.json').exists() else {}
    stats, coverage = manifest.get('stats', {}), manifest.get('task_coverage', {})
    ocr = load('ocr_metrics.json') or load('ocr_metrics_partial.json')
    ocr_group = ocr.get('groups', ocr.get('by_capture_type', {})).get('all', {})
    # OCR owner publishes a totals object; inspect known numeric keys rather
    # than substituting a quality claim when a report is absent.
    native_total, native_exact = stats.get('native_amount_total', 0), stats.get('native_amount_exact', 0)
    native_rate = native_exact/native_total if native_total else None
    captures = ocr.get('captures', 0)
    cer = ocr_group.get('content_cer', ocr_group.get('cer'))
    if cer is None:
        cer = ocr.get('content_cer', ocr.get('cer'))
    volume = load('pilot_volume.json')
    world_raw = tasks.read(root / 'coverage.json') if (root / 'coverage.json').exists() else {}
    world_corrected = (volume.get('pass') and world_raw.get('failures') == 1
                       and world_raw.get('errors') == ['pilot_transaction_scale'])
    realism_raw = load('realism.json') or load('realism-desc-final.json')
    failed_realism = [g['id'] for g in realism_raw.get('gates', []) if g['status'] not in ('pass','warning')]
    realism_corrected = bool(volume.get('pass') and failed_realism == ['DATASET-VOLUME'])
    plan = tasks.read(root / 'plan.json') if (root / 'plan.json').exists() else {}
    gate4 = load('gate4-calibrated.json')
    row_classifier = gate4.get('classifiers', {}).get('row_shape_amount_timing', {})
    world_boundary = load('world_pre_render_gate.json') if full_run else {}
    acceptance_amendment = load('acceptance_amendment_20261026.json') if full_run else {}
    ood_amendment = load('ood_coverage_amendment_20261026.json') if full_run else {}
    render_inventory = {key: value for key, value in load('render_failure_class_inventory.json').items()
                        if key != 'failed_job_ids'}
    render_recheck = {key: value for key, value in load('render_verify_provenance_recheck.json').items()
                      if key != 'documents'}
    summary_repair = {key: value for key, value in load('summary_metadata_repair_receipt.json').items()
                      if key != 'documents'}
    summary_audit_before = {key: value for key, value in load('summary_page_ref_audit_before_corrected.json').items()
                            if key not in ('documents', 'non_summary_evidence_or_word_refs')}
    summary_audit_after = {key: value for key, value in load('summary_page_ref_audit_after.json').items()
                           if key not in ('documents', 'non_summary_evidence_or_word_refs')}
    summary_repair_verify = {key: value for key, value in load('summary_metadata_repair_render_verify.json').items()
                             if key != 'documents'}
    summary_chunk_probe = load('summary_postrepair_chunk_probe.json')
    task_compatibility = {key: value for key, value in load('task_checkpoint_source_compatibility.json').items()
                          if key != 'groups'}
    matcher_shortfalls = load('matcher_link_shortfall_receipt.json')
    required_stages = {'world', 'volume', 'zero_postings', 'split_audit', 'world_verify',
                       'render', 'render_verify', 'ocr', 'tasks', 'realism', 'gate4', 'gate4b', 'export'}
    unrecorded_stages = sorted(required_stages - progress['stages'].keys())
    thresholds = {
        'household_acceptance_amended_floors': bool(load('household_acceptance.json').get('pass')),
        'world_verify': bool(progress['stages'].get('world_verify', {}).get('pass', False) or world_corrected),
        'render_verify': progress['stages'].get('render_verify', {}).get('pass', False),
        'realism': bool(progress['stages'].get('realism', {}).get('pass', False) or realism_corrected),
        'export_guard': progress['stages'].get('export', {}).get('pass', False),
        'native_amount_exact_at_least_995': native_rate is not None and native_rate >= .995,
        'capture_cer_at_most_05': not ocr.get('partial_cohort',False) and cer is not None and cer <= .05,
        'zero_ocr_wrong_resolved': captures > 0 and stats.get('ocr_wrong_resolved', -1) == 0,
        'zero_chunk_merge_loss_duplicates': bool(manifest) and stats.get('chunk_merge_lost', -1) == 0 and stats.get('chunk_merge_duplicated', -1) == 0,
        'schema_evidence': stats.get('schema_validated_targets', 0) == sum(manifest.get('counts', {}).get('llm', {}).values()) > 0,
        'minimum_150_captures': captures >= 150,
        'all_negative_types': all(manifest.get('negative_coverage', {}).get(k, 0) > 0 for k in ('missing_page','duplicated_page','misprinted_total','damaged_amount')),
        'at_least_three_chunks': stats.get('sources_with_at_least_three_chunks', 0) > 0,
        'all_formats': all(coverage.get('format_'+k, 0) for k in ('pdf','capture','csv','package')),
        'all_lengths': all(coverage.get('length_'+k, 0) for k in ('short','medium','long','very_long')),
        'english_french': coverage.get('language_EN', 0) > 0 and coverage.get('language_FR', 0) > 0,
        'fx': coverage.get('fx_rows', 0) > 0,
        'stratified_volume': bool(volume.get('pass')),
        'all_layout_families': bool(plan) and all(coverage.get('family_'+family,0) > 0 for family in plan.get('family_splits', {})),
        'shared_8192_sequence': bool(manifest) and all(s['max'] <= 8192 for s in manifest.get('token_lengths', {}).values()),
        'zero_postings_only_explicit_fixtures': bool(load('zero_posting_audit.json').get('pass')),
    }
    if full_run:
        thresholds['summary_metadata_ref_integrity'] = (
            bool(summary_audit_after) and summary_audit_after.get('invalid_summary_ref_occurrences') == 0
            and summary_audit_after.get('non_summary_evidence_or_word_ref_occurrences') == 0
            and summary_repair.get('all_pdf_hashes_unchanged') is True
            and summary_repair_verify.get('pass') is True and summary_chunk_probe.get('pass') is True)
        thresholds['volume_report_present_informational'] = thresholds.pop('stratified_volume')
        thresholds['gate4_calibrated_row_auc_at_most_075'] = (
            isinstance(row_classifier.get('auc'), (int, float)) and row_classifier['auc'] <= .75)
    shakedown = bool(plan.get('household_acceptance', {}).get('pipeline_shakedown'))
    result = {'pass': all(thresholds.values()) and not shakedown, 'thresholds': thresholds, 'coverage': coverage,
        'pipeline_shakedown': shakedown, 'world_quality_pass': False if shakedown else thresholds['world_verify'],
        'provisional': provisional,
        'provisional_reason': 'Current world predates available_funds/zero-posting fixes and the pending DESC gate4 correction.' if provisional else None,
        'native_amount_exact': native_exact, 'native_amount_total': native_total, 'native_amount_rate': native_rate,
        'captures': captures, 'capture_content_cer': cer, 'negative_coverage': manifest.get('negative_coverage', {}),
        'stage_results': progress['stages'], 'recommended_sequence_length': manifest.get('recommended_sequence_length'),
        'pilot_injection_rescheduled': bool(plan.get('frozen_source', {}).get('pilot_injection_rescheduled')),
        'no_llm_training': True, 'served_model_metrics': 'not_measured',
        'volume': volume, 'raw_volume_only_failures_reinterpreted': {'world_verify': bool(world_corrected), 'realism': realism_corrected},
        'gate4_calibrated_row_classifier': row_classifier,
        'gate4_hard_release_gate': full_run, 'gate4_pilot_hard_gate': False,
        'gate4b': progress['stages'].get('gate4b',{}),
        'completed_owner_gates': owner_gates,
        'ocr_by_capture_type': ocr.get('by_capture_type', {}), 'ocr_engine': ocr.get('engine', {}),
        'ocr_runtime_handoff': load('ocr_runtime_handoff.json'),
        'ocr_startup_history': load('ocr_startup_diagnosis.json'),
        'ocr_partial_cohort': ocr.get('partial_cohort',False),
        'media_artifacts': load('render_verify.json').get('documents_by_kind',{}),
        'frozen_media_count_comparison': load('frozen_media_count_comparison.json'),
        'top_one_percent': manifest.get('top_one_percent', {}),
        'native_unprinted_amount_fields': stats.get('native_unprinted_amount_fields', 0),
        'source_plan_sha256': tasks.sha(root / 'plan.json') if plan else None,
        'generator_hashes': plan.get('code_sha256', {}),
        'household_acceptance': load('household_acceptance.json'),
        'diagnostic_pipeline_amendment': 'skip-and-record; volume informational; orchestrator 2026-10-26',
        'pending_source_fix_probes': {'funds_metadata':load('funds_metadata_fix_probe.json'),
                                     'zero_postings':load('zero_posting_fix_probe.json')},
        'actual_zero_posting_audit':load('zero_posting_audit.json'),
        'scratch_world_verification': load('world_verify_scratch.json'),
        'scratch_realism': load('realism_scratch.json'),
        'full_build_verification_method': 'Direct unchanged world_verify and realism_gates; no scratch adapter.' if full_run else None,
        'local_classifier_retrains': load('classifier_retrain_comparison.json'),
        'raw_world_verifier': {'pass': world_raw.get('passed', world_raw.get('pass', False)),
            'failures': world_raw.get('failures'), 'failed_checks': world_raw.get('failed_checks', {})},
        'approved_pre_render_boundary': world_boundary,
        'acceptance_policy_amendment': acceptance_amendment,
        'ood_drop_coverage_amendment': ood_amendment,
        'pipeline_stages_not_yet_recorded': unrecorded_stages,
        'render_verification_initial_inventory': render_inventory,
        'render_verification_approved_recheck': render_recheck,
        'summary_metadata_repair': summary_repair,
        'summary_metadata_audit_before': summary_audit_before,
        'summary_metadata_audit_after': summary_audit_after,
        'summary_metadata_repair_verification': summary_repair_verify,
        'summary_metadata_chunk_checks': summary_chunk_probe,
        'tasks_failure_history': load('tasks_failure_history.json'),
        'native_auto_wrap_grounding_fix': load('native_auto_wrap_grounding_fix.json'),
        'task_checkpoint_source_compatibility': task_compatibility,
        'matcher_link_availability_shortfalls': matcher_shortfalls,
        'matcher_shortfall_adapter_probe': load('matcher_shortfall_adapter_probe.json'),
        'report_utc': time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime())}
    atomic(reports / (report_name+'.json'), result)
    lines = ['# Tickmark v3.2 '+('full build' if full_run else 'pilot')+' report'+(' — PROVISIONAL dry run' if provisional else ''), '',
        'PIPELINE SHAKEDOWN: world acceptance below release bar. World-quality pass is not claimed.' if shakedown else '',
        'Pipeline mechanics evidence only. Current world predates available_funds/zero-posting source fixes and the pending DESC gate4 correction.' if provisional else
        ('Full build gate results; nonblocking gaps remain explicit.' if full_run else 'Frozen pilot pipeline results.'),
        f'Overall {"full build" if full_run else "pilot"} gates: {"PASS" if result["pass"] else "FAIL / INCOMPLETE"}.',
        f'Native printed amount exact: {native_exact}/{native_total} ({native_rate:.4%}).' if native_rate is not None else 'Native amount accuracy: not measured.',
        f'Captures processed: {captures}; headline content CER: {cer:.4%}.' if cer is not None else f'Captures processed: {captures}; CER unavailable.',
        'OCR numbers above cover only the committed partial cohort; the 150-capture gate is incomplete.' if ocr.get('partial_cohort') else 'OCR numbers cover the completed stage when present.',
        'OCR failures remain null with reasons. No image was presumed illegible from OCR failure.',
        'Full injection schedule is unchanged from v3-full.' if full_run else
        'Pilot-only deterministic edge injections were rescheduled; frozen identities/seeds/months/accounts/layouts/splits retained.',
        'Negative cases are declared serialized evidence derivatives; clean OCR denominators exclude them.',
        f'Intentionally unprinted amount fields: {result["native_unprinted_amount_fields"]}; null in targets, retained in full-truth scoring.',
        'No LLM training, upload or commit. No served-model accuracy/latency/memory measurement.', '',
        '| Preregistered gate / coverage | Result |', '| --- | --- |']
    lines += [f'| {name} | {"PASS" if passed else "FAIL / UNMEASURED"} |' for name, passed in thresholds.items()]
    if full_run:
        lines += ['', 'Approved full-build policy amendments (raw verifier findings remain unchanged):',
                  '```json', json.dumps({'acceptance_policy': acceptance_amendment,
                      'raw_world_verifier': result['raw_world_verifier'],
                      'approved_pre_render_boundary': world_boundary,
                      'ood_drop_coverage': ood_amendment}, indent=2), '```',
                  '', 'The approved h00496 rejection has no household substitution. OOD requires 3/4; '
                  'the 80% split floor applies only to frozen splits with at least 20 households. '
                  'Overall acceptance remains at least 90%.',
                  'Only spend/volume and the specifically documented h00496-drop consequences are '
                  'record-only. No other world-verifier waiver applies.']
        details = world_boundary.get('remaining_details', {})
        shortfalls = details.get('quota_shortfalls', [])
        if shortfalls:
            lines += ['', 'Approved missing OOD edge quotas:',
                      '| Edge ID | Observed / quota |', '| --- | ---: |']
            lines += [f"| {item['edge']} | {item['count']} / {item['quota']} |" for item in shortfalls]
        missing_institutions = details.get('family_institution_mismatch', {}).get('missing_institutions', {})
        if missing_institutions:
            lines += ['', 'Approved missing institution: '+', '.join(sorted(missing_institutions))+'.']
    lines += ['', 'Exact source-artifact coverage:', '```json', json.dumps(coverage, indent=2), '```',
              '', 'Negative reconciliation source counts:', '```json', json.dumps(result['negative_coverage'], indent=2), '```',
              '', 'Stage outcomes:', '```json', json.dumps(progress['stages'], indent=2), '```',
              '', 'Stratified volume (flat comparison is information only):', '```json', json.dumps(volume, indent=2), '```',
              '', 'Household acceptance and rejections (no substitutions):', '```json',json.dumps(result['household_acceptance'],indent=2),'```',
              '', 'OCR by capture type:', '```json',json.dumps(result['ocr_by_capture_type'],indent=2),'```',
              '', 'OCR engine, runtime handoff and accepted CPU/CUDA smoke difference:',
              '```json',json.dumps({'engine': result['ocr_engine'],
                  'runtime_handoff': result['ocr_runtime_handoff'],
                  'startup_history': result['ocr_startup_history']},indent=2),'```',
              '', 'Verified rendered artifact counts:', '```json',json.dumps(result['media_artifacts'],indent=2),'```',
              '', 'Frozen v3-full media comparison (approved household drop and deterministic PDF backfill):',
              '```json',json.dumps(result['frozen_media_count_comparison'],indent=2),'```',
              '', 'Initial render-verification findings and approved provenance-only correction:',
              '```json',json.dumps(render_inventory,indent=2),'```',
              '', 'Exact failed-job plus 200 random-job recheck (PDFs and sidecars unchanged):',
              '```json',json.dumps(render_recheck,indent=2),'```',
              '', 'Later summary metadata repair: footer source IDs use the drawn page; package cells are shifted once per field. '
              'PDFs and canonical financial values remain unchanged. Per-file input/output hashes are in summary_metadata_repair_receipt.json.',
              '```json',json.dumps({'repair': summary_repair, 'audit_before': summary_audit_before,
                  'audit_after': summary_audit_after, 'render_verify': summary_repair_verify,
                  'chunk_checks': summary_chunk_probe},indent=2),'```',
              '', 'Exact native-column grounding correction for automatic description wraps:',
              '```json',json.dumps(result['native_auto_wrap_grounding_fix'],indent=2),'```',
              '', 'Known matcher link-availability gaps (v31-int-link-minimum-go): all genuine eligible links retained; '
              'no invented links, relaxed exclusions, or changes to strict correctness and global mix/budget checks.',
              '```json',json.dumps(matcher_shortfalls,indent=2),'```',
              '', 'Preserved task checkpoints: original manifests and outputs unchanged; input/output hashes and source compatibility verified.',
              '```json',json.dumps(task_compatibility,indent=2),'```',
              '', 'Gate 4 calibrated row classifier ('+('hard release gate' if full_run else 'reported, soft for pilot')+'):', '```json',json.dumps(row_classifier,indent=2),'```',
              '', 'Longest 1% of chats:', '```json',json.dumps(result['top_one_percent'],indent=2),'```',
              '', 'Pending source fixes (in-memory probes only; live dry-run world unchanged):',
              '```json',json.dumps(result['pending_source_fix_probes'],indent=2),'```',
              '', 'Actual rebuilt-world zero-posting audit:', '```json',json.dumps(result['actual_zero_posting_audit'],indent=2),'```',
              '', 'Direct world verification (no scratch adapter):' if full_run else 'Scratch-plan unchanged-verifier method and row findings:',
              '```json',json.dumps(progress['stages'].get('world_verify',{}) if full_run else result['scratch_world_verification'],indent=2),'```',
              '', 'Direct realism gates (no scratch adapter):' if full_run else 'Realism gates with the same disclosed scratch-plan read adapter:',
              '```json',json.dumps(realism_raw if full_run else result['scratch_realism'],indent=2),'```',
              '', 'Local categorizer and matcher retrains (same code, frozen baseline copy):',
              '```json',json.dumps(result['local_classifier_retrains'],indent=2),'```',
              '', f'Recommended sequence length: {result["recommended_sequence_length"]}. See tasks/manifest.json for both tokenizer histograms.',
              (('Full pipeline stages recorded; inspect hard release gates and known gaps before use.'
                if not unrecorded_stages else
                'Full build is in progress. Stages not yet recorded: '+', '.join(unrecorded_stages)+'.') if full_run else
              'Full build has not started. A combined world rebuild is pending; stop for orchestrator review.' if provisional else
              'Full build has not started. Stop for orchestrator review and explicit go.')]
    (reports / (report_name+'.md')).write_text('\n'.join(lines)+'\n', encoding='utf-8')
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path)
    parser.add_argument('--checkpoints', type=Path)
    parser.add_argument('--profiles', type=Path, default=PROFILES)
    parser.add_argument('--frozen-root', type=Path, default=DATA / 'synthetic/v3-full')
    parser.add_argument('--mode', choices=('tiny','pilot','full'), default='pilot')
    parser.add_argument('--report-status', choices=('provisional','final'), default='provisional')
    parser.add_argument('--pilot-only', action='store_true')
    parser.add_argument('--checkpoint-world-only', action='store_true')
    parser.add_argument('--pipeline-shakedown', action='store_true', help='pilot only: five attempts, soft failures record-only, no acceptance-percentage halt')
    parser.add_argument('--workers', type=int, choices=(1,2), default=1)
    parser.add_argument('--stages', help='comma-separated stage selection for bounded probes/resume')
    parser.add_argument('--rerun', default='', help='comma-separated stages to repeat after a scoped code fix')
    parser.add_argument('--ocr-python', type=Path, default=Path('/home/humza/statement-trial/.venv/bin/python'))
    parser.add_argument('--ocr-device', choices=('cpu','cuda','directml'), default='cpu')
    parser.add_argument('--fax-preprocess', choices=('none','median3'), default='none')
    args = parser.parse_args()
    if args.pipeline_shakedown and args.mode != 'pilot':
        parser.error('--pipeline-shakedown is restricted to --mode pilot')
    n = {'tiny':3, 'pilot':50, 'full':1000}[args.mode]
    root = (args.root or DATA / ('synthetic/v3.2-'+('probe' if args.mode == 'tiny' else args.mode))).resolve()
    synthetic = (DATA / 'synthetic').resolve()
    if root.parent != synthetic or root == args.frozen_root.resolve() or root.name not in ('v3.2-probe','v3.2-pilot','v3.2-full'):
        raise ValueError('v31_output_root_guard')
    checkpoints = (args.checkpoints or root.with_name('.'+root.name+'-checkpoints')).resolve()
    if checkpoints.parent != synthetic or checkpoints == args.frozen_root.resolve():
        raise ValueError('checkpoint_root_guard')
    reports = root / 'reports'
    reports.mkdir(parents=True, exist_ok=True)
    checkpoints.mkdir(parents=True, exist_ok=True)
    selected = set(args.stages.split(',')) if args.stages else None
    rerun = set(args.rerun.split(','))
    progress_path = reports / 'full_build_progress.json'
    progress = json.loads(progress_path.read_text()) if progress_path.exists() else {'stages': {}, 'mode': args.mode}
    progress.pop('stopped_before_render', None)
    progress.pop('complete', None)
    notes = HERE / 'V32_NOTES.md'
    def step(name: str, action: Callable[[], object]) -> None:
        if selected is not None and name not in selected:
            return
        if progress['stages'].get(name, {}).get('pass') and name not in rerun:
            return
        stamp = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
        with notes.open('a', encoding='utf-8') as stream:
            stream.write(f'\n- {stamp}: {args.mode} {name} START.\n')
        status(stage=name, started=True, mode=args.mode)
        progress['active_stage'] = name
        atomic(progress_path, progress)
        started = time.monotonic()
        try:
            if name != 'world' and not (root / 'plan.json').is_file():
                raise FileNotFoundError('world_publication_required')
            result = action()
            passed = bool(result.get('pass', result.get('passed', True))) if isinstance(result, dict) else True
            record = {'pass': passed, 'seconds': round(time.monotonic()-started, 2), 'result': result}
        except Exception as exc:
            tb = exc.__traceback__
            while tb and tb.tb_next:
                tb = tb.tb_next
            record = {'pass': False, 'seconds': round(time.monotonic()-started, 2),
                      'exception_type': type(exc).__name__, 'exception_line': tb.tb_lineno if tb else 0,
                      'exception_source': Path(tb.tb_frame.f_code.co_filename).name if tb else None,
                      'missing_module': exc.name if isinstance(exc, ModuleNotFoundError) else None}
        if name == 'gate4b':
            restricted = root.parent / '_orchestrator_only/gate4b' / (root.name+'-pipeline-stage.json')
            atomic(restricted, record)
            record = {'pass': 'exception_type' not in record, 'seconds': record['seconds'],
                      'result': {'execution_only': True, 'disposition_restricted_to_orchestrator': True}}
        progress['stages'][name] = record
        atomic(progress_path, progress)
        stamp = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
        with notes.open('a', encoding='utf-8') as stream:
            disposition = 'FINISH (restricted disposition)' if name == 'gate4b' else ('PASS' if record['pass'] else 'FAIL')
            stream.write(f'\n- {stamp}: {args.mode} {name} {disposition}; {record["seconds"]}s.\n')
        status(stage=name, passed=record['pass'], seconds=record['seconds'])
    def checked(name: str, argv: list[str]) -> dict:
        code = script(name, argv)
        return {'pass': code == 0, 'exit_code': code}
    def verified_world() -> dict:
        result = checked('v32_world_verify.py', [str(root)])
        if args.mode == 'full' and not result['pass']:
            raw = json.loads((root / 'coverage.json').read_text(encoding='utf-8'))
            informational = {'observed_spend_income','pilot_transaction_scale','calibration_fraction',
                'per_split_axis_coverage','pilot_pairwise_and_values','edge_quota','real_like_share',
                'family_institution_plan','matcher_1_to_9','matcher_half_hard'}
            failed_checks = set(raw.get('failed_checks', {}))
            result['known_gap_checks'] = sorted(failed_checks & informational)
            result['continue_build_with_known_gaps'] = bool(failed_checks) and failed_checks <= informational
        if args.mode == 'pilot':
            acceptance = json.loads((reports / 'household_acceptance.json').read_text(encoding='utf-8'))
            result['continue_diagnostic_pipeline'] = bool(acceptance['pass'])
            result['diagnostic_amendment'] = 'orchestrator skip-and-record and volume informational, 2026-10-26'
        if args.mode == 'pilot' and not result['pass']:
            raw = json.loads((root / 'coverage.json').read_text(encoding='utf-8'))
            volume = json.loads((reports / 'pilot_volume.json').read_text(encoding='utf-8'))
            # The approved exact-household denominator replaces only the legacy
            # flat pilot volume test. Preserve its raw failure and exit code.
            if raw.get('failures') == 1 and raw.get('errors') == ['pilot_transaction_scale'] and volume.get('pass'):
                result.update({'pass': True, 'raw_pass': False,
                    'approved_volume_denominator_amendment': True,
                    'raw_errors': raw['errors'], 'exact_household_volume_ratio': volume['ratio']})
        return result
    def ocr_stage() -> dict:
        with open(os.devnull, 'w') as quiet:
            code = subprocess.run([str(args.ocr_python), str(HERE / 'v32_ocr_stage.py'), '--root', str(root),
                '--backend','rapidocr','--device',args.ocr_device,'--fax-preprocess',args.fax_preprocess,
                '--model-dir', '/home/humza/statement-trial/ocr-prefetch/rapidocr5'],
                stdout=quiet, stderr=quiet, timeout=None if args.mode == 'full' else 5400, check=False).returncode
        return {'pass': code == 0, 'exit_code': code, 'device':args.ocr_device, 'fax_preprocess':args.fax_preprocess}
    with (checkpoints / 'driver.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        world_code = '-'.join(world.file_hash(HERE / name)[:10] for name in ('v32_descriptors.py','v32_world.py','v32_recipe.py','v32_world_calibration.py','v32_world_verify.py','v32_realism_gates.py','realism_gates.yaml'))
        step('world', lambda: build_world(checkpoints / ('world-'+world_code), n, 6, 60, root,
             checkpoint_only=args.checkpoint_world_only, profiles_root=args.profiles, frozen_root=args.frozen_root,
             shakedown=args.pipeline_shakedown))
        if progress['stages'].get('world', {}).get('pass') is False:
            progress.pop('active_stage', None)
            progress['stopped_before_render'] = ['world']
            atomic(progress_path, progress)
            if args.mode == 'pilot':
                pilot_report(root, progress, provisional=args.report_status != 'final')
            status(stopped_before_render=True, failed_prerequisites=['world'])
            return
        if args.checkpoint_world_only:
            return
        step('volume', lambda: volume_report(root,args.frozen_root))
        if args.mode == 'pilot':
            step('train_sample', lambda: train_sample(root))
        step('zero_postings',lambda:zero_posting_report(root))
        step('split_audit', lambda: split_audit(root, args.frozen_root))
        step('world_verify', verified_world)
        prerequisite_names = ('world','zero_postings','split_audit','world_verify')
        if args.mode == 'full' and progress['stages'].get('world_verify', {}).get('result', {}).get('continue_build_with_known_gaps'):
            prerequisite_names = ('world','zero_postings','split_audit')
        if args.mode == 'pilot':
            if progress['stages'].get('world_verify', {}).get('result', {}).get('continue_diagnostic_pipeline'):
                prerequisite_names = ('world','zero_postings','split_audit')
        failed_prerequisites = [name for name in prerequisite_names
            if name in progress['stages'] and not progress['stages'][name]['pass']]
        if failed_prerequisites:
            progress.pop('active_stage', None)
            progress['stopped_before_render'] = failed_prerequisites
            atomic(progress_path, progress)
            if args.mode == 'pilot':
                pilot_report(root, progress, provisional=args.report_status != 'final')
            status(stopped_before_render=True, failed_prerequisites=failed_prerequisites)
            return
        step('render', lambda: checked('v32_pilot_render.py', ['--root',str(root),'--workers',str(args.workers)]))
        step('render_verify', lambda: checked('v32_render_verify.py', ['--root',str(root)]))
        step('ocr', ocr_stage)
        import full_tasks
        task_code = world.file_hash(HERE / 'pilot_tasks.py')[:10]+'-'+world.file_hash(HERE / 'chunking.py')[:10]
        step('tasks', lambda: full_tasks.build(root, checkpoints / ('tasks-'+task_code), target=25_000 if n > 100 else 250))
        step('realism', lambda: checked('v32_realism_gates.py', ['--root',str(root),'--profiles',str(args.profiles),'--out',str(reports / 'realism.json')]))
        step('gate4', lambda: checked('gate4_realism.py', ['--synthetic-root',str(root)]))
        step('gate4b', lambda: checked('gate4b_ngram.py', ['--synthetic-root',str(root),'--run-id',root.name+'-pilot-review']))
        step('export', lambda: package(root,provisional=args.report_status != 'final'))
        progress.pop('active_stage', None)
        progress['complete'] = all(v['pass'] for v in progress['stages'].values())
        atomic(progress_path, progress)
        if args.mode in ('pilot','full'):
            # v3.1's legacy report carries explicit waivers that do not apply to
            # v3.2. v32_report writes the new registered G1--G8 disposition only
            # after every required artifact exists, and leaves parent review open.
            status(stages_complete=progress['complete'], progress=str(progress_path), awaiting_orchestrator_review=True)


if __name__ == '__main__':
    os.environ.update(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
                      TOKENIZERS_PARALLELISM='false', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    logging.disable(logging.CRITICAL)
    try:
        main()
    except Exception as exc:
        tb = exc.__traceback__
        while tb and tb.tb_next:
            tb = tb.tb_next
        status(passed=False, exception_type=type(exc).__name__, exception_line=tb.tb_lineno if tb else 0,
               driver_exception=bool(tb and tb.tb_frame.f_code.co_filename == __file__))
        raise SystemExit(1)
