"""Build release candidate rc1 (training data for the household categorizer and the matcher).

Plan: planning/plans/2026-11-02-household-memory-and-release.md (B-D1..B-D4, B-G1).

Usage (from F:/projects/flab-main):
  uv run --quiet --extra lab-train --with duckdb python experiments/release/build_rc1.py --verify [--overwrite]

Two parts:
  public/fictional  <data>/release/rc1/                 (fictional + public-licence sources only)
  private           <data>/private/lab/release/rc1/     (household rows, real pairs, real-derived targets; D-009, local only)

Format (B-D3): JSONL UTF-8, '\\n' endings, sort_keys, rows sorted by id, amounts as strings, no timestamps or absolute
paths in hashed content. Large unchanged source shards (> LINK_MIN bytes) are hard links to the source file (same volume,
sources are never modified); a failed link falls back to a recorded path + sha256 reference. Smaller files are copied.
Sorted-by-id applies to files this script writes; linked shards keep their generator order (documented in the datasheet).
--verify builds twice (second build into a scratch directory), compares every output hash and the manifests, removes the
scratch directory. Only allowlisted input paths are opened. stdout is counts and hashes only.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]
DATA = Path('F:/projects/finance-models-data')
RELEASE = 'rc1'
LINK_MIN = 50 * 1024 * 1024
GOLD_SHA_PREFIX = '124f421c'
LABEL_MAP_SHA = '6314e252ae2c287ef70aef82589996ee9df7aad7fb8749cbbbf4df5be183df4f'
GUIDE_SHA = '16c33e58a09d432645a79c6737830d6535522688c1c5cd7628c001ace306156d'
LABELLED_V2_SHA = '9357c2ead02045356e4b29e9d3d0eb60f2b7cb61a1aa57f0d66e61e0ec09cf9a'
TARGETS_SHA = '8061205608106a45fbbdf24dd501bf56ae47c95e4f984437fdb5b7c1cb0fb9ab'
BUILDER_VERSION = 'rc1-builder-1'

RF = 'private/lab/v5/realfull'
V7 = 'v7'
PUB = 'v7/public_ledgers'

HOUSEHOLD_FIELDS = ('id', 'statement_id', 'split', 'account', 'account_type', 'direction', 'date', 'txn_date', 'posted_date',
                    'amount', 'raw_amount', 'currency', 'raw_description', 'merchant_key', 'mk2', 'item', 'gold', 'tier',
                    'needs_user')
LEG_FIELDS = ('id', 'split', 'statement_id', 'account', 'account_type', 'amount', 'raw_amount', 'currency', 'date',
              'txn_date', 'posted_date', 'raw_description')


# ---------------------------------------------------------------- low-level helpers
class Guard:
    """Only allowlisted input paths may be opened; every opened path is recorded."""

    def __init__(self) -> None:
        self.allowed_files: set[str] = set()
        self.allowed_dirs: list[str] = []
        self.opened: set[str] = set()

    def allow_file(self, rel: str) -> None:
        self.allowed_files.add(rel)

    def allow_dir(self, rel: str) -> None:
        self.allowed_dirs.append(rel.rstrip('/') + '/')

    def path(self, rel: str) -> Path:
        ok = rel in self.allowed_files or any(rel.startswith(d) and '/' not in rel[len(d):] for d in self.allowed_dirs)
        if not ok:
            raise PermissionError('input_not_allowlisted:' + rel)
        self.opened.add(rel)
        return DATA / rel


def jdump(obj: object) -> bytes:
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8')


def sha_file(path: Path) -> tuple[str, int, int]:
    """sha256, bytes, row count (newline count; a final unterminated line counts)."""
    h = hashlib.sha256()
    n = size = 0
    last = b'\n'
    with path.open('rb') as fh:
        while chunk := fh.read(8 * 1024 * 1024):
            h.update(chunk)
            n += chunk.count(b'\n')
            size += len(chunk)
            last = chunk[-1:]
    if size and last != b'\n':
        n += 1
    return h.hexdigest(), size, n


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding='utf-8') as fh:
        return [json.loads(line) for line in fh if line.strip()]


class Out:
    """One output part: writes files, records manifest file entries."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.files: dict[str, dict] = {}

    def _dst(self, rel: str) -> Path:
        dst = self.root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            raise FileExistsError(str(dst))
        return dst

    def write_bytes(self, rel: str, data: bytes, rows: int | None = None) -> None:
        self._dst(rel).write_bytes(data)
        self.files[rel] = {'bytes': len(data), 'mode': 'generated', 'rows': rows, 'sha256': sha_bytes(data)}

    def write_rows(self, rel: str, rows: list[dict]) -> None:
        self.write_bytes(rel, b''.join(jdump(r) for r in rows), rows=len(rows))

    def place(self, rel: str, src: Path, src_rel: str) -> None:
        """Copy small files, hard-link large ones; falls back to a reference when linking is impossible."""
        size = src.stat().st_size
        dst = self._dst(rel)
        mode = 'copy'
        if size > LINK_MIN:
            try:
                os.link(src, dst)
                mode = 'hardlink'
            except OSError:
                mode = 'reference'
        if mode == 'copy':
            shutil.copyfile(src, dst)
        if mode == 'reference':
            sha, nbytes, rows = sha_file(src)
            self.files[rel] = {'bytes': nbytes, 'mode': 'reference', 'rows': rows, 'sha256': sha, 'source': src_rel}
            return
        sha, nbytes, rows = sha_file(dst)
        if mode == 'hardlink' and not os.path.samefile(src, dst):
            raise RuntimeError('hardlink_mismatch')
        self.files[rel] = {'bytes': nbytes, 'mode': mode, 'rows': rows if rel.endswith('.jsonl') else None, 'sha256': sha,
                           'source': src_rel}


