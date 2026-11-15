"""One-shot score of a frozen fresh set against the final models (or the interim rc2.1). Aggregates only; refuses a second run.

  python experiments/fresh/score.py --set fresh-1 --models final|rc2.1
  python experiments/fresh/score.py --models rc2.1 --dry-run-scope tune     (no set; verifies rc2.1, replays TUNE rows, writes nowhere under fresh/)

Requires gold-freeze.json (freeze.py, written only at 100% reviewed). Verifies the gold hashes, FINAL.json and every model file
(sha256 and size) against both FINAL.json and the freeze, then scores
  household-cat-rc2: silent coverage and precision (a gold `unsure` row is never correct, so a silent prediction on it is a
    wrong filing), overall and on the unseen-merchant slice (merchant key not in the model's lookup), with Clopper-Pearson 95%
    and a 1000-draw cluster bootstrap by statement and by mk2 (predictions fixed, clusters resampled);
  matcher-rc2: preselected pairs (rule-unique AND p >= 0.5): TP/FP and precision, recall relative to the pack's candidate
    generator, ranking vs tiebreak vs abstain on equal-lag tie groups.
business-cat-rc1 is verified by hash only: it needs per-client history and is scored by its own protocol.
--models rc2.1 verifies RC21.json (every file, the 9B GGUF, the replay inputs, the rc3 module blobs, the confirm-03 ticket) and scores the same two
blocks, plus the household categorizer under the H0 warm replay with the H3 reranker (experiments/fresh/rc21.py): top-1 incl. suggestions (base
without rerank vs with rerank, paired, cluster bootstrap CI90), asked-row top-1/top-3, burden per 100 rows and the parse-fallback count.
Writes score.json and a `score.started` marker, then SPENT. Never prints row values; failures print only the class name.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import pickle
import sys

from common import (FREEZE, LABELS, MARKER, MODEL_SETS, REGISTER, REPO, SCORE, SPENT, fail, model_code_hashes, model_files_snapshot,
                    models_dir_of, models_json_sha, pin_key, read_csv, tooling_hashes, require_pinned, roots, set_dir, sha_file, utc,
                    verify_models, write_atomic, write_once)
import rc21

for extra in ('experiments/rc2', 'experiments/v5', 'experiments/v6', 'experiments/statement-trial', 'experiments/release'):
    sys.path.insert(0, str(REPO / extra))

import holdout_score_rc1 as hs  # noqa: E402  (interval statistics and household scoring, shared with the rc1 holdout)
import matcher_m2 as mm  # noqa: E402
import matcher_rule as mr  # noqa: E402

SEED = 20261201
PRESELECT_P = 0.5


def load_model(models_dir: Path, name: str) -> object:
    with (models_dir / name / 'model.pkl').open('rb') as stream:
        return pickle.load(stream)  # noqa: S301 - user-built artifact, sha256 verified against FINAL.json and the freeze


def score_categorizer(models_dir: Path, rows: list[dict]) -> dict:
    model = load_model(models_dir, 'household-cat-rc2')
    if type(model).__name__ != 'HouseholdCat2':
        raise ValueError('artifact_type')
    if getattr(model, 'allow_pl', None) and getattr(model, 'places_fn', None) is None:
        raise ValueError('places_tier_without_places_fn')  # unseen keys would silently skip the places tier
    raw = model.predict([{'raw_description': r['raw_description'], 'mk2': r['mk2']} for r in rows])
    if len(raw) != len(rows):
        raise ValueError('prediction_count')
    preds = [p['label'] or None for p in raw]
    unseen = [i for i, p in enumerate(raw) if not p['seen']]
    out = {'all': hs.score_household(preds, rows),
           'unseen_merchant': hs.score_household([preds[i] for i in unseen], [rows[i] for i in unseen]),
           'unseen_share_of_rows': len(unseen) / len(rows) if rows else None}
    return out


def legs_from(links: list[dict], side: list[dict]) -> dict[str, dict]:
    legs: dict[str, dict] = {}
    for r, s in zip(links, side):
        if r['pair_id'] != s['pair_id']:
            raise ValueError('pair_order')
        for tag in ('a', 'b'):
            legs[r[f'{tag}_txn_id']] = {
                'id': r[f'{tag}_txn_id'], 'account': r[f'{tag}_account'], 'account_type': s[f'{tag}_account_type'],
                'amount': r[f'{tag}_amount'], 'currency': s[f'{tag}_currency'], 'raw_description': r[f'{tag}_description'],
                'date': r[f'{tag}_date'], 'posted_date': s[f'{tag}_posted_date'], 'txn_date': s[f'{tag}_txn_date']}
    return legs


def score_matcher(models_dir: Path, links: list[dict], side: list[dict]) -> dict:
    art = load_model(models_dir, 'matcher-rc2')
    labels = {r['pair_id']: r['label'] for r in links}
    statement_of = {s['pair_id']: s['statement_a'] for s in side}
    legs = legs_from(links, side)
    rows = list(legs.values())
    cands = mm.candidates(rows)
    mm.comp_features(cands)
    key = lambda c: '|'.join((c['a'], c['b']))
    if not {key(c) for c in cands} <= set(labels):
        raise ValueError('pair_sets')
    if cands:
        for c, p in zip(cands, mm.proba(art['model'], art['cols'], art['levels'], mm.feats(legs, cands))):
            c['p'] = p
    gold = {p for p, label in labels.items() if label == 'yes'}
    cset = {key(c) for c in cands}
    comp = mm.components(cands)
    ties = {comp[leg] for c in cands for leg, side_ in ((c['a'], 'a'), (c['b'], 'b'))
            if c[f'ismin_{side_}'] and c[f'atmin_{side_}'] >= 2}
    tie_of = {key(c): comp[c['a']] in ties for c in cands}
    unique = {key(c) for c in cands if not ((c['ismin_a'] and c['atmin_a'] >= 2) or (c['ismin_b'] and c['atmin_b'] >= 2))}
    pk = lambda pairs: {'|'.join(p) for p in pairs}
    tiebreak, abstain = pk(mr.match(rows, 'tiebreak')), pk(mr.match(rows, 'abstain'))
    ranking = {'|'.join(p) for p in mm.greedy(cands, lambda c: c['p'])}
    rule_unique = abstain & unique
    preselected = {key(c) for c in cands if key(c) in rule_unique and c['p'] >= PRESELECT_P}

    def block(pred: set, offset: int) -> dict:
        by_p: dict[str, dict[str, list]] = {'statement': defaultdict(list)}
        by_r: dict[str, dict[str, list]] = {'statement': defaultdict(list)}
        for pid in cset | gold:
            st = statement_of[pid]
            by_p['statement'][st].append((int(pid in pred and pid in gold), int(pid in pred)))
            by_r['statement'][st].append((int(pid in pred and pid in gold), int(pid in gold)))
        tp = len(pred & gold)
        return {'predicted': len(pred), 'tp': tp, 'fp': len(pred - gold), 'fn': len(gold - pred),
                'predicted_labelled_unsure': sum(labels[p] == 'unsure' for p in pred),
                'precision': hs.interval_block(tp, len(pred), by_p, SEED + offset),
                'recall_relative_to_generator': hs.interval_block(tp, len(gold), by_r, SEED + offset + 10)}

    gold_ties = {p for p in gold if tie_of.get(p)}
    cand_ties = {p for p, t in tie_of.items() if t}
    return {
        'candidates': len(side), 'rule_candidates': len(cands), 'gold_yes': len(gold),
        'label_counts': {k: sum(v == k for v in labels.values()) for k in ('yes', 'no', 'unsure')},
        'gold_yes_not_rule_candidates': len(gold - cset),
        'preselected': block(preselected, 100),
        'rule_unique': block(rule_unique, 120),
        'ranking_greedy': block(ranking, 140),
        'tiebreak': block(tiebreak, 160),
        'abstain': block(abstain, 180),
        'ties': {'tie_components': len(ties), 'candidates_in_ties': len(cand_ties), 'gold_in_ties': len(gold_ties),
                 'ranking_correct': len(ranking & gold_ties), 'tiebreak_correct': len(tiebreak & gold_ties),
                 'abstain_correct': len(abstain & gold_ties), 'show_all_tied_contains_gold': len(gold_ties & cand_ties)}}


def run(name: str, models: str = 'final', workers: int = 20) -> None:
    _data, _real, lab = roots()
    pack = set_dir(lab, name)
    models_dir = models_dir_of(lab, models)
    marker, out, spent = pack / MARKER, pack / SCORE, pack / SPENT
    if marker.exists() or out.exists() or spent.exists():
        raise FileExistsError('already_scored')
    freeze_path = pack / FREEZE
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    if freeze.get('schema') != 'fresh-gold-freeze-1' or freeze.get('set') != name \
            or freeze['reviewed_share'] != {'category': 1.0, 'link': 1.0}:
        raise ValueError('freeze_incomplete')
    for fname, expected in freeze['sha256'].items():
        if sha_file(pack / fname) != expected:
            raise ValueError('gold_changed')
    if freeze.get('models', 'final') != models:
        raise ValueError('models_mismatch')
    final = verify_models(lab, models)
    register = json.loads((pack / REGISTER).read_text(encoding='utf-8'))
    require_pinned(register, freeze[pin_key(models)], models)
    if freeze['tooling_sha256'] != tooling_hashes(models):
        raise ValueError('tooling_changed')
    if freeze['model_code_sha256'] != model_code_hashes(models):
        raise ValueError('model_code_changed')
    if models_json_sha(lab, models) != freeze[pin_key(models)] or model_files_snapshot(final) != freeze['model_files_sha256']:
        raise ValueError('models_changed')
    if models != 'final':
        rc21.assert_frozen(models_dir / 'h3-rerank')

    rows = [{'txn_id': r['txn_id'], 'statement_id': r['statement_id'], 'mk2': r['mk2'], 'raw_description': r['raw_description'],
             'gold': r['corrected_category'], 'labelled_as': r['labelled_as']} for r in read_csv(pack / 'category-queue.csv')]
    if any(r['gold'] not in LABELS for r in rows):
        raise ValueError('gold_labels')
    links = read_csv(pack / 'link-queue.csv')
    side = [json.loads(line) for line in (pack / 'link-candidates.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    if len(links) != len(side):
        raise ValueError('pair_sets')
    categorizer = score_categorizer(models_dir, rows)
    matcher = score_matcher(models_dir, links, side)
    household_h0 = rc21.score_fresh(lab, pack, register, workers) if models != 'final' else None  # long: before the marker, nothing is printed
    report = {
        'schema': 'fresh-score-1', 'set': name, 'scored_utc': utc(), pin_key(models): freeze[pin_key(models)],
        'inputs': {'freeze_sha256': sha_file(freeze_path), 'gold_sha256': freeze['sha256'],
                   'score_script_sha256': sha_file(Path(__file__).resolve())},
        'models_verified': sorted(final['models']), 'final_files_not_read_only': final['writable_files'],
        'model_code_sha256': freeze['model_code_sha256'], 'tooling_sha256': freeze['tooling_sha256'],
        'unseen_definition': 'unseen = merchant key (mk2) not in the household-cat-rc2 lookup/conflict keys, i.e. not among its '
                             'real train+dev fit rows (the model reports `seen` per row)',
        'statistics': {'interval': 'Clopper-Pearson 95% + cluster bootstrap (categorizer: statement and mk2; matcher: statement)',
                       'draws': hs.DRAWS, 'seeds': {'categorizer_intervals': hs.SEED, 'matcher_intervals': SEED}, 'gate_bound': 'lowest lower bound across the intervals',
                       'unsure': 'gold unsure is never correct; a silent prediction on it is a wrong filing'},
        'results': {'household-cat-rc2': categorizer, 'matcher-rc2': matcher}}
    if household_h0 is not None:
        report['models'] = models
        report['results']['household-rc2.1-h0-h3'] = household_h0
        report['household_h0_h3_semantics'] = {
            'replay': 'rc21.py docstring: one H0 warm replay over pool.jsonl (rc2 fit rows + the spent rc1 holdout) then the set; evaluated on the set only',
            'unsure': 'fresh rows with gold unsure are excluded from the replay and counted (the pool convention); the categorizer block above scores them as wrong if filed silently',
            'bootstrap': 'merchant (mk2) clusters, harness.SEED 20261114, 1000 draws, CI90 for paired deltas',
            'gates': 'plan section 7 verdicts are not applied; compare with the pre-registered fresh-1 expectations'}
    descriptor = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)  # second run refused from here on
    os.close(descriptor)
    write_atomic(out, (json.dumps(report, indent=2, sort_keys=True) + '\n').encode('utf-8'))
    write_once(spent, {'schema': 'fresh-spent-1', 'set': name, 'spent_utc': utc(), 'score_sha256': sha_file(out),
                       'rule': 'train-eligible only for a NEW release (rc3+); never for the frozen final'})
    shown = {k: ({'summary': v['summary'], 'warmup': v['warmup'], 'fresh_rows_replayed': v['fresh_rows_replayed'],
                  'fresh_rows_unsure_excluded': v['fresh_rows_unsure_excluded']} if k == 'household-rc2.1-h0-h3' else v)
             for k, v in report['results'].items()}
    print(json.dumps(shown, sort_keys=True))
    print(json.dumps({'score_sha256': sha_file(out)}))


def dry_run(workers: int) -> None:
    """rc2.1 on TUNE rows: verifies RC21.json, replays/reranks/reports with the fresh code path, compares with the stored tune artifacts.
    Writes only under private/lab/rc3/h3/rc21-dryrun/; no marker, no SPENT, nothing under private/lab/fresh/."""
    _data, _real, lab = roots()
    models_dir = models_dir_of(lab, 'rc2.1')
    verify_models(lab, 'rc2.1')
    rc21.assert_frozen(models_dir / 'h3-rerank')
    result = rc21.tune_dry_run(workers)
    print(json.dumps(result, sort_keys=True))
    if not result['pass']:
        raise ValueError('dry_run_mismatch')


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--set', dest='name')
        parser.add_argument('--models', required=True, choices=MODEL_SETS)
        parser.add_argument('--dry-run-scope', choices=['tune'])
        parser.add_argument('--workers', type=int, default=20)
        args = parser.parse_args()
        if args.dry_run_scope:
            if args.name or args.models != 'rc2.1':
                parser.error('--dry-run-scope tune takes --models rc2.1 and no --set')
            dry_run(args.workers)
            return 0
        if not args.name:
            parser.error('--set is required')
        run(args.name, args.models, args.workers)
        return 0
    except SystemExit:
        raise
    except BaseException as error:  # noqa: BLE001 - class name only
        return fail('fresh score', error)


if __name__ == '__main__':
    raise SystemExit(main())
