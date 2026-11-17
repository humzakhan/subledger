"""Score one system on the frozen R1-dev set (veto-only). Stdout: counts-only metrics, no rows or labels.

Prediction source (exactly one):
  --pred FILE...          existing predictions JSONL (eval contract: episode_id, system, scores over all candidates, p_correct)
  --cmd TEMPLATE          shell command; {set} and {pred} are substituted; it must write {pred}. Its output goes to a log under --out
  --stock 0.6b|4b         experiments/opencat/baselines/rerank.py in-process: the Day-0 stock runner (bf16, cap 1024). GPU
  --reranker 0.6b|4b      experiments/opencat/score/run.py in-process: pilot/adapter scorer (LoRA via --adapter; cap 512,
                          4B in nf4), or a base model when --adapter is omitted. GPU
  --llm9b                 experiments/opencat/baselines/llm9b.py in-process (local llama.cpp, stratified <= 3,000 episodes). GPU
  --rc21-dir DIR          rc2.1 tune dry-run outputs (H0 replay + H3 picks) mapped to guide23 rankings. CPU
  --fake N                wiring check: deterministic fake scores on the first N episodes. CPU
The public runners refuse private paths through baselines.common.guard; this wrapper widens that guard only for the
R1-dev set folder and --out, for the duration of the call. Everything is then scored by experiments/opencat/eval/score.py
(--private report under OUT/eval/) and by the counts-only slices printed here: all, k0, k4, k0_original, original, renamed.

Run (repo root): .venv/Scripts/python -m experiments.opencat.private.r1dev_score --set SET --out OUT --fake 5
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

from experiments.opencat.episodes.build import digest
from experiments.opencat.eval import metrics
from experiments.opencat.eval import score as eval_score
from experiments.opencat.eval.manifest import sha256, verify
from experiments.opencat.private.r1dev_build import TAXONOMY, private_path

SLICES = {'all': lambda e: True, 'k0': lambda e: e['k'] == 0, 'k4': lambda e: e['k'] == 4,
          'k0_original': lambda e: e['k'] == 0 and e['rename_of'] is None,
          'original': lambda e: e['rename_of'] is None, 'renamed': lambda e: e['rename_of'] is not None}


def private_dir(path: Path) -> Path:
    p = path.resolve()
    private_path(p / 'x', must_exist=False)
    return p


@contextmanager
def widened_guard(modules: list, roots: list[Path]):
    """Allow exactly the given private roots; every other path still goes through the original public guard."""
    import experiments.opencat.baselines.common as common
    original = common.guard
    roots = [r.resolve() for r in roots]

    def guard(path):
        p = Path(path).resolve()
        return p if any(p == r or p.is_relative_to(r) for r in roots) else original(path)
    saved = [(m, m.guard) for m in [common, *modules]]
    try:
        for m, _ in saved:
            m.guard = guard
        yield
    finally:
        for m, g in saved:
            m.guard = g


def run_main(module, argv: list[str]) -> None:
    saved = sys.argv
    try:
        sys.argv = [module.__file__, *argv]
        module.main()
    finally:
        sys.argv = saved


def rc21_predictions(folder: Path, candidates: Path, episodes: list[dict], out: Path) -> dict:
    """rc2.1 ranking per row: silent -> filed label first; asked -> H3 pick, then the H2 list; then the H0 model top-10.
    List-agnostic and warm (memory over earlier tune rows), so all four variants of a row get the same ranking."""
    recs = json.loads(private_path(folder / 'replay-recs-h0.json', must_exist=True).read_text(encoding='utf-8'))
    top10 = json.loads(private_path(folder / 'top10.json', must_exist=True).read_text(encoding='utf-8'))
    picks = {o['id']: o['pick'] for o in json.loads(private_path(folder / 'rerank-outputs.json', must_exist=True).read_text(encoding='utf-8'))}
    lists = {c['id']: c['cand'] for c in json.loads(private_path(candidates, must_exist=True).read_text(encoding='utf-8'))}
    by_id = {e['episode_id']: e for e in episodes}
    counts = dict(records=len(recs), rows_matched=0, rows_outside_set=0, asked=0, asked_without_pick=0, labels_outside_list=0)
    with out.open('x', encoding='utf-8') as f:
        for r in recs:
            eids = [digest('id', r['id'] + TAXONOMY + str(k)) for k in (0, 4)]
            eids = [x for e in eids for x in (e, e + '-renamed') if x in by_id]
            if not eids:
                counts['rows_outside_set'] += 1  # e.g. tune-side spent-holdout rows: discarded unread beyond the id
                continue
            counts['rows_matched'] += 1
            if r['action'] == 'ask':
                counts['asked'] += 1
                counts['asked_without_pick'] += r['id'] not in picks
                order = ([picks[r['id']]] if r['id'] in picks else []) + lists.get(r['id'], []) + top10[r['id']]
            else:
                order = [r['label']] + top10[r['id']]
            for eid in eids:
                ids = [c['cat_id'] for c in by_id[eid]['candidates']]
                ranked = [c for i, c in enumerate(order) if c in ids and c not in order[:i]]
                counts['labels_outside_list'] += any(c not in ids for c in order)
                scores = {c: 0.0 for c in ids}
                scores.update({c: float(len(ranked) - i) for i, c in enumerate(ranked)})
                f.write(json.dumps(dict(episode_id=eid, system='rc2.1-h0-h3', scores=scores, p_correct=None)) + '\n')
    return counts


def fake_predictions(episodes: list[dict], n: int, out: Path) -> dict:
    with out.open('x', encoding='utf-8') as f:
        for e in episodes[:n]:
            scores = {c['cat_id']: int(hashlib.sha256((e['episode_id'] + c['cat_id']).encode()).hexdigest()[:8], 16) / 2**32
                      for c in e['candidates']}
            f.write(json.dumps(dict(episode_id=e['episode_id'], system='fake-wiring', scores=scores, p_correct=None)) + '\n')
    return dict(fake_episodes=min(n, len(episodes)))


def slice_metrics(episodes: list[dict], predictions: dict[str, dict]) -> dict:
    out = {}
    for name, keep in SLICES.items():
        rows = [e for e in episodes if keep(e)]
        scored = [e for e in rows if e['episode_id'] in predictions]
        top1 = sum(metrics.correct(e, predictions[e['episode_id']]) for e in scored)
        top3 = sum(e['gold_cat_id'] in metrics.ranked(predictions[e['episode_id']])[:3] for e in scored)
        n = len(scored)
        out[name] = dict(n=n, missing=len(rows) - n, top1=top1 / n if n else None, r_at_3=top3 / n if n else None)
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--set', type=Path, required=True, help='frozen R1-dev set folder (or its manifest.json)')
    p.add_argument('--out', type=Path, required=True, help='new private output folder')
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument('--pred', type=Path, nargs='+')
    src.add_argument('--cmd')
    src.add_argument('--stock', choices=['0.6b', '4b'])
    src.add_argument('--reranker', choices=['0.6b', '4b'])
    src.add_argument('--llm9b', action='store_true')
    src.add_argument('--rc21-dir', type=Path)
    src.add_argument('--fake', type=int)
    p.add_argument('--adapter', type=Path, help='LoRA adapter folder for --reranker')
    p.add_argument('--batch-size', type=int, default=4)
    p.add_argument('--max-episodes', type=int, help='--reranker only: score a prefix (pilot speed checks)')
    p.add_argument('--port', type=int, default=18089)
    p.add_argument('--subset-size', type=int, default=3000)
    p.add_argument('--rc21-candidates', type=Path, help='H2 candidates-tune.json, required with --rc21-dir')
    a = p.parse_args()
    folder = a.set.resolve()
    folder = folder.parent if folder.name == 'manifest.json' else folder
    private_dir(folder)
    out = private_dir(a.out)
    if out == folder or out.is_relative_to(folder):
        raise ValueError('Output must be outside the frozen set')
    manifest = verify(folder)
    if manifest['sealed']:
        raise ValueError('R1-dev is not a sealed set; refusing an unexpected sealed manifest')
    out.mkdir(parents=True, exist_ok=False)
    episodes = eval_score.load_episodes(folder / 'episodes.jsonl')
    pred, info = out / 'predictions.jsonl', {}
    if a.pred:
        preds = [private_path(x, must_exist=True) for x in a.pred]
    elif a.cmd:
        with (out / 'cmd.log').open('x', encoding='utf-8') as log:
            code = subprocess.run(a.cmd.format(set=folder, pred=pred), shell=True, stdout=log, stderr=log).returncode
        if code:
            raise SystemExit(f'command failed with exit code {code}; see cmd.log under --out')
        preds = [pred]
    elif a.stock:
        import experiments.opencat.baselines.rerank as runner
        with widened_guard([runner], [folder, out]):
            run_main(runner, ['--size', a.stock, '--set', str(folder), '--out', str(pred)])
        preds = [pred]
    elif a.reranker:
        import experiments.opencat.score.run as runner
        argv = ['--size', a.reranker, '--set', str(folder), '--out', str(pred), '--batch-size', str(a.batch_size)]
        argv += ['--adapter', str(a.adapter)] if a.adapter else []
        argv += ['--max-episodes', str(a.max_episodes)] if a.max_episodes else []
        with widened_guard([runner], [folder, out]):
            run_main(runner, argv)
        preds = [pred]
    elif a.llm9b:
        import experiments.opencat.baselines.llm9b as runner
        with widened_guard([runner], [folder, out]):
            run_main(runner, ['--set', str(folder), '--out', str(pred), '--port', str(a.port), '--subset-size', str(a.subset_size)])
        preds = [pred]
    elif a.rc21_dir:
        if not a.rc21_candidates:
            raise ValueError('--rc21-candidates is required with --rc21-dir')
        info = rc21_predictions(a.rc21_dir.resolve(), a.rc21_candidates, episodes, pred)
        preds = [pred]
    else:
        if a.fake < 1:
            raise ValueError('Positive --fake count required')
        info = fake_predictions(episodes, a.fake, pred)
        preds = [pred]
    systems = eval_score.load_predictions(preds, episodes)
    eval_score.run(argparse.Namespace(set=folder, pred=preds, ticket=None, gate_threshold_from=None, private=True,
                                      keep_replicates=False, out=out / 'eval'))
    report = dict(set_manifest_sha256=sha256(folder / 'manifest.json'), episodes=len(episodes), source_counts=info,
                  predictions_sha256={x.name: sha256(x) for x in preds},
                  systems={name: slice_metrics(episodes, p) for name, p in systems.items()})
    (out / 'r1dev-metrics.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