# ---------------------------------------------------------------- aggregate profiling with duckdb
def duck_group(pattern: str, cols: dict[str, str], group: list[str], where: str = '') -> list[tuple]:
    import duckdb
    spec = ', '.join(f"{k}: '{v}'" for k, v in cols.items())
    q = (f"select {', '.join(group)}, count(*) from read_json('{pattern}', format='newline_delimited', "
         f"columns={{{spec}}}) {where} group by all order by all")
    return duckdb.sql(q).fetchall()


def fmt_counts(rows: list[tuple], keys: list[str]) -> list[dict]:
    return [{**{k: v for k, v in zip(keys, r[:-1])}, 'rows': r[-1]} for r in rows]


# ---------------------------------------------------------------- git / code provenance
def git_head() -> str:
    return subprocess.run(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()


def func_hash(path: Path, names: tuple[str, ...]) -> dict[str, str]:
    src = path.read_text(encoding='utf-8-sig')
    tree = ast.parse(src)
    out: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            out[node.name] = sha_bytes((ast.get_source_segment(src, node) or '').encode('utf-8'))
        elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names for t in node.targets):
            out[node.targets[0].id] = sha_bytes((ast.get_source_segment(src, node) or '').encode('utf-8'))
    missing = set(names) - set(out)
    if missing:
        raise ValueError('symbol_missing:' + ','.join(sorted(missing)))
    return out


# ---------------------------------------------------------------- holdout / work-set (B-D4)
def work_and_holdout_ids(g: Guard) -> tuple[set[str], set[str], dict]:
    """Ids only. real-v1/manifest.jsonl carries split per statement; CSV-only statements use ids '<account>:<cycle>'
    which are derived from the work-only ledger export (every row there has split == 'work')."""
    recs = read_jsonl(g.path('private/real-v1/manifest.jsonl'))
    work = {r['id'] for r in recs if r['split'] == 'work'}
    hold = {r['id'] for r in recs if r['split'] == 'holdout'}
    if {r['split'] for r in recs} - {'work', 'holdout'}:
        raise ValueError('unknown_split_values')
    csv_ids: set[str] = set()
    export_rows = 0
    for acct in ('amex-credit-card', 'tangerine-chequing-01', 'tangerine-chequing-02', 'tangerine-credit-card'):
        for r in read_jsonl(g.path(f'private/lab/work-export/ledger/{acct}.jsonl')):
            if r.get('split') != 'work':
                raise ValueError('work_export_contains_non_work')
            export_rows += 1
            if r.get('statement_id') is None:
                csv_ids.add(f"{r['account']}:{r['cycle_id']}")
    meta = {'manifest_work_ids': len(work), 'manifest_holdout_ids': len(hold), 'csv_derived_work_ids': len(csv_ids),
            'work_export_rows': export_rows}
    return work | csv_ids, hold, meta


