"""rc1 one-shot holdout score (plan D7, D8). Aggregates only; refuses a second run.

  python experiments/release/holdout_score_rc1.py [--lab-root DIR]

Requires gold-freeze.json (holdout_freeze.py, written only at 100% reviewed). Verifies the frozen queue / sidecar /
pack-manifest hashes and every model manifest + artifact sha256, then scores
  household-cat-rc1 and household-cat-rc1-full  (coverage = silent share; precision on silent rows; a gold `unsure`
  row can never be correct, so a silent prediction on it is a wrong filing), and
  the matcher rule in both declared variants (matcher_rule.py: tiebreak, abstain), with
  precision / recall relative to the pack's candidate generator (gold `yes` pairs the generator did not propose are
  outside recall by definition).
Statistics: Clopper-Pearson 95% plus a 1000-draw cluster bootstrap by statement and by mk2 (predictions are fixed,
clusters resampled); the lowest lower bound is reported as the gate bound. Writes only aggregates to
private/lab/holdout/rc1/score.json and a `score.started` marker; a second run is refused. Never prints row values;
any failure prints only the exception class and a fixed message.

Model interface (train_rc1.py manifests): <lab>/models/rc1/<name>/manifest.json has `artifact` = {file: {sha256, bytes}}
and `code_sha256`; the household artifacts are pickles of household_cat.HouseholdCat (`predict(rows)` -> dicts with `label`),
the matcher artifact is params.json for matcher_rule.py. Both matcher variants (tiebreak, abstain) are scored over the legs
of link-queue.csv (a_/b_ id, account, amount, date), with pairs keyed as in the pack ('|'.join(sorted ids)).
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import pickle
import random
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for extra in (REPO / 'src', HERE, REPO / 'experiments' / 'v5'):
    sys.path.insert(0, str(extra))

import household_cat  # noqa: E402,F401  (pickle needs the module)
import matcher_rule  # noqa: E402
from holdout_freeze import FREEZE, LABELS, MODEL_DIRS, MODELS, default_lab_root, read_csv, sha_file  # noqa: E402

DRAWS = 1000
SEED = 20261103
HOUSEHOLD = {'household': 'household-cat-rc1', 'household-full': 'household-cat-rc1-full'}


def cp_interval(k: int, n: int, alpha: float = 0.05) -> list[float | None]:
    """Exact Clopper-Pearson interval."""
    if n == 0:
        return [None, None]
    from scipy.stats import beta
    low = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k, n - k + 1))
    high = 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))
    return [low, high]


def bootstrap(clusters: dict[str, list[tuple[int, int]]], seed: int) -> list[float | None]:
    """Percentile 95% interval of num/den with whole clusters resampled. Items are (num, den) pairs."""
    keys = sorted(clusters)
    totals = {k: (sum(a for a, _ in clusters[k]), sum(b for _, b in clusters[k])) for k in keys}
    rng = random.Random(seed)
    draws = []
    for _ in range(DRAWS):
        num = den = 0
        for _ in keys:
            a, b = totals[rng.choice(keys)]
            num += a
            den += b
        if den:
            draws.append(num / den)
    if not draws:
        return [None, None]
    draws.sort()
    return [draws[int(0.025 * (len(draws) - 1))], draws[int(0.975 * (len(draws) - 1))]]


def interval_block(k: int, n: int, by: dict[str, dict[str, list[tuple[int, int]]]], seed: int) -> dict:
    cp = cp_interval(k, n)
    boots = {name: bootstrap(clusters, seed + i) for i, (name, clusters) in enumerate(sorted(by.items()))}
    lows = [cp[0], *(b[0] for b in boots.values())]
    highs = [cp[1], *(b[1] for b in boots.values())]
    lows = [x for x in lows if x is not None]
    highs = [x for x in highs if x is not None]
    return {'k': k, 'n': n, 'value': k / n if n else None, 'cp95': cp,
            'bootstrap95': boots, 'lowest_lower': min(lows) if lows else None,
            'highest_upper': max(highs) if highs else None}


def verify_artifact(model_dir: Path, frozen_manifest_sha: str) -> tuple[dict, Path]:
    manifest_path = model_dir / 'manifest.json'
    if sha_file(manifest_path) != frozen_manifest_sha:
        raise ValueError('manifest_changed')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    files = manifest.get('artifact')
    if not isinstance(files, dict) or len(files) != 1:
        raise ValueError('manifest_fields')
    (name, info), = files.items()
    artifact = (model_dir / name).resolve()
    if artifact.parent != model_dir.resolve() or sha_file(artifact) != info.get('sha256'):
        raise ValueError('artifact_hash')
    for rel, expected in (manifest.get('code_sha256') or {}).items():
        if rel.endswith(('household_cat.py', 'matcher_rule.py')) and sha_file(REPO / rel) != expected:
            raise ValueError('code_changed')
    return manifest, artifact


def predict_labels(model: object, rows: list[dict]) -> list[str | None]:
    raw = model.predict([{'raw_description': r['raw_description'], 'mk2': r['mk2']} for r in rows])
    if len(raw) != len(rows):
        raise ValueError('prediction_count')
    return [p['label'] or None for p in raw]


def score_household(preds: list[str | None], rows: list[dict]) -> dict:
    by: dict[str, dict[str, dict[str, list[tuple[int, int]]]]] = {
        'precision': {'statement': defaultdict(list), 'mk2': defaultdict(list)},
        'coverage': {'statement': defaultdict(list), 'mk2': defaultdict(list)},
        'precision_individual': {'statement': defaultdict(list), 'mk2': defaultdict(list)}}
    silent = correct = ind_silent = ind_correct = 0
    for pred, row in zip(preds, rows):
        s = pred is not None
        ok = s and pred == row['gold'] and row['gold'] != 'unsure'
        silent += s
        correct += ok
        for axis, key in (('statement', row['statement_id']), ('mk2', row['mk2'])):
            by['precision'][axis][key].append((int(ok), int(s)))
            by['coverage'][axis][key].append((int(s), 1))
        if row['labelled_as'] == 'individual':
            ind_silent += s
            ind_correct += ok
            for axis, key in (('statement', row['statement_id']), ('mk2', row['mk2'])):
                by['precision_individual'][axis][key].append((int(ok), int(s)))
    n = len(rows)
    return {
        'rows': n, 'silent': silent, 'wrong_silent': silent - correct,
        'unsure_gold_rows': sum(r['gold'] == 'unsure' for r in rows),
        'precision': interval_block(correct, silent, by['precision'], SEED),
        'coverage': interval_block(silent, n, by['coverage'], SEED + 10),
        'precision_labelled_individual': interval_block(ind_correct, ind_silent, by['precision_individual'], SEED + 20),
        'rows_labelled_individual': sum(r['labelled_as'] == 'individual' for r in rows)}


def link_legs(links: list[dict]) -> list[dict]:
    legs = {}
    for r in links:
        for side in ('a', 'b'):
            legs[r[f'{side}_txn_id']] = {'id': r[f'{side}_txn_id'], 'account': r[f'{side}_account'], 'amount': r[f'{side}_amount'], 'date': r[f'{side}_date']}
    return [legs[k] for k in sorted(legs)]


def score_matcher(links: list[dict], side: list[dict], mk2_of: dict[str, str], variant: str, max_lag: int) -> dict:
    labels = {r['pair_id']: r['label'] for r in links}
    if set(labels) != {c['pair_id'] for c in side}:
        raise ValueError('pair_sets')
    predicted = {'|'.join(p) for p in matcher_rule.match(link_legs(links), variant, max_lag)}
    if not predicted <= set(labels):
        raise ValueError('pair_sets')
    gold = {p for p, label in labels.items() if label == 'yes'}
    tp = len(predicted & gold)
    by_p: dict[str, dict[str, list[tuple[int, int]]]] = {'statement': defaultdict(list), 'mk2': defaultdict(list)}
    by_r: dict[str, dict[str, list[tuple[int, int]]]] = {'statement': defaultdict(list), 'mk2': defaultdict(list)}
    for c in side:
        p, g = c['pair_id'] in predicted, c['pair_id'] in gold
        for axis, key in (('statement', c['statement_a']), ('mk2', mk2_of[c['txn_a']])):
            by_p[axis][key].append((int(p and g), int(p)))
            by_r[axis][key].append((int(p and g), int(g)))
    return {'variant': variant, 'candidates': len(side), 'predicted': len(predicted), 'gold_yes': len(gold), 'tp': tp,
            'fp': len(predicted - gold), 'fn': len(gold - predicted),
            'label_counts': {k: sum(v == k for v in labels.values()) for k in ('yes', 'no', 'unsure')},
            'predicted_labelled_unsure': sum(labels[p] == 'unsure' for p in predicted),
            'precision': interval_block(tp, len(predicted), by_p, SEED + 30),
            'recall_relative_to_generator': interval_block(tp, len(gold), by_r, SEED + 40)}


def run(lab: Path) -> None:
    pack = lab / 'holdout' / 'rc1'
    marker, out = pack / 'score.started', pack / 'score.json'
    if marker.exists() or out.exists():
        raise FileExistsError('already_scored')
    freeze_path = pack / FREEZE
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    if freeze.get('schema') != 'holdout-gold-freeze-rc1' or freeze['reviewed_share'] != {'category': 1.0, 'link': 1.0}:
        raise ValueError('freeze_incomplete')
    for name, expected in freeze['sha256'].items():
        if sha_file(pack / name) != expected:
            raise ValueError('gold_changed')
    manifests = {}
    artifacts = {}
    for name in MODELS:
        manifests[name], artifacts[name] = verify_artifact(lab / 'models' / 'rc1' / MODEL_DIRS[name], freeze['model_manifest_sha256'][name])

    rows = [{'txn_id': r['txn_id'], 'statement_id': r['statement_id'], 'mk2': r['mk2'], 'raw_description': r['raw_description'],
             'gold': r['corrected_category'], 'labelled_as': r['labelled_as']} for r in read_csv(pack / 'category-queue.csv')]
    if any(r['gold'] not in LABELS for r in rows):
        raise ValueError('gold_labels')
    results: dict[str, dict] = {}
    for key, display in HOUSEHOLD.items():
        with artifacts[key].open('rb') as stream:
            model = pickle.load(stream)  # noqa: S301 - user-built artifact, sha256 verified above
        if type(model).__name__ != 'HouseholdCat':
            raise ValueError('artifact_type')
        results[display] = score_household(predict_labels(model, rows), rows)
    side = [json.loads(line) for line in (pack / 'link-candidates.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    params = manifests['matcher'].get('params') or {}
    max_lag = int(params.get('max_lag_days', -1))
    if max_lag != 5 or set(params.get('variants', ())) != set(matcher_rule.VARIANTS):
        raise ValueError('matcher_params')
    links = read_csv(pack / 'link-queue.csv')
    for variant in matcher_rule.VARIANTS:
        results[f'matcher-rc1-{variant}'] = score_matcher(links, side, {r['txn_id']: r['mk2'] for r in rows}, variant, max_lag)

    precision_low = {k: v['precision']['lowest_lower'] for k, v in results.items() if k in HOUSEHOLD.values()}
    report = {
        'schema': 'holdout-score-rc1', 'scored_utc': datetime.now(timezone.utc).isoformat(),
        'inputs': {'freeze_sha256': sha_file(freeze_path), 'gold_sha256': freeze['sha256'],
                   'artifact_sha256': {n: sha_file(artifacts[n]) for n in MODELS},
                   'model_manifest_sha256': freeze['model_manifest_sha256'],
                   'score_script_sha256': sha_file(Path(__file__).resolve())},
        'statistics': {'interval': 'Clopper-Pearson 95% + cluster bootstrap by statement and mk2',
                       'draws': DRAWS, 'seed': SEED, 'gate_bound': 'lowest lower bound across the three intervals',
                       'unsure': 'gold unsure is never correct; a silent prediction on it is a wrong filing'},
        'results': results,
        'bars': {'falsified_if_silent_precision_lowest_bound_below_0.90': {
                     k: (v is not None and v < 0.90) for k, v in precision_low.items()},
                 'household_bar_precision_ge_0.95_lowbound_ge_0.93_coverage_ge_0.70': {
                     k: bool(results[k]['precision']['value'] is not None and results[k]['precision']['value'] >= 0.95
                             and (results[k]['precision']['lowest_lower'] or 0) >= 0.93
                             and (results[k]['coverage']['value'] or 0) >= 0.70) for k in HOUSEHOLD.values()}}}
    descriptor = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)  # second run refused from here on
    os.close(descriptor)
    data = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode('utf-8')
    temp = out.with_name('score.json.tmp')
    with temp.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, out)
    print(json.dumps(report['results'], sort_keys=True))
    print(json.dumps({'score_sha256': sha_file(out)}))


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--lab-root', type=Path)
        args = parser.parse_args()
        run(args.lab_root if args.lab_root is not None else default_lab_root())
        return 0
    except SystemExit:
        raise
    except BaseException as error:  # noqa: BLE001 - never print row values or tracebacks
        print(f'{type(error).__name__}: holdout score failed (details suppressed)')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
