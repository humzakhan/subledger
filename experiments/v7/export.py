"""v7 dataset export: ledgers -> sharded JSONL (rows, ledger_features, pairs) + ledgers.jsonl + receipt.json.

Usage (from F:/projects/flab-main):
  uv run --quiet --extra lab-train --with duckdb --with psutil python experiments/v7/export.py \
      --ledgers 20 --seed 7 --out F:/projects/finance-models-data/v7/smoke20 --workers 4 [--targets FILE]

Ledgers are simulated in worker processes (per-ledger seed = hash(seed, ledger_id)); results are consumed in ledger
order, so output bytes do not depend on the worker count. Shards hold at most 250k records each.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import sys
import threading
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pools  # noqa: E402
import simulate  # noqa: E402
from ledger_features import OBSERVABLE, VERSION as FEATURE_VERSION, features  # noqa: E402
from pairing import PAIR_TYPES, candidates  # noqa: E402

SHARD_ROWS = 250_000
_STATE: dict = {}


def dumps(o) -> str:
    return json.dumps(o, sort_keys=True, separators=(',', ':'))


def _init(seed: int, targets: dict | None):
    _STATE['seed'], _STATE['targets'] = seed, targets


def work(index: int) -> dict:
    """Simulate one ledger (and its dropout copy); return serialised JSONL lines and aggregate counters."""
    meta, rows, dropout = simulate.build_ledger(index, _STATE['seed'], _STATE['targets'])
    out = dict(index=index, metas=[], rows=[], feats=[], pairs=[], recall={t: [0, 0] for t in PAIR_TYPES}, counts=defaultdict(Counter))
    for m, rs in [(meta, rows)] + ([dropout] if dropout else []):
        feats = features([{k: r[k] for k in OBSERVABLE} for r in rs])
        pairs, recall = candidates(rs)
        out['metas'].append(dumps(m))
        out['rows'] += [dumps(r) for r in rs]
        out['feats'] += [dumps(dict(row_id=r['row_id'], ledger_id=r['ledger_id'], **f)) for r, f in zip(rs, feats)]
        out['pairs'] += [dumps(p) for p in pairs]
        for t, (a, b) in recall.items():
            out['recall'][t][0] += a
            out['recall'][t][1] += b
        c = out['counts']
        c['ledgers_by_split'][m['split']] += 1
        c['ledgers_by_archetype'][m['archetype']] += 1
        c['ledgers_by_kind'][m['kind']] += 1
        if m['parent']:
            c['dropout_copies'][m['archetype']] += 1
        for r in rs:
            c['rows_by_split'][r['split']] += 1
            c['rows_by_archetype'][r['archetype']] += 1
            c['rows_by_category'][r['category'] if r['guide_mappable'] else 'UNMAPPABLE'] += 1
            c['rows_by_biz_class'][r['biz_class']] += 1
            c['rows_by_account_type'][r['account_type']] += 1
            if r['pair_type']:
                c['rows_by_pair_type'][r['pair_type']] += 1
            if r['decoy_of']:
                c['decoy_rows'][m['split']] += 1
        seen = set()
        for r in rs:
            if r['pair_group_id'] and r['pair_group_id'] not in seen:
                seen.add(r['pair_group_id'])
                c['pair_groups_by_type'][r['pair_type']] += 1
        for p in pairs:
            c['candidate_pairs'][('true' if p['label'] else 'false') + ('_hard_decoy' if p['hard_decoy'] else '')] += 1
        c['guide_slot_mismatch']['rows'] += m['guide_slot_mismatch']
        c['skipped_slots']['slots'] += len(m['skipped_slots'])
    return out


class Shards:
    def __init__(self, folder: Path):
        folder.mkdir(parents=True, exist_ok=True)
        self.folder, self.n, self.k, self.f, self.total = folder, 0, 0, None, 0
        self.files: list[str] = []

    def write(self, line: str):
        if self.f is None or self.n >= SHARD_ROWS:
            if self.f:
                self.f.close()
            name = f'{self.k:05d}.jsonl'
            self.k += 1
            self.n = 0
            self.f = (self.folder / name).open('w', encoding='utf-8', newline='\n')
            self.files.append(name)
        self.f.write(line + '\n')
        self.n += 1
        self.total += 1

    def close(self):
        if self.f:
            self.f.close()


class RssMonitor(threading.Thread):
    """Samples this process plus workers (psutil); peak is the largest sum of resident sets seen."""

    def __init__(self):
        super().__init__(daemon=True)
        import psutil
        self.p = psutil.Process()
        self.peak = 0
        self.halt = threading.Event()

    def run(self):
        while not self.halt.is_set():
            try:
                tot = self.p.memory_info().rss + sum(c.memory_info().rss for c in self.p.children(recursive=True))
                self.peak = max(self.peak, tot)
            except Exception:
                pass
            self.halt.wait(.25)


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


PRIVATE = Path('F:/projects/finance-models-data/private/lab/v7')


def public_targets(targets: dict, path: Path | None) -> dict:
    """Receipt-safe view: density scale, sha256 of the targets file, and the fictional defaults only."""
    out = dict(density_scale=targets['density_scale'], defaults=json.loads((HERE / 'targets.default.json').read_text(encoding='utf-8')))
    if path:
        out['targets_file_sha256'] = sha_file(path)
        out['note'] = 'real-derived target values are stored privately, not in this receipt'
    return out


def input_hashes(targets: Path | None) -> dict:
    h = {f'experiments/v7/{p.name}': sha_file(p) for p in sorted(HERE.glob('*.py'))
         if p.name in ('simulate.py', 'tpl.py', 'pools.py', 'pairing.py', 'ledger_features.py', 'real_targets.py', 'export.py')}
    h['experiments/v7/schema.md'] = sha_file(HERE / 'schema.md')
    h.update({f'experiments/v7/archetypes/{p.name}': sha_file(p) for p in sorted((HERE / 'archetypes').glob('*.yaml'))})
    h['experiments/v6/gen.py'] = sha_file(HERE.parent / 'v6' / 'gen.py')
    h['v6-map'] = pools.file_sha(pools.MAP)
    h['lexicon'] = pools.file_sha(pools.LEXICON)
    meta = pools.cache_state()
    h['overture'] = dict(path=meta['overture'], size_bytes=meta['overture_size'], release='2026-10-21.0', cache_keys=meta['keys'],
                         cache_rows=meta['kept'], cache_version=meta['version'])
    if targets:
        h['targets'] = sha_file(targets)
    return h


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ledgers', type=int, required=True)
    ap.add_argument('--seed', type=int, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--targets', type=Path)
    ap.add_argument('--density-scale', type=float, default=0.3, help='multiplies the YAML rows-per-account-month ranges (all account types)')
    a = ap.parse_args()
    t0 = time.perf_counter()
    targets = json.loads(a.targets.read_text(encoding='utf-8')) if a.targets else None
    if targets and 'fit' in targets:
        targets = targets['fit']
    targets_real = dict(targets or {})
    targets = dict(targets or {}, density_scale=a.density_scale)
    pools.build_overture_cache()
    a.out.mkdir(parents=True, exist_ok=True)
    for sub in ('rows', 'ledger_features', 'pairs'):
        (a.out / sub).mkdir(exist_ok=True)
        for old in (a.out / sub).glob('*.jsonl'):
            old.unlink()
    mon = RssMonitor()
    mon.start()
    sh = {k: Shards(a.out / k) for k in ('rows', 'ledger_features', 'pairs')}
    counts: dict[str, Counter] = defaultdict(Counter)
    recall = {t: [0, 0] for t in PAIR_TYPES}
    nled = 0
    with (a.out / 'ledgers.jsonl').open('w', encoding='utf-8', newline='\n') as led:
        if a.workers > 1:
            pool = mp.Pool(a.workers, initializer=_init, initargs=(a.seed, targets))
            it = pool.imap(work, range(a.ledgers), chunksize=1)
        else:
            _init(a.seed, targets)
            pool = None
            it = map(work, range(a.ledgers))
        for res in it:
            for m in res['metas']:
                led.write(m + '\n')
                nled += 1
            for k, key in (('rows', 'rows'), ('ledger_features', 'feats'), ('pairs', 'pairs')):
                for line in res[key]:
                    sh[k].write(line)
            for t, (x, y) in res['recall'].items():
                recall[t][0] += x
                recall[t][1] += y
            for k, v in res['counts'].items():
                counts[k].update(v)
        if pool:
            pool.close()
            pool.join()
    for s in sh.values():
        s.close()
    mon.halt.set()
    wall = time.perf_counter() - t0
    mon.join(1)
    try:
        import psutil
        own_peak = getattr(psutil.Process().memory_info(), 'peak_wset', None)
    except Exception:
        own_peak = None
    receipt = dict(
        generator_version=simulate.VERSION, feature_version=FEATURE_VERSION, pool_version=pools.POOL_VERSION, seed=a.seed,
        ledgers_requested=a.ledgers, ledger_records=nled, rows=sh['rows'].total, feature_rows=sh['ledger_features'].total,
        candidate_pairs=sh['pairs'].total, shards={k: s.files for k, s in sh.items()}, workers=a.workers,
        input_hashes=input_hashes(a.targets), targets_used=public_targets(targets, a.targets),
        counts={k: dict(sorted(v.items())) for k, v in sorted(counts.items())},
        mean_rows_per_ledger_by_archetype={k: round(v / max(1, counts['ledgers_by_archetype'][k]), 1)
                                           for k, v in sorted(counts['rows_by_archetype'].items())},
        decoy_count=sum(counts['decoy_rows'].values()),
        candidate_generation_recall={t: dict(groups=g, reached=r, recall=round(r / g, 4) if g else None) for t, (g, r) in recall.items()},
        wall_seconds=round(wall, 2), peak_rss_bytes_sampled=mon.peak, main_process_peak_wset=own_peak,
        peak_rss_gib=round(mon.peak / 2 ** 30, 3))
    if targets_real:   # real-derived aggregates never go in the public receipt; keep them beside the private targets
        PRIVATE.mkdir(parents=True, exist_ok=True)
        (PRIVATE / f'receipt-targets-{a.out.name}.json').write_text(json.dumps(dict(targets_file_sha256=sha_file(a.targets), targets=targets_real), indent=1), encoding='utf-8')
    (a.out / 'receipt.json').write_text(json.dumps(receipt, indent=1, sort_keys=True), encoding='utf-8')
    print(json.dumps({k: receipt[k] for k in ('rows', 'ledger_records', 'candidate_pairs', 'wall_seconds', 'peak_rss_gib', 'decoy_count')}))


if __name__ == '__main__':
    mp.freeze_support()
    main()