# ---------------------------------------------------------------- builders
def build_private(g: Guard, out: Out, work: set[str], hold: set[str], wmeta: dict) -> dict:
    labelled = {r['id']: r for r in read_jsonl(g.path(f'{RF}/labelled-v2.jsonl'))}
    legs = {r['id']: r for r in read_jsonl(g.path(f'{RF}/pair-rows.jsonl'))}
    if set(labelled) != set(legs):
        raise ValueError('labelled_vs_pair_rows_ids')
    # --- holdout assertions on every real row (B-D4)
    if not hold or not work:
        raise AssertionError('holdout_or_work_empty')
    if hold & work:
        raise AssertionError('holdout_work_overlap')
    stm = {r['statement_id'] for r in legs.values()} | {r['statement_id'] for r in labelled.values()}
    if not stm <= work:
        raise AssertionError('real_row_statement_not_in_work_set')
    if stm & hold:
        raise AssertionError('real_row_statement_in_holdout')
    for i, r in labelled.items():
        if r['split'] != legs[i]['split'] or r['statement_id'] != legs[i]['statement_id']:
            raise ValueError('split_or_statement_mismatch')
    # --- household categorizer rows
    rows = []
    for i in sorted(labelled):
        a, b = labelled[i], legs[i]
        row = {**{k: a[k] for k in HOUSEHOLD_FIELDS if k in a}, **{k: b[k] for k in ('date', 'txn_date', 'posted_date', 'amount', 'raw_amount', 'currency')}}
        if not all(k in row for k in HOUSEHOLD_FIELDS) or not isinstance(row['amount'], str):
            raise ValueError('household_row_schema')
        rows.append(row)
    out.write_rows('categorizer/household_rows.jsonl', rows)
    sys.path.insert(0, str(REPO / 'src'))
    from finlab.lab.diagnose import merchant_key_v2
    mk2_mismatch = sum(merchant_key_v2(r['raw_description']) != r['mk2'] for r in rows)
    # --- real pairs
    cands = read_jsonl(g.path(f'{RF}/pair-candidates.jsonl'))
    prior = {r['pair_id']: r for r in read_jsonl(g.path(f'{RF}/pairs-final-v2.jsonl'))}
    gold_path = g.path('private/lab/v7/matchgold/match-gold.json')
    gold_sha = sha_file(gold_path)[0]
    if not gold_sha.startswith(GOLD_SHA_PREFIX):
        raise ValueError('gold_sha_mismatch')
    gold = json.loads(gold_path.read_text(encoding='utf-8'))
    gated = {(a, b): kind for a, b, kind in gold['gated']}
    gated.update({(b, a): kind for (a, b), kind in list(gated.items())})
    if set(prior) != {c['pair_id'] for c in cands}:
        raise ValueError('prior_labels_vs_candidates')
    pair_recs: list[dict] = []
    seen_pairs: set[frozenset] = set()
    for c in sorted(cands, key=lambda c: c['pair_id']):
        p = prior[c['pair_id']]
        k = (c['txn_a'], c['txn_b'])
        pair_recs.append({'pair_id': c['pair_id'], 'txn_a': c['txn_a'], 'txn_b': c['txn_b'], 'kind': c['kind'],
                          'split': c['split'], 'cross_split': c['cross_split'], 'source': 'candidate',
                          'label_prior': p['label'], 'tier_prior': p['tier'],
                          'label_gold': int(k in gated), 'gold_type': gated.get(k)})
        seen_pairs.add(frozenset(k))
    gold_only = 0
    for (a, b), kind in sorted(gated.items()):
        if frozenset((a, b)) in seen_pairs or a > b:
            continue
        seen_pairs.add(frozenset((a, b)))
        sa, sb = legs[a]['split'], legs[b]['split']
        pair_recs.append({'pair_id': f'{a}|{b}', 'txn_a': a, 'txn_b': b, 'kind': 'gold_only',
                          'split': 'dev' if 'dev' in (sa, sb) else sa, 'cross_split': sa != sb, 'source': 'gold_only',
                          'label_prior': None, 'tier_prior': None, 'label_gold': 1, 'gold_type': kind})
        gold_only += 1
    pair_recs.sort(key=lambda r: r['pair_id'])
    out.write_rows('matcher/real_pairs.jsonl', pair_recs)
    # --- one_sided / refund records
    other: list[dict] = []
    for t in gold['one_sided']:
        other.append({'record_type': 'one_sided', 'txn_a': t, 'txn_b': None, 'split': legs[t]['split']})
    for kind in ('refund_agreed', 'refund_disputed'):
        for a, b in gold[kind]:
            other.append({'record_type': kind, 'txn_a': a, 'txn_b': b,
                          'split': 'dev' if 'dev' in (legs[a]['split'], legs[b]['split']) else legs[a]['split']})
    other.sort(key=lambda r: (r['record_type'], r['txn_a'], r['txn_b'] or ''))
    out.write_rows('matcher/real_other_records.jsonl', other)
    # --- both legs of every record are in the work set (B-D4)
    need: set[str] = set()
    for r in pair_recs:
        need |= {r['txn_a'], r['txn_b']}
    for r in other:
        need |= {r['txn_a']} | ({r['txn_b']} if r['txn_b'] else set())
    if not need <= set(legs):
        raise AssertionError('record_leg_missing_from_pair_rows')
    for t in need:
        if legs[t]['statement_id'] not in work or legs[t]['statement_id'] in hold:
            raise AssertionError('record_leg_statement_not_in_work_set')
    out.write_rows('matcher/real_leg_rows.jsonl', [{k: legs[t][k] for k in LEG_FIELDS} for t in sorted(need)])
    # --- real-derived v7 fitting targets (private only)
    for name in ('receipt-targets-full.json', 'ledger-targets.json'):
        out.place(f'targets/{name}', g.path(f'private/lab/v7/{name}'), f'private/lab/v7/{name}')
    if out.files['targets/ledger-targets.json']['sha256'] != TARGETS_SHA:
        raise ValueError('targets_sha_mismatch')
    counts = {
        'household_rows': {'total': len(rows), 'by_split': dict(sorted(Counter(r['split'] for r in rows).items())),
                           'by_tier': dict(sorted(Counter(f"{r['split']}:{r['tier']}" for r in rows).items())),
                           'needs_user': sum(r['needs_user'] for r in rows), 'statements': len({r['statement_id'] for r in rows}),
                           'categories': len({r['gold'] for r in rows}), 'items': len({r['item'] for r in rows}),
                           'mk2_recompute_mismatch': mk2_mismatch},
        'real_pairs': {'total': len(pair_recs), 'candidates': len(cands), 'gold_only': gold_only,
                       'by_split': dict(sorted(Counter(r['split'] for r in pair_recs).items())),
                       'by_kind': dict(sorted(Counter(r['kind'] for r in pair_recs).items())),
                       'cross_split': sum(r['cross_split'] for r in pair_recs),
                       'label_gold_positive': sum(r['label_gold'] for r in pair_recs),
                       'label_prior_positive': sum((r['label_prior'] or 0) for r in pair_recs),
                       'gold_types': dict(sorted(Counter(r['gold_type'] for r in pair_recs if r['gold_type']).items())),
                       'prior_vs_gold_disagree': sum(1 for r in pair_recs
                                                     if r['label_prior'] is not None and r['label_prior'] != r['label_gold'])},
        'real_other_records': {'by_type_split': dict(sorted(Counter(f"{r['record_type']}:{r['split']}" for r in other).items()))},
        'real_leg_rows': len(need),
    }
    inputs = {name: {'path': p, 'sha256': sha_file(g.path(p))[0]} for name, p in (
        ('household_labelled_v2', f'{RF}/labelled-v2.jsonl'), ('pair_rows', f'{RF}/pair-rows.jsonl'),
        ('pair_candidates', f'{RF}/pair-candidates.jsonl'), ('pairs_final_v2', f'{RF}/pairs-final-v2.jsonl'),
        ('match_gold', 'private/lab/v7/matchgold/match-gold.json'), ('receipt_v2', f'{RF}/receipt-v2.json'),
        ('receipt_targets_full', 'private/lab/v7/receipt-targets-full.json'),
        ('ledger_targets', 'private/lab/v7/ledger-targets.json'))}
    inputs['real_v1_manifest_ids_only'] = {'path': 'private/real-v1/manifest.jsonl', 'fields_read': ['id', 'split'],
                                           'sha256': sha_file(g.path('private/real-v1/manifest.jsonl'))[0]}
    inputs['work_export_ledger_statement_ids_only'] = {'path': 'private/lab/work-export/ledger/*.jsonl',
                                                       'fields_read': ['statement_id', 'account', 'cycle_id', 'split']}
    if inputs['household_labelled_v2']['sha256'] != LABELLED_V2_SHA:
        raise ValueError('labelled_v2_sha_mismatch')
    receipt_v2 = json.loads(g.path(f'{RF}/receipt-v2.json').read_text(encoding='utf-8'))
    if receipt_v2['labelled_v2_sha256'] != LABELLED_V2_SHA:
        raise ValueError('receipt_v2_sha_mismatch')
    holdout = {'checked': True, 'holdout_ids': len(hold), 'work_ids': len(work), **wmeta, 'overlap': 0,
               'real_row_statements': len(stm), 'real_rows_in_work_set': len(rows), 'real_rows_in_holdout': 0,
               'record_leg_txns_checked': len(need), 'record_leg_txns_outside_work_set': 0,
               'csv_only_statement_ids_in_rows': len([s for s in stm if not re.fullmatch('[0-9a-f]{12}', s)]),
               'split_metadata': 'private/real-v1/manifest.jsonl (ids and split only; no holdout row data opened)'}
    return {'counts': counts, 'inputs': inputs, 'holdout': holdout}


