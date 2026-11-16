"""Paired ledger bootstrap from cached episode arrays and cluster statistics."""
from collections import defaultdict
from typing import Any, Callable
import numpy as np
from scipy.stats import beta
from .metrics import Episode, Prediction, metric_values, ranked

METRICS = ('top1', 'top3', 'macro_f1', 'unseen_vendor_top1', 'rename_robustness', 'ece')
GATES = ('silent_coverage', 'silent_precision', 'precision_cp95_lower')

class Prepared:
    """Cache ranking, class and calibration work once per system."""
    def __init__(self, episodes: list[Episode], predictions: dict[str, Prediction], threshold: float | None = None):
        self.predictions = predictions
        self.ids = {e['episode_id']: i for i, e in enumerate(episodes)}
        orders = [ranked(predictions.get(e['episode_id'])) for e in episodes]
        classes = sorted({(e['taxonomy_id'], e['gold_cat_id']) for e in episodes} |
                         {(e['taxonomy_id'], o[0]) for e, o in zip(episodes, orders) if o})
        index = {c: i for i, c in enumerate(classes)}
        self.class_n = len(classes)
        self.gold = np.array([index[e['taxonomy_id'], e['gold_cat_id']] for e in episodes])
        self.pred = np.array([index[e['taxonomy_id'], o[0]] if o else -1 for e, o in zip(episodes, orders)])
        hit = np.array([o[:1] == [e['gold_cat_id']] for e, o in zip(episodes, orders)], dtype=float)
        p = np.array([predictions.get(e['episode_id'], {}).get('p_correct') if
                      predictions.get(e['episode_id'], {}).get('p_correct') is not None else np.nan for e in episodes])
        unseen = np.array([e['unseen_vendor'] for e in episodes])
        original = np.array([self.ids.get(e['rename_of'], -1) for e in episodes])
        shared_original = np.array([e['rename_of'] in predictions for e in episodes])
        rename = (original >= 0) & shared_original
        drops = hit[np.maximum(original, 0)] - hit
        self.bin = np.minimum(np.nan_to_num(p, nan=0) * 10, 9).astype(int)
        valid = ~np.isnan(p)
        silent = valid & (p >= threshold) if threshold is not None else np.zeros(len(episodes), dtype=bool)
        self.scalars = np.column_stack((np.ones(len(episodes)), hit,
            [e['gold_cat_id'] in o[:3] for e, o in zip(episodes, orders)], unseen, hit * unseen,
            rename, drops * rename, silent, silent * hit))
        self.hit, self.p, self.valid, self.original = hit, p, valid, original

    def statistics(self, indices: np.ndarray, clusters: np.ndarray, count: int,
                   shared_ids: set[int]) -> np.ndarray:
        scalar = self.scalars[indices].copy()
        # Original must also be predicted by both systems, as in the original paired API.
        eligible = np.array([self.original[i] >= 0 and self.original[i] in shared_ids for i in indices])
        scalar[:, 5:7] *= eligible[:, None]
        result = np.zeros((count, 9 + 3 * self.class_n + 30))
        np.add.at(result[:, :9], clusters, scalar)
        gold, pred, hit = self.gold[indices], self.pred[indices], self.hit[indices].astype(bool)
        offset = 9
        np.add.at(result, (clusters[hit], offset + gold[hit]), 1)
        np.add.at(result, (clusters[~hit], offset + 2*self.class_n + gold[~hit]), 1)
        wrong = ~hit & (pred >= 0)
        np.add.at(result, (clusters[wrong], offset + self.class_n + pred[wrong]), 1)
        valid = self.valid[indices]
        c, bins = clusters[valid], self.bin[indices][valid]
        offset += 3*self.class_n
        for shift, values in ((0, np.ones(valid.sum())), (10, self.p[indices][valid]), (20, self.hit[indices][valid])):
            np.add.at(result, (c, offset + shift + bins), values)
        return result

    def values(self, totals: np.ndarray, gates: bool) -> dict[str, np.ndarray]:
        def divide(a, b):
            return np.divide(a, b, out=np.full_like(a, np.nan, dtype=float), where=b != 0)
        n, hit, top3, unseen, unseen_hit, pairs, drops, silent, successes = totals[:, :9].T
        tp, fp, fn = np.split(totals[:, 9:9+3*self.class_n], 3, axis=1)
        denom = 2*tp+fp+fn
        f1 = divide(2*tp, denom)
        macro = divide(np.nansum(f1, axis=1), (denom > 0).sum(axis=1))
        count, prob, y = np.split(totals[:, 9+3*self.class_n:], 3, axis=1)
        result = dict(zip(METRICS, (divide(hit,n), divide(top3,n), macro, divide(unseen_hit,unseen),
                                   divide(drops,pairs), divide(np.abs(prob-y).sum(axis=1),count.sum(axis=1)))))
        if gates:
            lower = np.zeros(len(n))
            positive = successes > 0
            lower[positive] = beta.ppf(.05, successes[positive], silent[positive]-successes[positive]+1)
            result.update(zip(GATES, (divide(silent,n), divide(successes,silent), lower)))
        return result


