"""Measure emitted genuine matcher-link coverage and export lineage by split."""
from __future__ import annotations
import json
import codecs
import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.3-full/batches/pilot-001')


def task_reference_guard() -> dict:
    """Scan all twelve emitted task files without logging any matched content.

    Synthetic merchant_holdout and descriptor_variants metadata are legitimate
    task fields. The unchanged strict LLM export guard separately forbids those
    words in the messages-only serving export.
    """
    forbidden = re.compile(r'private(?:[/\\]|\b)|real-v1|Documents[/\\]+Statements|/srv/finlab-operator|/opt/finlab-r1', re.I)
    manifest_path = ROOT / 'tasks/manifest.json'
    if manifest_path.stat().st_size > 64 * 1024**2:
        raise ValueError('task manifest byte bound')
    manifest = json.loads(manifest_path.read_text())
    files = {}
    total = 0
    for family in ('llm', 'categorizer', 'matcher'):
        for split in ('train', 'val', 'test', 'ood_test'):
            path = ROOT / 'tasks' / family / (split + '.jsonl')
            if path.is_symlink() or not path.resolve().is_relative_to(ROOT) or path.stat().st_size > 8 * 1024**3:
                raise ValueError('task privacy input guard')
            total += path.stat().st_size
            if total > 24 * 1024**3:
                raise ValueError('task privacy total byte bound')
            digest = hashlib.sha256()
            decoder = codecs.getincrementaldecoder('utf-8')('strict')
            tail = ''
            with path.open('rb') as stream:
                while chunk := stream.read(64 * 1024):
                    digest.update(chunk)
                    text = tail + decoder.decode(chunk)
                    if forbidden.search(text):
                        raise ValueError('task private or real reference guard')
                    tail = text[-128:]
                decoder.decode(b'', final=True)
            if manifest['files'][path.relative_to(ROOT / 'tasks').as_posix()]['sha256'] != digest.hexdigest():
                raise ValueError('task privacy manifest hash mismatch')
            files[path.relative_to(ROOT).as_posix()] = digest.hexdigest()
    result = {'pass': True, 'forbidden_reference_matches': 0, 'files': len(files),
              'bytes': total, 'input_sha256': files,
              'scope': 'all LLM, categorizer and matcher task split files; private/real paths and references; legitimate synthetic holdout/variant metadata retained'}
    (ROOT / 'reports/task_reference_guard.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


def main() -> None:
    plan = json.loads((ROOT / 'plan.json').read_text())
    owners = {h['hid']: h['split'] for h in plan['households']}
    links = {hid: set() for hid in owners}
    counts = Counter()
    for path in (ROOT / 'tasks/matcher').glob('*.jsonl'):
        split = path.stem
        with path.open() as stream:
            for line in stream:
                row = json.loads(line)
                hid = row['id'].split('-')[0]
                if owners.get(hid) != split:
                    raise ValueError('emitted matcher household split mismatch')
                counts[split] += 1
                if row['label'] == 'positive':
                    if not row['link_id'].startswith(hid + '-'):
                        raise ValueError('emitted matcher link owner mismatch')
                    links[hid].add(row['link_id'])
    sizes = {hid: len(values) for hid,values in links.items()}
    report = {'households': len(sizes), 'minimum_emitted_genuine_links': min(sizes.values()),
              'households_below_12': {k:v for k,v in sizes.items() if v < 12},
              'pairs_by_split': dict(counts), 'counts': sizes,
              'pass': len(sizes) == 50 and min(sizes.values()) >= 12}
    (ROOT / 'reports/matcher_emitted_links.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k:v for k,v in report.items() if k != 'counts'}))
    privacy = task_reference_guard()
    print(json.dumps({k:v for k,v in privacy.items() if k != 'input_sha256'}))
    if not report['pass']:raise SystemExit(1)


if __name__ == '__main__':
    main()