def link_dir(out: Out, g: Guard, src_dir: str, dst_dir: str) -> None:
    g.allow_dir(src_dir)
    for p in sorted((DATA / src_dir).glob('*.jsonl')):
        rel = f'{src_dir}/{p.name}'
        out.place(f'{dst_dir}/{p.name}', g.path(rel), rel)


def build_public(g: Guard, out: Out) -> dict:
    counts: dict = {}
    # ---------------- v7 full synthetic (categorizer ledgers + matcher candidate pairs / pair groups in rows)
    link_dir(out, g, f'{V7}/full/rows', 'categorizer/v7_full/rows')
    link_dir(out, g, f'{V7}/full/pairs', 'matcher/v7_full/candidate_pairs')
    for name in ('ledgers.jsonl', 'receipt.json', 'check_report.json'):
        rel = f'{V7}/full/{name}'
        g.allow_file(rel)
        out.place(f'categorizer/v7_full/{name}', g.path(rel), rel)
    led = read_jsonl(g.path(f'{V7}/full/ledgers.jsonl'))
    rows_pat = f'{DATA}/{V7}/full/rows/*.jsonl'.replace('\\', '/')
    pairs_pat = f'{DATA}/{V7}/full/pairs/*.jsonl'.replace('\\', '/')
    by_split = duck_group(rows_pat, {'split': 'VARCHAR'}, ['split'])
    groups = duck_group(rows_pat, {'split': 'VARCHAR', 'pair_type': 'VARCHAR', 'pair_group_id': 'VARCHAR'},
                        ['split', 'pair_type'], where='where pair_group_id is not null')
    cpairs = duck_group(pairs_pat, {'split': 'VARCHAR', 'label': 'BOOLEAN', 'hard_decoy': 'BOOLEAN'},
                        ['split', 'label', 'hard_decoy'])
    counts['v7_full'] = {
        'ledgers': {'total': len(led), 'dropout_copies': len([r for r in led if r.get('parent')]),
                    'by_split': dict(sorted(Counter(r['split'] for r in led).items())),
                    'by_kind': dict(sorted(Counter(r['kind'] for r in led).items()))},
        'rows_by_split': {r[0]: r[1] for r in by_split},
        'rows_total': sum(r[1] for r in by_split),
        'pair_group_leg_rows_by_split_type': fmt_counts(groups, ['split', 'pair_type']),
        'candidate_pairs_by_split_label_harddecoy': fmt_counts(cpairs, ['split', 'label', 'hard_decoy']),
        'candidate_pairs_total': sum(r[-1] for r in cpairs)}
    # ---------------- public ledgers (A/DC base, F = fresh, F2 = fresh2)
    counts['public_ledgers'] = {}
    for base, tag in ((PUB, 'A_DC'), (f'{PUB}/fresh', 'F'), (f'{PUB}/fresh2', 'F2')):
        link_dir(out, g, f'{base}/rows', f'categorizer/public_ledgers/{tag}/rows')
        for name in ('ledgers.jsonl', 'receipt.json'):
            rel = f'{base}/{name}'
            g.allow_file(rel)
            out.place(f'categorizer/public_ledgers/{tag}/{name}', g.path(rel), rel)
        by = duck_group(f'{DATA}/{base}/rows/*.jsonl'.replace('\\', '/'),
                        {'source': 'VARCHAR', 'split': 'VARCHAR', 'licence': 'VARCHAR', 'guide_mappable': 'BOOLEAN'},
                        ['source', 'split', 'licence', 'guide_mappable'])
        leds = read_jsonl(g.path(f'{base}/ledgers.jsonl'))
        counts['public_ledgers'][tag] = {
            'ledgers': len(leds), 'rows_total': sum(r[-1] for r in by),
            'rows_by_source_split_licence_mappable': fmt_counts(by, ['source', 'split', 'licence', 'guide_mappable'])}
    lm = REPO / 'experiments/public_ledgers/label_map.yaml'
    if sha_file(lm)[0] != LABEL_MAP_SHA:
        raise ValueError('label_map_sha_mismatch')
    out.place('categorizer/label_map.yaml', lm, 'experiments/public_ledgers/label_map.yaml')
    guide = REPO / 'docs/category-guide.md'
    if sha_file(guide)[0] != GUIDE_SHA:
        raise ValueError('guide_sha_mismatch')
    out.place('categorizer/taxonomy/category-guide.md', guide, 'docs/category-guide.md')
    for name in ('taxonomy_v2.yaml', 'taxonomy_v2.md'):
        out.place(f'categorizer/taxonomy/{name}', REPO / 'docs/taxonomy' / name, f'docs/taxonomy/{name}')
    # ---------------- v5 synthetic matcher pairs (69,040) + leg rows
    sdir = 'v5/synthetic-i2'
    for rel in (f'{sdir}/matcher/pairs.jsonl', f'{sdir}/categorizer/train.jsonl', f'{sdir}/categorizer/val.jsonl', f'{sdir}/receipt.json'):
        g.allow_file(rel)
    pairs = read_jsonl(g.path(f'{sdir}/matcher/pairs.jsonl'))
    pairs.sort(key=lambda r: (r['group'], r['left'], r['right'], r['kind']))
    need = {p['left'] for p in pairs} | {p['right'] for p in pairs}
    legs: dict[str, dict] = {}
    for name in ('train.jsonl', 'val.jsonl'):
        with g.path(f'{sdir}/categorizer/{name}').open(encoding='utf-8') as fh:
            for line in fh:
                if line.strip():
                    d = json.loads(line)
                    if d['id'] in need:
                        legs[d['id']] = d
    if set(legs) != need:
        raise ValueError('synthetic_pair_leg_missing')
    out.write_rows('matcher/v5_synthetic/pairs.jsonl', pairs)
    out.write_rows('matcher/v5_synthetic/leg_rows.jsonl', [legs[i] for i in sorted(legs)])
    out.place('matcher/v5_synthetic/receipt.json', g.path(f'{sdir}/receipt.json'), f'{sdir}/receipt.json')
    counts['v5_synthetic_pairs'] = {
        'pairs': len(pairs), 'positive': sum(p['label'] for p in pairs), 'groups': len({p['group'] for p in pairs}),
        'leg_rows': len(legs), 'by_split_label': dict(sorted(Counter(f"{p['split']}:{p['label']}" for p in pairs).items())),
        'by_kind': dict(sorted(Counter(p['kind'] for p in pairs).items()))}
    mk = func_hash(REPO / 'src/finlab/lab/diagnose.py', ('merchant_key_v2', 'NEVER_MERGE'))
    mk['review.merchant_key'] = func_hash(REPO / 'src/finlab/lab/review/__init__.py', ('merchant_key',))['merchant_key']
    return {'counts': counts, 'merchant_key_v2': {'function_sha256': mk, 'file': 'src/finlab/lab/diagnose.py',
                                                    'file_sha256': sha_file(REPO / 'src/finlab/lab/diagnose.py')[0]}}


