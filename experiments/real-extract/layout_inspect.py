"""Inspect ONLY authorized content-free work skeletons; never opens source PDFs."""
import argparse
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('file')
p.add_argument('--pages', default='1,2')
a = p.parse_args()
path = Path(a.file)
if 'skeletons' not in path.parts or path.name == '_vocab.json':
    raise SystemExit(2)
d = json.loads(path.read_text(encoding='utf-8'))
assert d['schema'] == 'content-free-layout-skeleton-v1'
for pg in d['pages']:
    if pg['page'] not in {int(x) for x in a.pages.split(',')}:
        continue
    lines = []
    for w in sorted(pg['words'], key=lambda w: (w['top'], w['x0'])):
        near = next((line for line in reversed(lines[-4:]) if abs(line[0]['top'] - w['top']) < 3), None)
        if near is None:
            lines.append([w])
        else:
            near.append(w)
    for i, line in enumerate(lines):
        line.sort(key=lambda w: w['x0'])
        print(pg['page'], i, round(line[0]['top'], 1), ' | '.join(f"{w['x0']:.0f}:{w['text']}" for w in line))
