"""Name-only coverage audit of the rejected, gold-linked brand catalog.

This does not score predictions or establish source independence. No gold label
is read. Inputs are fixed public/fictional paths; output is outside Git.
"""
from __future__ import annotations

from collections import Counter
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re
import unicodedata

DATA = Path('F:/projects/finance-models-data')
CATALOG = DATA / 'reference/places/raw/chains/v3.1-catpatch3/lookup_brands.json'
PARENTS = DATA / 'synthetic/categorizer-v4.5/merchant_parents.jsonl'
BENCH = DATA / 'bench/bench-v1/cat.jsonl'
SUBSET = Path(__file__).resolve().parents[2] / 'bench/subsets/cat-1k.json'
OUT = DATA / 'public/categorizer-v3-independence-20261029'


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def norm(text: str) -> str:
    text = ''.join(c for c in unicodedata.normalize('NFKD', text.casefold())
                   if not unicodedata.combining(c))
    return ' '.join(re.findall(r'[a-z0-9]+', text))


def main() -> None:
    subset = json.loads(SUBSET.read_text(encoding='utf-8'))
    if sha(BENCH) != subset['parent_sha256']:
        raise ValueError('benchmark parent mismatch')
    ids = {i.split(':', 1)[1] for i in subset['ids']
           if i.startswith('test_unseen_chain:')}
    brands = json.loads(CATALOG.read_text(encoding='utf-8'))
    aliases = sorted({norm(a) for b in brands for a in [b['name'], *b['aliases']]
                      if norm(a)})
    names: Counter[str] = Counter()
    with PARENTS.open(encoding='utf-8') as stream:
        parents = {str(p['id']): p['name'] for p in map(json.loads, stream)
                   if p['split'] == 'test_unseen_chain'}
    found = set()
    for shard in sorted((DATA / 'synthetic/categorizer-v4.5/data/test_unseen_chain').glob('*.jsonl')):
        with shard.open(encoding='utf-8') as stream:
            for row in map(json.loads, stream):
                if row['id'] in ids:
                    names[row.get('merchant_name') or parents[str(row['place_id'])]] += 1
                    found.add(row['id'])
    if found != ids or len(ids) != 250:
        raise ValueError('incomplete 250-row binding')
    matches = []
    for name, count in sorted(names.items()):
        key = norm(name)
        best = max(aliases, key=lambda a: SequenceMatcher(None, key, a, autojunk=False).ratio())
        score = SequenceMatcher(None, key, best, autojunk=False).ratio()
        matches.append(dict(name=name, rows=count, exact=key in aliases,
                            fuzzy_score=score, fuzzy_match=best))
    result = dict(status='REJECTED: NSI/Wikidata already in gold construction',
                  license='BSD-3-Clause AND CC0-1.0', brands=len(brands), aliases=len(aliases),
                  fuzzy_method='max normalized SequenceMatcher ratio >= 0.90; includes exact',
                  rows=250, unique_names=len(names), matches=matches,
                  hashes={str(p): sha(p) for p in (CATALOG, PARENTS, BENCH, SUBSET)},
                  coverage={unit: {kind: sum((m['rows'] if unit == 'rows' else 1)
                             for m in matches if (m['exact'] if kind == 'exact' else m['fuzzy_score'] >= .9))
                             for kind in ('exact', 'fuzzy')} for unit in ('rows', 'unique_names')})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'matches'}, indent=2))


if __name__ == '__main__':
    main()
