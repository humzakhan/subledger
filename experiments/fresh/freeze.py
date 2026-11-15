"""Freeze the reviewed gold of a fresh set (counts only on stdout).

  python experiments/fresh/freeze.py --set fresh-1 --models final|rc2.1

Reports the reviewed share (every category row, including `unsure`, and every link pair). Only at 100% reviewed, with unchanged
immutable columns (ids, descriptors, blank suggestions, constant confidence/reason) and valid labels, it writes gold-freeze.json
holding sha256 of both reviewed queues, the sidecar, the pack manifest, the register, FINAL.json (RC21.json for rc2.1), every model file
and the model code modules; the immutable columns must still match the pack, so labels are the only edits. The models
are verified against FINAL.json first, so a model changed after the freeze is detected by score.py. Refuses to overwrite a
freeze or to freeze a spent set. Failures print only the exception class.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from common import (CATEGORY_IMMUTABLE, FREEZE, LABELS, LINK_IMMUTABLE, LINK_LABELS, MODEL_SETS, REGISTER, SPENT, fail, immutable_hash,
                    model_files_snapshot, models_json_sha, pin_key, read_csv, require_pinned, tooling_hashes, roots, set_dir, sha_file,
                    utc, verify_models, write_once)


def review_state(pack: Path, manifest: dict) -> dict:
    cats = read_csv(pack / 'category-queue.csv')
    links = read_csv(pack / 'link-queue.csv')
    const = manifest['constants']
    bad = 0
    reviewed = 0
    unsure = 0
    modes: Counter = Counter()
    for row in cats:
        if row['category'] or row['confidence'] != const['confidence'] or row['review_reason'] != const['review_reason'] \
                or row['split'] != 'holdout':
            bad += 1  # suggestions appeared or constants changed
        if row['reviewed'].strip().casefold() == 'yes':
            reviewed += 1
            unsure += row['corrected_category'] == 'unsure'
            modes[row['labelled_as']] += 1
            if row['corrected_category'] not in LABELS or row['labelled_as'] not in ('group', 'individual'):
                bad += 1
        elif row['corrected_category'] or row['labelled_as']:
            bad += 1
    import hashlib
    ids = hashlib.sha256('\n'.join(sorted(r['txn_id'] for r in cats)).encode()).hexdigest()
    if ids != manifest['txn_ids_sha256']:
        bad += 1
    if immutable_hash(cats, CATEGORY_IMMUTABLE) != manifest['immutable_sha256']['category'] \
            or immutable_hash(links, LINK_IMMUTABLE) != manifest['immutable_sha256']['link']:
        bad += 1  # a reviewer changed a descriptor, id, amount, date or link leg
    link_done = sum(bool(r['label']) for r in links)
    bad += sum(bool(r['label']) and r['label'] not in LINK_LABELS for r in links)
    return {'category_rows': len(cats), 'category_reviewed': reviewed, 'category_unsure': unsure,
            'category_labelled_individual': modes['individual'], 'category_labelled_group': modes['group'],
            'link_pairs': len(links), 'link_reviewed': link_done, 'invalid_rows': bad,
            'link_label_counts': dict(Counter(r['label'] for r in links if r['label']))}


def freeze(name: str, models: str = 'final') -> int:
    _data, _real, lab = roots()
    pack = set_dir(lab, name)
    if (pack / SPENT).exists():
        raise FileExistsError('spent')
    manifest = json.loads((pack / 'pack-manifest.json').read_text(encoding='utf-8'))
    if manifest['register_sha256'] != sha_file(pack / REGISTER):
        raise ValueError('register_changed')
    register = json.loads((pack / REGISTER).read_text(encoding='utf-8'))
    require_pinned(register, models_json_sha(lab, models), models)
    state = review_state(pack, manifest)
    share = {'category': state['category_reviewed'] / state['category_rows'] if state['category_rows'] else 0.0,
             'link': state['link_reviewed'] / state['link_pairs'] if state['link_pairs'] else 1.0}
    print(json.dumps({**state, 'reviewed_share': share}, sort_keys=True))
    if state['invalid_rows'] or share['category'] < 1.0 or share['link'] < 1.0 or not state['category_rows']:
        print('Not frozen: review incomplete or invalid; no freeze written.')
        return 2
    final = verify_models(lab, models)
    value = {'schema': 'fresh-gold-freeze-1', 'set': name, 'frozen_utc': utc(),
             'sha256': {n: sha_file(pack / n) for n in ('category-queue.csv', 'link-queue.csv', 'link-candidates.jsonl',
                                                       'pack-manifest.json', REGISTER)},
             pin_key(models): models_json_sha(lab, models),
             'model_code_sha256': register['model_code_sha256'], 'tooling_sha256': tooling_hashes(models),
             'model_files_sha256': model_files_snapshot(final),
             **({} if models == 'final' else {'models': models}),
             'counts': state, 'reviewed_share': share, 'freeze_script_sha256': sha_file(Path(__file__).resolve())}
    write_once(pack / FREEZE, value)
    print('Frozen: ' + json.dumps({'freeze_sha256': sha_file(pack / FREEZE)}))
    return 0


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--set', required=True, dest='name')
        parser.add_argument('--models', required=True, choices=MODEL_SETS)
        args = parser.parse_args()
        return freeze(args.name, args.models)
    except SystemExit:
        raise
    except BaseException as error:  # noqa: BLE001 - class name only
        return fail('fresh freeze', error)


if __name__ == '__main__':
    raise SystemExit(main())
