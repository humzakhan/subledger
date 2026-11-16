"""CLI entry point. Private serialization retains allowlisted keys and numeric leaves."""
import argparse
import itertools
import json
import math
import sys
from pathlib import Path
from typing import Any
from . import bootstrap, gate, manifest, metrics, ticket


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding='utf-8') as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError('JSONL objects required')
    return rows


def load_episodes(path: Path) -> list[metrics.Episode]:
    rows = read_jsonl(path)
    seen = set()
    for e in rows:
        for key in ('episode_id', 'ledger_id', 'source', 'jurisdiction', 'taxonomy_id', 'vendor_key'):
            if not isinstance(e[key], str) or not e[key]:
                raise ValueError('Invalid episode string')
        ids = [c['cat_id'] for c in e['candidates']]
        if any(not isinstance(c.get(key), str) for c in e['candidates'] for key in ('label', 'description')):
            raise ValueError('Invalid candidate text')
        if (not ids or any(not isinstance(c, str) or not c for c in ids) or len(set(ids)) != len(ids)
                or e['gold_cat_id'] not in ids or e['episode_id'] in seen
                or e['taxonomy_kind'] not in {'canonical', 'native', 'renamed', 'unseen'}
                or type(e['k']) is not int or e['k'] < 0 or type(e['unseen_vendor']) is not bool
                or not isinstance(e['tags'], list) or any(not isinstance(t, str) for t in e['tags'])
                or (e['rename_of'] is not None and not isinstance(e['rename_of'], str))):
            raise ValueError('Invalid episode contract')
        seen.add(e['episode_id'])
    by_id = {e['episode_id']: e for e in rows}
    for e in rows:
        if e['rename_of'] is not None:
            twin = by_id.get(e['rename_of'])
            if (twin is None or twin['rename_of'] is not None or twin['ledger_id'] != e['ledger_id']
                    or twin['gold_cat_id'] != e['gold_cat_id'] or twin['taxonomy_id'] != e['taxonomy_id']):
                raise ValueError('Invalid rename pair')
    return rows


def load_predictions(paths: list[Path], episodes: list[metrics.Episode]) -> dict[str, dict[str, metrics.Prediction]]:
    by_id = {e['episode_id']: e for e in episodes}
    systems: dict[str, dict[str, metrics.Prediction]] = {}
    for path in paths:
        for p in read_jsonl(path):
            eid, system = p['episode_id'], p['system']
            if eid not in by_id or not isinstance(system, str) or not system:
                raise ValueError('Unknown episode or invalid system')
            scores = p['scores']
            candidates = {c['cat_id'] for c in by_id[eid]['candidates']}
            probability = p['p_correct']
            if (not isinstance(scores, dict) or set(scores) != candidates
                    or any(type(v) not in (int, float) or not math.isfinite(v) for v in scores.values())
                    or (probability is not None and (type(probability) not in (int, float)
                        or not math.isfinite(probability) or not 0 <= probability <= 1))):
                raise ValueError('Invalid prediction contract')
            target = systems.setdefault(system, {})
            if eid in target:
                raise ValueError('Duplicate system prediction')
            target[eid] = p
    if not systems:
        raise ValueError('No systems supplied')
    return systems


SAFE_KEYS = frozenset(('episode_n', 'systems', 'comparisons', 'all', 'headline_k0',
    'top1', 'top3', 'macro_f1', 'unseen_vendor_top1', 'rename_robustness', 'ece',
    'missing_predictions', 'n', 'value', 'gate', 'silent_coverage', 'silent_precision',
    'silent_n', 'precision_cp95_lower', 'point_estimate', 'ci90', 'unrounded_values',
    'ledger_n', 'B', 'valid_replicates', 'seed',
    'taxonomy:canonical', 'taxonomy:native', 'taxonomy:renamed', 'taxonomy:unseen'))


def private_report(value: Any, systems: list[str], episodes: list[metrics.Episode]) -> Any:
    names = {s: f'system_{i}' for i,s in enumerate(systems,1)}
    sources = {f'source:{s}':f'source_{i}' for i,s in enumerate(sorted({e['source'] for e in episodes}),1)}
    tags = {f'tag:{s}':f'tag_{i}' for i,s in enumerate(sorted({t for e in episodes for t in e['tags']}),1)}
    comparisons = {f'{a} minus {b}':f'{names[a]} minus {names[b]}' for a,b in itertools.combinations(systems,2)}
    def visit(item: Any, location: str = 'root') -> Any:
        if isinstance(item, dict):
            output = {}
            for key, child in item.items():
                mapping = names if location == 'systems' else comparisons if location == 'comparisons' else {**sources, **tags}
                if key in mapping:
                    safe = mapping[key]
                elif key in SAFE_KEYS and location not in ('systems', 'comparisons'):
                    safe = key
                else:
                    raise ValueError('Unallowlisted private key')
                output[safe] = visit(child, key if location == 'root' else 'nested')
            return output
        if isinstance(item, list):
            return [visit(child) for child in item]
        if item is None or type(item) in (int, float, bool):
            if isinstance(item, float) and not math.isfinite(item):
                raise ValueError('Nonfinite output')
            return item
        raise ValueError('Private report contains a string or unsupported value')
    return visit(value)


def without_replicates(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: without_replicates(v) for k,v in value.items() if k != 'unrounded_values'}
    if isinstance(value, list):
        return [without_replicates(v) for v in value]
    return value