PERMISSIONS = {
    'household_statements_and_derivatives': {
        'part': 'private', 'access': 'user-owned, local only (D-009)', 'training': 'local training only; never uploaded',
        'redistribution': 'no (separate decision required for any upload)',
        'basis': 'D-009; labels are Claude-policy labels, user-confirmed where the tier says so'},
    'real_pairs_and_gold': {
        'part': 'private', 'access': 'local only (D-009)', 'training': 'local only', 'redistribution': 'no',
        'basis': 'model-labelled match gold (2 Sonnet passes), not human-reviewed; 4 prior pair labels user-confirmed'},
    'real_derived_v7_targets': {
        'part': 'private', 'access': 'local only (D-009)', 'training': 'consumed by the simulator only',
        'redistribution': 'no; sha256 recorded in the public manifest', 'basis': 'aggregates derived from household statements'},
    'delaware_state_cards': {
        'part': 'public', 'access': 'public', 'training': 'allowed', 'redistribution': 'allowed',
        'basis': 'Public Domain (data.delaware.gov); ledgers A, F, F2'},
    'dc_purchase_cards': {
        'part': 'public', 'access': 'public', 'training': 'allowed', 'redistribution': 'allowed with attribution',
        'basis': 'CC BY 4.0 (DC Office of Contracting and Procurement); attribution: "Contains data from the DC Office of '
                 'Contracting and Procurement purchase card data, CC BY 4.0"; ledgers DC (test_dc, dc_audit1, dc_audit2)'},
    'overture_places': {
        'part': 'upstream of v7 full', 'access': 'public', 'training': 'per-theme licence of release 2026-10-21.0',
        'redistribution': 'not redistributed as such; names enter v7 full only as merchant pools of fictional ledgers',
        'basis': 'Overture Maps release 2026-10-21.0 per-theme licence; terms not re-verified here'},
    'claude_written_lexicon': {
        'part': 'upstream of v7 full and v5 synthetic', 'access': 'project-authored', 'training': 'allowed',
        'redistribution': 'project decision', 'basis': 'Claude-written merchant lexicon (experiments/v5/lexicon)'},
    'v7_full_synthetic': {
        'part': 'public/fictional', 'access': 'generated', 'training': 'allowed',
        'redistribution': 'project decision (D-009 covers private rows, not fictional ones)',
        'basis': 'fictional, informed by real aggregates (targets private); simulator v7-sim-1, seed 7'},
    'v5_synthetic_pairs': {
        'part': 'public/fictional', 'access': 'generated', 'training': 'allowed', 'redistribution': 'project decision',
        'basis': 'fictional (v5 synthetic-i2 generator)'},
}