def paired_metrics(episodes: list[Episode], a: Prepared, b: Prepared, *, B: int = 2000,
                   seed: int = 1729, pair_context: list[Episode] | None = None,
                   gate_points: dict[str, tuple[float | None, float | None]] | None = None) -> dict[str, Any]:
    if B < 1:
        raise ValueError('B must be positive')
    shared = [e for e in episodes if e['episode_id'] in a.predictions and e['episode_id'] in b.predictions]
    context = [e for e in (pair_context if pair_context is not None else shared)
               if e['episode_id'] in a.predictions and e['episode_id'] in b.predictions]
    points = [metric_values(shared, p.predictions, context) for p in (a,b)]
    keys = sorted({e['ledger_id'] for e in shared})
    cluster_index = {key:i for i,key in enumerate(keys)}
    clusters = np.array([cluster_index[e['ledger_id']] for e in shared], dtype=int)
    rng = np.random.default_rng(seed)
    weights = np.zeros((B, len(keys)))
    if keys:
        for i in range(B):
            weights[i] = np.bincount(rng.integers(0, len(keys), len(keys)), minlength=len(keys))
    values = []
    for prepared in (a,b):
        indices = np.array([prepared.ids[e['episode_id']] for e in shared], dtype=int)
        shared_ids = {prepared.ids[e['episode_id']] for e in context}
        stats = prepared.statistics(indices, clusters, len(keys), shared_ids)
        values.append(prepared.values(weights @ stats, gate_points is not None))
    result = {}
    for metric in (*METRICS, *(GATES if gate_points is not None else ())):
        x,y = gate_points[metric] if metric in GATES else (points[0][metric]['value'], points[1][metric]['value'])
        delta = values[0][metric]-values[1][metric]
        draws = delta[np.isfinite(delta)].tolist() if keys else []
        result[metric] = {'point_estimate': None if x is None or y is None else x-y,
            'ci90': np.quantile(draws,[.05,.95]).tolist() if draws else None,
            'unrounded_values': draws, 'n':len(shared), 'ledger_n':len(keys),
            'B':B, 'valid_replicates':len(draws), 'seed':seed}
    return result


def paired_bootstrap(episodes: list[Episode], a: dict[str, Prediction], b: dict[str, Prediction],
                     metric: str | Callable = 'top1', *, B: int = 2000, seed: int = 1729,
                     pair_context: list[Episode] | None = None) -> dict[str, Any]:
    if callable(metric):
        return _callable_bootstrap(episodes, a, b, metric, B=B, seed=seed, pair_context=pair_context)
    context = pair_context if pair_context is not None else episodes
    return paired_metrics(episodes, Prepared(context,a), Prepared(context,b), B=B, seed=seed,
                          pair_context=context)[metric]


def _callable_bootstrap(episodes: list[Episode], a: dict[str, Prediction], b: dict[str, Prediction],
                     metric: str | Callable = 'top1', *, B: int = 2000, seed: int = 1729,
                     pair_context: list[Episode] | None = None) -> dict[str, Any]:
    shared = [e for e in episodes if e['episode_id'] in a and e['episode_id'] in b]
    clusters: dict[str, list[Episode]] = defaultdict(list)
    for e in shared:
        clusters[e['ledger_id']].append(e)
    context = [e for e in (pair_context if pair_context is not None else shared)
               if e['episode_id'] in a and e['episode_id'] in b]
    def difference(rows: list[Episode]) -> float | None:
        if callable(metric):
            x, y = metric(rows, a), metric(rows, b)
        else:
            x = metric_values(rows, a, context)[metric]['value']
            y = metric_values(rows, b, context)[metric]['value']
        return None if x is None or y is None else x - y
    if B < 1:
        raise ValueError('B must be positive')
    point = difference(shared)
    keys = sorted(clusters)
    rng = np.random.default_rng(seed)
    values = []
    if keys:
        for _ in range(B):
            rows = [e for i in rng.integers(0, len(keys), len(keys)) for e in clusters[keys[i]]]
            delta = difference(rows)
            if delta is not None:
                values.append(delta)
    return {'point_estimate': point, 'ci90': np.quantile(values, [0.05, 0.95]).tolist() if values else None,
            'unrounded_values': values, 'n': len(shared), 'ledger_n': len(keys),
            'B': B, 'valid_replicates': len(values), 'seed': seed}