def run(args: argparse.Namespace) -> dict[str, Any]:
    root, out = args.set.resolve(), args.out.resolve()
    if out == root or root in out.parents:
        raise ValueError('Reports must be outside frozen set')
    frozen_manifest = manifest.verify(root)
    episodes = load_episodes(root / 'episodes.jsonl')
    systems = load_predictions(args.pred, episodes)
    digest = manifest.sha256(root / 'manifest.json')
    thresholds = {}
    if args.gate_threshold_from:
        config = json.loads(args.gate_threshold_from.read_text(encoding='utf-8'))
        thresholds = {s: gate.FrozenThreshold(**v) for s, v in config['systems'].items()}
        if set(thresholds) != set(systems):
            raise ValueError('Frozen thresholds must cover exactly the scored systems')
    if frozen_manifest['sealed']:
        ticket.consume(root, args.ticket, sorted(systems))
    report: dict[str, Any] = {'episode_n': len(episodes), 'systems': {}, 'comparisons': {}}
    for name in systems:
        predictions = systems[name]
        result = metrics.compute(episodes, predictions)
        if name in thresholds:
            for slice_name, rows in metrics.slices(episodes).items():
                result[slice_name]['gate'] = gate.apply_threshold(
                    [predictions.get(e['episode_id'], {}).get('p_correct') for e in rows],
                    [metrics.correct(e, predictions.get(e['episode_id'])) for e in rows],
                    thresholds[name], evaluation_set_sha=digest)
        report['systems'][name] = result
    prepared = {s: bootstrap.Prepared(episodes, p, thresholds[s].threshold if thresholds else None)
                for s,p in systems.items()}
    for a, b in itertools.combinations(systems, 2):
        comparisons = {}
        for slice_name, rows in metrics.slices(episodes).items():
            gate_points = None
            if thresholds:
                shared = [e for e in rows if e['episode_id'] in systems[a] and e['episode_id'] in systems[b]]
                applied = [gate.apply_threshold(
                    [systems[s][e['episode_id']]['p_correct'] for e in shared],
                    [metrics.correct(e, systems[s][e['episode_id']]) for e in shared],
                    thresholds[s], evaluation_set_sha=digest) for s in (a,b)]
                gate_points = {field:(applied[0][field], applied[1][field]) for field in bootstrap.GATES}
            comparisons[slice_name] = bootstrap.paired_metrics(rows, prepared[a], prepared[b],
                pair_context=episodes, gate_points=gate_points)
        report['comparisons'][f'{a} minus {b}'] = comparisons
    out.mkdir(parents=True, exist_ok=True)
    if args.private:
        # Data-derived names are replaced with indexed, allowlisted keys.
        payload = private_report(report, list(systems), episodes)
        markdown = f'{len(episodes)}\n{len(systems)}\n'
    else:
        payload = report
        lines = ['# Categorizer evaluation', '', 'Headline: k=0. Differences are first system minus second.', '']
        for name, result in report['systems'].items():
            headline = result['headline_k0']['top1']
            lines.append(f"- {name}: top-1 {headline['value']}, n={headline['n']}; missing={result['all']['missing_predictions']}")
        markdown = '\n'.join(lines) + '\n'
    if getattr(args, 'keep_replicates', False):
        import numpy as np
        arrays = {}
        for i, comparison in enumerate(payload['comparisons'].values(), 1):
            for j, subset in enumerate(comparison.values(), 1):
                for k, result in enumerate(subset.values(), 1):
                    arrays[f'comparison_{i}_slice_{j}_metric_{k}'] = np.asarray(result['unrounded_values'], dtype=float)
        np.savez_compressed(out / 'replicates.npz', **arrays)
    (out / 'report.json').write_text(json.dumps(without_replicates(payload), indent=2, allow_nan=False) + '\n', encoding='utf-8')
    (out / 'report.md').write_text(markdown, encoding='utf-8')
    print(f'{len(episodes)} {len(systems)}' if args.private else f'Scored {len(episodes)} episodes, {len(systems)} systems')
    return report


def _main() -> None:
    class Parser(argparse.ArgumentParser):
        def error(self, message: str) -> None:
            if '--private' in sys.argv:
                self.exit(2, '0\n')
            super().error(message)
    parser = Parser(description=__doc__)
    parser.add_argument('--set', type=Path, required=True)
    parser.add_argument('--pred', type=Path, action='append', nargs='+', required=True)
    parser.add_argument('--ticket', type=Path)
    parser.add_argument('--gate-threshold-from', type=Path)
    parser.add_argument('--private', action='store_true')
    parser.add_argument('--keep-replicates', action='store_true')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.pred = [p for group in args.pred for p in group]
    try:
        run(args)
    except Exception as error:
        if not args.private and not isinstance(error, (ValueError, OSError, KeyError, TypeError, OverflowError)):
            raise
        # Deliberately suppress exception text/tracebacks: malformed input may contain row content.
        parser.exit(2, '0\n' if args.private else 'Scoring refused: invalid input, manifest, ticket, or output location.\n')


def main() -> None:
    try:
        _main()
    except Exception:
        if '--private' not in sys.argv:
            raise
        print('0', file=sys.stderr)
        raise SystemExit(2) from None


if __name__ == '__main__':
    main()