def render_datasheet(pub: dict, priv: dict) -> str:
    pc, vc = pub['counts'], priv['counts']
    L: list[str] = []
    A = L.append
    A('# Release candidate rc1: datasheet')
    A('')
    A('Counts, schema and permission states only. No descriptions, merchants, amounts or dates appear here.')
    A(f"Builder: `experiments/release/build_rc1.py` ({BUILDER_VERSION}); plan `planning/plans/2026-11-02-household-memory-and-release.md`.")
    A(f"Source commit: `{pub['source_commit']}`. Rows are JSONL UTF-8, `\\n` endings, sort_keys; amounts are strings.")
    A('Large source shards are hard links to the unmodified source file (same volume); files written by the builder are sorted by id.')
    A('')
    A('## Parts')
    A('')
    A('| part | location | content |')
    A('| --- | --- | --- |')
    A('| public/fictional | `F:/projects/finance-models-data/release/rc1/` | v7 full synthetic, public ledgers (A/DC, F, F2), v5 synthetic pairs, label map, taxonomy |')
    A('| private | `F:/projects/finance-models-data/private/lab/release/rc1/` | household rows, real pairs and gold, real-derived targets (local only, D-009) |')
    A('')
    A('## Categorizer, private (household)')
    h = vc['household_rows']
    A('')
    A(f"- Rows {h['total']} in {h['statements']} statements; by split {h['by_split']}; needs_user {h['needs_user']}; categories {h['categories']}; label items {h['items']}.")
    A(f"- Tiers (split:tier): {h['by_tier']}.")
    A(f"- `merchant_key_v2` recomputed against stored `mk2`: {h['mk2_recompute_mismatch']} mismatches.")
    A('- Schema: `' + '`, `'.join(HOUSEHOLD_FIELDS) + '`.')
    A(f"- Labelled file `labelled-v2.jsonl` sha256 `{LABELLED_V2_SHA}` (morning answers applied; receipt-v2 verified).")
    A(f"- `merchant_key_v2` code hashes: {pub['merchant_key_v2']['function_sha256']}.")
    A('')
    A('## Categorizer, public/fictional')
    A('')
    f = pc['v7_full']
    A(f"- v7 full: {f['ledgers']['total']} ledgers ({f['ledgers']['dropout_copies']} dropout copies), by split {f['ledgers']['by_split']}, by kind {f['ledgers']['by_kind']}; "
      f"{f['rows_total']} rows, by split {f['rows_by_split']}. Ledger features are recomputable (`experiments/v7/ledger_features.py`, v7-features-2) and not shipped.")
    A('- v7 row schema: `account_id, account_type, amount, archetype, biz_class, category, currency, decoy_of, ev, guide_mappable, ledger_id, pair_delta, pair_group_id, pair_legs, pair_type, payee_id, personal, posted_date, profile, raw_description, refund_of, reversal_of, row_id, split, stream_id`.')
    for tag, d in pc['public_ledgers'].items():
        A(f"- Public ledgers {tag}: {d['ledgers']} ledgers, {d['rows_total']} rows. Source/split/mappable: "
          + '; '.join(f"{r['source']}/{r['split']}/{'mappable' if r['guide_mappable'] else 'unmappable'}={r['rows']}"
                      for r in d['rows_by_source_split_licence_mappable']) + '.')
    A('- Public row schema: `account_id, account_type, amount, biz_class, category, currency, guide_mappable, label_source, ledger_id, licence, mk2, payee_group, posted_date, raw_description, row_id, seen*, source, split, src_label, src_row_hash, unit, window` (+ `f_new` in F and F2).')
    A(f"- Label map `public-map-1` sha256 `{LABEL_MAP_SHA}` (frozen). Spent tests: F2 and DC (test_dc, dc_audit1, dc_audit2).")
    A(f"- Taxonomy: `category-guide.md` (sha256 `{GUIDE_SHA}`), `taxonomy_v2.yaml`, `taxonomy_v2.md`.")
    A('')
    A('## Matcher, private (household)')
    r = vc['real_pairs']
    A('')
    A(f"- Pair records {r['total']} ({r['candidates']} candidates + {r['gold_only']} gold-only); by split {r['by_split']}; by kind {r['by_kind']}; cross-split {r['cross_split']}.")
    A(f"- Gold positives {r['label_gold_positive']} (types {r['gold_types']}); prior positives {r['label_prior_positive']}; prior-vs-gold disagreements {r['prior_vs_gold_disagree']}. Gold sha256 prefix `{GOLD_SHA_PREFIX}`; model-labelled, not human-reviewed.")
    A(f"- One-sided and refund records (type:split): {vc['real_other_records']['by_type_split']}. Leg rows (union of all record legs): {vc['real_leg_rows']}.")
    A('- Pair schema: `pair_id, txn_a, txn_b, kind, split, cross_split, source, label_prior, tier_prior, label_gold, gold_type`; other-record schema: `record_type, txn_a, txn_b, split`; leg-row schema: `' + '`, `'.join(LEG_FIELDS) + '`.')
    A('')
    A('## Matcher, fictional')
    A('')
    s = pc['v5_synthetic_pairs']
    A(f"- v5 synthetic pairs: {s['pairs']} ({s['positive']} positive, {s['groups']} groups, {s['leg_rows']} leg rows); split:label {s['by_split_label']}; by kind {s['by_kind']}. Schema `group, kind, label, left, right, split`.")
    A(f"- v7 full candidate pairs: {f['candidate_pairs_total']} (schema `candidate_types, decoy, delta, hard_decoy, label, lag_days, ledger_id, left, pair_type, right, same_account, split`); pair groups live in the rows (`pair_group_id`, `pair_type`, `pair_legs`).")
    A('- v7 full pair-group leg rows by split/type: ' + '; '.join(f"{x['split']}/{x['pair_type']}={x['rows']}" for x in f['pair_group_leg_rows_by_split_type']) + '.')
    A('- v7 full candidate pairs by split/label/hard_decoy: ' + '; '.join(f"{x['split']}/{int(x['label'])}/{int(x['hard_decoy'])}={x['rows']}" for x in f['candidate_pairs_by_split_label_harddecoy']) + '.')
    A('')
    A('## Private-only: real-derived fitting targets')
    A('')
    A(f"- `targets/ledger-targets.json` sha256 `{TARGETS_SHA}`; `targets/receipt-targets-full.json` hash is in the private manifest.")
    A('')
    A('## Permission states')
    A('')
    A('| source | part | access | training | redistribution | basis |')
    A('| --- | --- | --- | --- | --- | --- |')
    for k, v in PERMISSIONS.items():
        A(f"| {k} | {v['part']} | {v['access']} | {v['training']} | {v['redistribution']} | {v['basis']} |")
    A('')
    A('Access, training and redistribution are separate states. Anything marked project decision or not re-verified needs an explicit decision before use outside this machine. Nothing here authorizes an upload.')
    A('')
    A('## Holdout check (B-D4)')
    A('')
    ho = priv['holdout']
    A(f"- Holdout statement ids {ho['holdout_ids']} (non-empty), work ids {ho['work_ids']} (manifest {ho['manifest_work_ids']} + CSV-derived {ho['csv_derived_work_ids']}); overlap {ho['overlap']}.")
    A(f"- Real rows in work set {ho['real_rows_in_work_set']} of {vc['household_rows']['total']}; in holdout {ho['real_rows_in_holdout']}. Record-leg transactions checked {ho['record_leg_txns_checked']}, outside work set {ho['record_leg_txns_outside_work_set']}.")
    A('')
    A('## Verification state')
    A('')
    A('Built locally by the builder with hash comparison of two builds and the holdout assertions above. This is not a model result; label quality is as stated in the sections above.')
    A('')
    return '\n'.join(L)


