"""Shared public-only baseline I/O; outputs must stay outside frozen sets."""
import argparse
import hashlib
import json
from decimal import Decimal
from pathlib import Path

DATA = Path('F:/projects/finance-models-data')

def guard(path):
    p = Path(path).resolve()
    parts = [x.lower() for x in p.parts]
    if any(x.startswith('etest') for x in parts) or ('edev-v1' in parts and 'calib' in parts) or 'private' in parts or 'etest-src' in parts or str(p).lower().startswith('c:\\users\\humza\\documents\\statements') or ('public_ledgers' in parts or 'v7' in parts or any(x.startswith('fresh') for x in parts)):
        raise ValueError('Protected path')
    return p

def parser():
    p = argparse.ArgumentParser()
    p.add_argument('--set', type=Path, default=DATA/'opencat/edev-v0/select')
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--max-episodes', type=int)
    p.add_argument('--resume', action='store_true')
    return p

def load(args, system):
    from experiments.opencat.eval.manifest import verify
    folder = guard(args.set)
    verify(folder)
    out = guard(args.out)
    if out.is_relative_to(folder):
        raise ValueError('Output inside frozen set')
    rows = [json.loads(x) for x in (folder/'episodes.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
    if args.max_episodes is not None:
        if args.max_episodes < 1: raise ValueError('Positive limit required')
        rows = rows[:args.max_episodes]
    from experiments.opencat.prompt_version import receipt
    contract = receipt()
    contract_path = out.with_suffix('.prompt.json')
    if out.exists() and (not contract_path.exists() or json.loads(contract_path.read_text()) != contract):
        raise ValueError('Resume prompt version mismatch')
    done = set()
    if out.exists():
        if not args.resume: raise FileExistsError(out)
        for line in out.read_text(encoding='utf-8').splitlines():
            r = json.loads(line)
            if r['system'] != system or r['episode_id'] in done: raise ValueError('Invalid resume')
            done.add(r['episode_id'])
    out.parent.mkdir(parents=True, exist_ok=True)
    contract_path.write_text(json.dumps(contract, indent=2), encoding='utf-8')
    return rows, done

def emit(f, ep, system, scores, probability):
    f.write(json.dumps(dict(episode_id=ep['episode_id'], system=system, scores=scores, p_correct=probability), allow_nan=False)+'\n')
    f.flush()

def query(ep):
    amount = ep.get('amount', 'unknown')
    from experiments.opencat.prompt_version import direction as signed_direction
    direction = signed_direction(amount) if amount != 'unknown' else 'unknown'
    text = f"Descriptor: {ep.get('text', 'unavailable')}\nAmount: {amount}\nDirection: {direction}\nDate: {ep.get('date', 'unknown')}"
    if ep['k']:
        examples = []
        for e in ep['examples']:
            fields = {k:v for k,v in e.items() if k in ('text','amount','date','label','gold_cat_id','direction')}
            if 'direction' in fields: fields['direction'] = signed_direction(e['amount'])
            examples.append(json.dumps(fields, ensure_ascii=False))
        text += '\nConfirmed in-ledger examples:\n' + '\n'.join(examples)
    return text

def metadata(args, info):
    from experiments.opencat.prompt_version import receipt
    info.update(receipt())
    info['set_manifest_sha256'] = hashlib.sha256((guard(args.set)/'manifest.json').read_bytes()).hexdigest()
    info['runner_sha256'] = hashlib.sha256(Path(__file__).with_name(info.pop('runner')).read_bytes()).hexdigest()
    args.out.with_suffix('.metadata.json').write_text(json.dumps(info, indent=2)+'\n', encoding='utf-8')
