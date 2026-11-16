"""Metrics never inspect descriptors or amounts."""
from collections import Counter
from typing import Any

Episode = dict[str, Any]
Prediction = dict[str, Any]


def ranked(prediction: Prediction | None) -> list[str]:
    return [] if prediction is None else sorted(prediction['scores'], key=lambda c: (-prediction['scores'][c], c))


def correct(episode: Episode, prediction: Prediction | None) -> bool:
    return ranked(prediction)[:1] == [episode['gold_cat_id']]


def metric_values(episodes: list[Episode], predictions: dict[str, Prediction],
                  pair_context: list[Episode] | None = None) -> dict[str, Any]:
    n = len(episodes)
    hits = [correct(e, predictions.get(e['episode_id'])) for e in episodes]
    tp: Counter = Counter()
    fp: Counter = Counter()
    fn: Counter = Counter()
    classes = set()
    top3 = missing = 0
    calibration: list[tuple[float, bool]] = []
    unseen: list[bool] = []
    by_id = {e['episode_id']: e for e in (pair_context if pair_context is not None else episodes)}
    drops = []
    for e, hit in zip(episodes, hits):
        p = predictions.get(e['episode_id'])
        order = ranked(p)
        gold = (e['taxonomy_id'], e['gold_cat_id'])
        classes.add(gold)
        top3 += e['gold_cat_id'] in order[:3]
        missing += p is None
        if hit:
            tp[gold] += 1
        else:
            fn[gold] += 1
            if order:
                predicted = (e['taxonomy_id'], order[0])
                classes.add(predicted)
                fp[predicted] += 1
        if e['unseen_vendor']:
            unseen.append(hit)
        if p is not None and p.get('p_correct') is not None:
            calibration.append((p['p_correct'], hit))
        original = by_id.get(e.get('rename_of'))
        if original is not None:
            drops.append(int(correct(original, predictions.get(original['episode_id']))) - int(hit))
    ece = 0.0
    for b in range(10):
        bucket = [(p, y) for p, y in calibration if min(int(p * 10), 9) == b]
        if bucket:
            ece += abs(sum(p for p, _ in bucket) - sum(y for _, y in bucket)) / len(calibration)
    def value(v: float | None, count: int) -> dict[str, Any]:
        return {'value': v, 'n': count}
    f1 = [2 * tp[c] / (2 * tp[c] + fp[c] + fn[c]) for c in classes]
    return {'top1': value(sum(hits) / n if n else None, n),
            'top3': value(top3 / n if n else None, n),
            'macro_f1': value(sum(f1) / len(f1) if f1 else None, n),
            'unseen_vendor_top1': value(sum(unseen) / len(unseen) if unseen else None, len(unseen)),
            'rename_robustness': value(sum(drops) / len(drops) if drops else None, len(drops)),
            'ece': value(ece if calibration else None, len(calibration)),
            'missing_predictions': missing, 'n': n}


def slices(episodes: list[Episode]) -> dict[str, list[Episode]]:
    result = {'all': episodes, 'headline_k0': [e for e in episodes if e['k'] == 0]}
    for field, prefix in [('taxonomy_kind', 'taxonomy'), ('source', 'source')]:
        for item in sorted({e[field] for e in episodes}):
            result[f'{prefix}:{item}'] = [e for e in episodes if e[field] == item]
    for tag in sorted({t for e in episodes for t in e['tags']}):
        result[f'tag:{tag}'] = [e for e in episodes if tag in e['tags']]
    return result


def compute(episodes: list[Episode], predictions: dict[str, Prediction]) -> dict[str, Any]:
    # Rename slice includes each twin's original as pairing context only.
    result = {}
    by_id = {e['episode_id']: e for e in episodes}
    for name, subset in slices(episodes).items():
        metrics = metric_values(subset, predictions)
        pairs = [e for e in subset if e.get('rename_of') in by_id]
        drops = [int(correct(by_id[e['rename_of']], predictions.get(e['rename_of']))) -
                 int(correct(e, predictions.get(e['episode_id']))) for e in pairs]
        metrics['rename_robustness'] = {'value': sum(drops) / len(drops) if drops else None, 'n': len(drops)}
        result[name] = metrics
    return result