def finalize(out: Out, name: str, extra: dict) -> str:
    man = {'schema': 'release-manifest-1', 'release': RELEASE, 'part': name, 'builder': BUILDER_VERSION,
           'files': dict(sorted(out.files.items())), **extra}
    data = json.dumps(man, sort_keys=True, ensure_ascii=False, indent=1).encode('utf-8') + b'\n'
    (out.root / 'manifest.json').write_bytes(data)
    return sha_bytes(data)


def build_once(pub_root: Path, priv_root: Path, commit: str, docs_copy: Path | None) -> dict:
    g = Guard()
    for rel in ('private/real-v1/manifest.jsonl', f'{RF}/labelled-v2.jsonl', f'{RF}/pair-rows.jsonl', f'{RF}/pair-candidates.jsonl',
                f'{RF}/pairs-final-v2.jsonl', f'{RF}/receipt-v2.json', 'private/lab/v7/matchgold/match-gold.json',
                'private/lab/v7/receipt-targets-full.json', 'private/lab/v7/ledger-targets.json',
                *(f'private/lab/work-export/ledger/{a}.jsonl' for a in ('amex-credit-card', 'tangerine-chequing-01',
                                                                          'tangerine-chequing-02', 'tangerine-credit-card'))):
        g.allow_file(rel)
    work, hold, wmeta = work_and_holdout_ids(g)
    priv_out, pub_out = Out(priv_root), Out(pub_root)
    priv = build_private(g, priv_out, work, hold, wmeta)
    pub = build_public(g, pub_out)
    pub['source_commit'] = commit
    code = {p: sha_file(REPO / p)[0] for p in ('experiments/release/build_rc1.py', 'experiments/v7/export.py', 'experiments/v7/simulate.py',
                                                 'experiments/public_ledgers/build.py', 'experiments/public_ledgers/fresh.py',
                                                 'experiments/v5/realfull_match2.py')}
    priv_manifest_sha = finalize(priv_out, 'private', {
        'source_commit': commit, 'inputs': priv['inputs'], 'counts': priv['counts'], 'holdout': priv['holdout'],
        'permissions': {k: v for k, v in PERMISSIONS.items() if v['part'] == 'private'},
        'merchant_key_v2': pub['merchant_key_v2'],
        'input_paths_opened': sorted(p for p in g.opened if p.startswith('private/')),
        'note': 'PRIVATE: local only (D-009). Never copy to the public part, Notion, or any upload.'})
    sheet = render_datasheet(pub, priv).encode('utf-8')
    pub_out.write_bytes('DATASHEET.md', sheet)
    pub_manifest_sha = finalize(pub_out, 'public', {
        'source_commit': commit, 'code_sha256': code, 'counts': pub['counts'], 'merchant_key_v2': pub['merchant_key_v2'],
        'permissions': {k: v for k, v in PERMISSIONS.items() if v['part'] != 'private'},
        'private_sources_listed': sorted(k for k, v in PERMISSIONS.items() if v['part'] == 'private'),
        'private_part': {'manifest_sha256': priv_manifest_sha, 'real_derived_targets_sha256': TARGETS_SHA,
                         'note': 'private rows are never in this part'},
        'label_map_sha256': LABEL_MAP_SHA, 'category_guide_sha256': GUIDE_SHA,
        'spent_tests': {'F2': 'public ledgers fresh2', 'DC': 'test_dc, dc_audit1, dc_audit2'},
        'input_path_allowlist': sorted(g.allowed_files) + [d + '*.jsonl' for d in sorted(g.allowed_dirs)],
        'input_paths_opened': sorted(p for p in g.opened if not p.startswith('private/')),
        'link_policy': f'files > {LINK_MIN} bytes are hard links to the unmodified source files; others are copies'})
    if docs_copy is not None:
        docs_copy.write_bytes(sheet)
    return {'pub_manifest': pub_manifest_sha, 'priv_manifest': priv_manifest_sha, 'pub': pub_out.files, 'priv': priv_out.files,
            'datasheet': sha_bytes(sheet), 'holdout': priv['holdout'], 'counts': {'pub': pub['counts'], 'priv': priv['counts']}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--overwrite', action='store_true')
    ap.add_argument('--verify', action='store_true', help='build a second time into a scratch directory and compare hashes')
    ap.add_argument('--docs-copy', type=Path, default=REPO / 'docs/datasets/rc1.md')
    a = ap.parse_args()
    pub_root = DATA / 'release' / RELEASE
    priv_root = DATA / 'private/lab/release' / RELEASE
    commit = git_head()
    for root in (pub_root, priv_root):
        if root.exists():
            if not a.overwrite:
                raise SystemExit('exists_use_overwrite:' + root.name)
            shutil.rmtree(root)
    a.docs_copy.parent.mkdir(parents=True, exist_ok=True)
    first = build_once(pub_root, priv_root, commit, a.docs_copy)
    report = {'public_manifest_sha256': first['pub_manifest'], 'private_manifest_sha256': first['priv_manifest'],
              'datasheet_sha256': first['datasheet'], 'holdout': first['holdout']}
    if a.verify:
        sp, sv = DATA / 'release' / f'_verify-{RELEASE}', DATA / 'private/lab/release' / f'_verify-{RELEASE}'
        for root in (sp, sv):
            if root.exists():
                shutil.rmtree(root)
        try:
            second = build_once(sp, sv, commit, None)
        finally:
            pass
        same_files = all(first[k].keys() == second[k].keys() and all(first[k][f]['sha256'] == second[k][f]['sha256'] for f in first[k])
                         for k in ('pub', 'priv'))
        ident = (same_files and first['pub_manifest'] == second['pub_manifest'] and first['priv_manifest'] == second['priv_manifest']
                 and first['datasheet'] == second['datasheet'])
        report['determinism'] = {'identical': ident, 'files_compared': len(first['pub']) + len(first['priv']),
                                 'second_public_manifest_sha256': second['pub_manifest'],
                                 'second_private_manifest_sha256': second['priv_manifest']}
        for root in (sp, sv):
            shutil.rmtree(root)
        if not ident:
            print(json.dumps(report, indent=1))
            raise SystemExit('determinism_failed')
    pf = first['pub']
    report['sizes'] = {'public_logical_bytes': sum(f['bytes'] for f in pf.values()),
                       'public_copied_or_generated_bytes': sum(f['bytes'] for f in pf.values() if f['mode'] in ('copy', 'generated')),
                       'public_hardlinked_bytes': sum(f['bytes'] for f in pf.values() if f['mode'] == 'hardlink'),
                       'private_bytes': sum(f['bytes'] for f in first['priv'].values())}
    report['modes'] = dict(Counter(f['mode'] for f in pf.values()))
    print(json.dumps(report, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
