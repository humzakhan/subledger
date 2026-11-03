"""rc2 prep: frozen fold file, deduplicated v7 text corpus (A3), lexicon-exact-match key count. Aggregate stdout only.
Run: uv run --quiet --extra lab-train python experiments/rc2/prep.py
"""
from __future__ import annotations

from collections import defaultdict
import glob
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/v5'))
sys.path.insert(0, str(ROOT / 'experiments/v6'))
import realfull_cat2 as c2  # noqa: E402
import train_v6 as v6  # noqa: E402
from finlab.lab.diagnose import merchant_key_v2  # noqa: E402

DATA = Path('F:/projects/finance-models-data')
RC2 = DATA / 'private/lab/release/rc2'
ROWS = DATA / 'private/lab/release/rc1/categorizer/household_rows.jsonl'
V7 = DATA / 'release/rc1/categorizer/v7_full/rows'
SYN = DATA / 'v6/pilot50k-m2/rows.jsonl'
CAP = 1500


def main() -> None:
    RC2.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in ROWS.read_text(encoding='utf-8').splitlines() if l.strip()]
    from finlab.lab.fresh import refuse_blocked  # fresh-set statements never enter a build (docs/fresh-tests.md)
    refuse_blocked(rows, release_is_new=False)
    train = [r for r in rows if r['split'] == 'train']
    dev = [r for r in rows if r['split'] == 'dev']
    folds = {k: c2.fold_of(k, 5, 'outer') for k in sorted({r['mk2'] for r in train})}
    fp = RC2 / 'folds.json'
    fp.write_text(json.dumps(folds, sort_keys=True), encoding='utf-8')
    # v7 corpus: train split, distinct (folded key, category), per-class cap by deterministic stride
    seen, by = set(), defaultdict(list)
    for f in sorted(glob.glob(str(V7 / '*.jsonl'))):
        with open(f, encoding='utf-8') as fh:
            for line in fh:
                r = json.loads(line)
                if r['split'] != 'train':
                    continue
                key = merchant_key_v2(r['raw_description'])
                if not key or (key, r['category']) in seen:
                    continue
                seen.add((key, r['category']))
                by[r['category']].append(r['raw_description'])
    corpus = []
    for c in sorted(by):
        xs = by[c]
        corpus += [{'text': t, 'category': c} for t in xs[::max(1, math.ceil(len(xs) / CAP))]]
    vp = RC2 / 'v7-text.jsonl'
    vp.write_text(''.join(json.dumps(x, sort_keys=True) + '\n' for x in corpus), encoding='utf-8', newline='\n')
    # lexicon-exact keys (count only)
    lex = set()
    with SYN.open(encoding='utf-8') as fh:
        for line in fh:
            r = json.loads(line)
            if r['source'] == 'lexicon' and r['split'] == 'train':
                lex.add(merchant_key_v2(r['raw_description']))
    tk, dk = {r['mk2'] for r in train}, {r['mk2'] for r in dev}
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    man = {'folds_sha256': sha(fp), 'v7_text_sha256': sha(vp), 'v7_text_rows': len(corpus), 'v7_distinct_pairs': len(seen), 'cap': CAP,
           'train_rows': len(train), 'dev_rows': len(dev), 'train_mk2': len(tk), 'dev_mk2': len(dk), 'dev_unseen_rows': sum(r['mk2'] not in tk for r in dev),
           'lexicon_exact_train_keys': len(tk & lex), 'lexicon_exact_dev_keys': len(dk & lex), 'lexicon_keys': len(lex), 'syn_sha256': sha(SYN),
           'fold_sizes': [sum(v == f for v in folds.values()) for f in range(5)]}
    (RC2 / 'prep.manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    print(json.dumps(man))


if __name__ == '__main__':
    main()
