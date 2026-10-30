"""Local adversarial descriptor validation; never persists fitted models or rows."""
from __future__ import annotations
from typing import Any
from . import Row


def realism(real: list[Row], synthetic: list[Row], seed: int) -> dict[str, Any]:
    # Optional lab-train extra; no encoder, hosted inference or downloaded model.
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import StratifiedGroupKFold
    from sklearn.pipeline import make_pipeline
    from threadpoolctl import threadpool_limits

    rows = real + synthetic
    if len(rows) > 50_000:
        raise ValueError('realism_row_limit')
    x = np.array([r.description for r in rows])
    y = np.array([0] * len(real) + [1] * len(synthetic))
    groups = np.array([r.merchant for r in rows])
    # Shared merchant keys remain a single group across BOTH sources.
    if any(len(set(groups[y == label])) < 5 for label in (0, 1)):
        raise ValueError('insufficient_merchant_groups')
    scores = np.zeros(len(rows))
    covered = np.zeros(len(rows), dtype=bool)
    with threadpool_limits(limits=1):
        for train, test in StratifiedGroupKFold(5, shuffle=True, random_state=seed).split(x, y, groups):
            if len(set(y[train])) < 2 or len(set(y[test])) < 2:
                raise ValueError('degenerate_group_fold')
            model = make_pipeline(TfidfVectorizer(analyzer='char', ngram_range=(2, 5),
                                                  min_df=2, max_features=30_000, sublinear_tf=True),
                                  LogisticRegression(max_iter=300, random_state=seed, solver='liblinear'))
            model.fit(x[train], y[train])
            scores[test] = model.predict_proba(x[test])[:, 1]
            covered[test] = True
    if not covered.all():
        raise ValueError('incomplete_group_predictions')
    # Cluster bootstrap of pooled out-of-fold predictions. Conditional on the
    # fitted folds: does not estimate variation from retraining new datasets.
    unique, inverse = np.unique(groups, return_inverse=True)
    rng = np.random.default_rng(seed)
    aucs = []
    for _ in range(500):
        weights = np.bincount(rng.integers(0, len(unique), len(unique)), minlength=len(unique))[inverse]
        if all(weights[y == label].sum() > 0 for label in (0, 1)):
            aucs.append(roc_auc_score(y, scores, sample_weight=weights))
    if len(aucs) < 450:
        raise ValueError('insufficient_bootstrap_replicates')
    return {'auc': round(float(roc_auc_score(y, scores)), 6),
            'ci95': [round(float(v), 6) for v in np.quantile(aucs, [.025, .975])]}
