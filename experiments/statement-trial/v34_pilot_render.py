"""Render the frozen fictional v3 pilot; never access private runtime inputs.

WSL: cd ~/statement-trial && .venv/bin/python -I CODE/pilot_render.py
Two fork workers plus this coordinator are the maximum of three processes.
Receipts commit a document only after atomic publication of all its artifacts.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import ctypes
import fcntl
import gc
import hashlib
import json
import logging
import multiprocessing
import os
import random
import re
import resource
import sys
import tempfile
import time
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit
from urllib.request import url2pathname

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
VERSION = 'pilot-render-3'
SYNTHETIC = Path('/mnt/f/projects/finance-models-data/synthetic')
DEFAULT_ROOT = SYNTHETIC / 'v3-pilot'
REAL = frozenset(('amex_cc', 'tangerine_cc', 'tangerine_chq'))
MAX_PAGES = 32
MAX_PIXELS_PAGE = 6_400_000
MAX_PIXELS_TOTAL = 96_000_000
MAX_BYTES = 80 * 1024 * 1024
MAX_TRUTH_BYTES = 2 * 1024 * 1024
FONT_DIR = Path.home() / 'statement-trial/fonts'
DEBT = frozenset(('credit_card', 'line_of_credit', 'heloc'))


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def object_hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     allow_nan=False).encode()).hexdigest()


def seed_for(*parts: Any) -> int:
    return int(object_hash(list(parts))[:16], 16)


def statement_capture(t: dict[str, Any], plan: dict[str, Any]) -> str:
    """Seeded statement draw targeting 30% of all statements, including CSV-only.

    CSV-only statements cannot have a capture. Adjust the eligible probability
    for their share; account capture assignments remain diversity priors only.
    """
    if t['csv_only']:
        return 'none'
    if 'render_pdf_ids' in plan:
        rendered = plan.get('_render_pdf_set')
        if rendered is None:
            rendered = plan['_render_pdf_set'] = set(plan['render_pdf_ids'])
        if t['id'] not in rendered:
            return 'none'
        rng = random.Random(seed_for(plan['seed'], 'full-capture', t['id']))
        return rng.choice(('scan', 'photo', 'fax', 'rotated')) if rng.random() < .30 else 'none'
    documents = plan['documents']
    eligible = sum(not d['csv_only'] for d in documents)
    probability = min(1., .30 * len(documents) / max(1, eligible))
    rng = random.Random(seed_for(plan['seed'], 'statement-capture-v2', t['id']))
    return rng.choice(('scan', 'photo', 'fax', 'rotated')) if rng.random() < probability else 'none'


def safe_root(root: Path) -> Path:
    root = root.resolve()
    if root == SYNTHETIC.resolve() or not root.is_relative_to(SYNTHETIC.resolve()):
        raise ValueError('outputs and inputs must be inside synthetic/ only')
    if not root.relative_to(SYNTHETIC.resolve()).parts[0].startswith('v3.4'):
        raise ValueError('v32_renderer_output_only')
    return root


def capture_ocr_noise_ids(plan: dict[str, Any]) -> list[str]:
    """An explicit 0.5% capture-only simulated OCR transcript edge."""
    captured = [d['id'] for d in plan['documents'] if statement_capture(d, plan) != 'none']
    return sorted(captured, key=lambda identity: seed_for(plan['seed'], 'capture-ocr-edge', identity))[:len(captured) // 200]


@lru_cache(maxsize=512)
def resolved_directory(path: Path) -> Path:
    return path.resolve()


def confined(root: Path, relative: str) -> Path:
    candidate = root / relative
    path = resolved_directory(candidate.parent) / candidate.name
    if not path.is_relative_to(resolved_directory(root)) or path.is_symlink():
        raise ValueError('path escapes synthetic pilot')
    return path


@lru_cache(maxsize=4)
def plan_hash(root: Path) -> str:
    return sha(root / 'plan.json')


def load_truth(path: Path, root: Path) -> dict[str, Any]:
    confined(root, path.relative_to(root).as_posix())
    if path.stat().st_size > MAX_TRUTH_BYTES:
        raise ValueError('truth byte bound')
    t = json.loads(path.read_text(encoding='utf-8'))
    if t.get('schema') != 'statement-truth-3' or t.get('fictional') is not True:
        raise ValueError('requires fictional statement-truth-3')
    for key in ('id', 'split', 'household', 'layout_family'):
        if not re.fullmatch(r'[a-zA-Z0-9_-]{1,100}', t[key]):
            raise ValueError('unsafe identity')
    if t['split'] not in ('train', 'val', 'test', 'ood_test'):
        raise ValueError('unknown split')
    if sum(len(a['rows']) for a in t.get('accounts', [t])) > 1000:
        raise ValueError('truth row bound')
    return t


def inventory(root: Path) -> list[Path]:
    paths = sorted((root / 'statements').glob('*/*.truth.json'))
    if not paths or len(paths) > 200_000:
        raise ValueError('truth inventory bound')
    plan = json.loads((root / 'plan.json').read_text(encoding='utf-8'))
    ids = {p.name.removesuffix('.truth.json') for p in paths}
    if ids != {d['id'] for d in plan['documents']} or len(ids) != len(paths):
        raise ValueError('plan document inventory differs from truths')
    return paths


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.receipt-', delete=False) as f:
        temp = Path(f.name)
    try:
        write_json(temp, value)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def setup_fonts() -> None:
    """Pin fontconfig to the existing local font directory, excluding system fonts."""
    for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
        os.environ[name] = '1'
    # The file contains only this fixed local directory, no config includes.
    config = Path(tempfile.gettempdir()) / 'finlab-pilot-fonts.conf'
    from xml.sax.saxutils import escape
    body = ('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">'
            '<fontconfig><dir>' + escape(str(FONT_DIR)) + '</dir><cachedir>' +
            escape(str(Path.home() / '.cache/fontconfig')) + '</cachedir></fontconfig>')
    if not config.exists() or config.read_text(encoding='utf-8') != body:
        atomic = config.with_suffix(f'.{os.getpid()}.tmp')
        atomic.write_text(body, encoding='utf-8')
        os.replace(atomic, config)
    os.environ['FONTCONFIG_FILE'] = str(config)


@lru_cache(maxsize=1)
def font_allowlist() -> frozenset[Path]:
    import fonts
    names = {n for regular, bold, _ in fonts.FONTS.values() for n in (regular, bold)}
    names.update(('OpenSans-Light.ttf', 'OpenSans-Semibold.ttf', 'NotoSerif-Italic.ttf',
                  'NotoSerif-BoldItalic.ttf', 'P052-Italic.otf'))
    paths = frozenset((FONT_DIR / n).resolve() for n in names)
    if any(not p.is_relative_to(FONT_DIR.resolve()) or not p.is_file() for p in paths):
        raise ValueError('missing or escaped allowlisted font')
    return paths


def closed_fetcher(url: str, *args: Any, **kwargs: Any) -> dict[str, Any]:
    """Exact local file allowlist. No data URLs, network, redirects or other assets."""
    from weasyprint import default_url_fetcher
    parts = urlsplit(url)
    if parts.scheme != 'file' or parts.netloc or parts.query or parts.fragment:
        raise ValueError('asset URL denied')
    path = Path(url2pathname(unquote(parts.path))).resolve()
    if path not in font_allowlist():
        raise ValueError('asset file denied')
    return default_url_fetcher(path.as_uri(), *args, **kwargs)


def provenance() -> dict[str, Any]:
    files = [HERE / n for n in ('v34_pilot_render.py', 'v34_reallike_render.py', 'v34_scan.py', 'v32_build.py',
           'pilot_render.py', 'reallike_render.py', 'render.py',
             'v34_layout.py', 'fonts.py', 'gen2.py', 'world_truth.py', 'scan.py', 'csvx.py', 'v34_csvx.py', 'build.py', 'chunking.py')]
    files += sorted((HERE / 'templates').glob('*.j2'))
    files += sorted((HERE / 'templates/reallike').glob('*.j2'))
    result = {'version': VERSION, 'source_sha256': {str(p.relative_to(HERE)): sha(p) for p in files},
              'fonts_sha256': {p.name: sha(p) for p in sorted(font_allowlist())},
              'fontconfig': 'local-font-directory-only',
              'packages': {n: version(n) for n in ('weasyprint', 'pdfplumber', 'pypdfium2', 'pillow', 'numpy', 'jinja2')},
              'python': sys.version.split()[0]}
    result['sha256'] = object_hash(result)
    return result


def pdf_info(path: Path, *, capture: bool = False) -> dict[str, Any]:
    import pypdfium2 as pdfium
    if path.stat().st_size > MAX_BYTES:
        raise ValueError('PDF byte bound')
    with pdfium.PdfDocument(str(path)) as doc:
        if not 1 <= len(doc) <= MAX_PAGES:
            raise ValueError('PDF page bound')
        dimensions = []
        for page in doc:
            try:
                w, h = page.get_size()
                if not 0 < w <= 1600 or not 0 < h <= 1600:
                    raise ValueError('PDF physical dimension bound')
                dimensions.append([round(w, 3), round(h, 3)])
            finally:
                page.close()
        return {'pages': len(doc), 'dimensions_pt': dimensions}


def adapter_truth(t: dict[str, Any]) -> dict[str, Any]:
    """Preserve canonical data; add printed operation labels needed by real parsers."""
    from world_truth import render_truth
    family = t['layout_family']
    result = render_truth(deepcopy(t), family if family in REAL else None)
    if family == 'tangerine_chq' and not result.get('accounts'):
        result['accounts'] = [deepcopy(result)]
    for a, original in zip(result.get('accounts', [result]), t.get('accounts', [t])):
        for row, source in zip(a['rows'], original['rows']):
            if ' '.join(source['description'].split()) not in ' '.join(row['description'].split()):
                raise ValueError('renderer adapter lost descriptor')
            if family in ('amex_cc', 'tangerine_cc'):
                if source['kind'] in ('cash', 'balance_transfer') and source['direction'] == 'debit':
                    row['kind'] = 'cash_advance'
                if source['kind'] in ('interest', 'fee', 'fee_fx', 'nsf'):
                    row['kind'] = 'interest' if source['kind'] == 'interest' else 'fee'
                prefix = {'payment': 'Payment ', 'fee': 'Fee ', 'interest': 'Interest ',
                          'cash_advance': 'Cash advance '}.get(row['kind'])
                if prefix and not row['description'].casefold().startswith(prefix.casefold().strip()):
                    row['description'] = prefix + row['description']
    return result


def synthetic_view(t: dict[str, Any], plan: dict[str, Any]) -> tuple[dict, dict, dict, dict]:
    import fonts
    import v34_layout as layout
    family = t['layout_family']
    seed = int(plan['family_seeds'][family])
    ood = t['split'] == 'ood_test'
    style = layout.institution_style(seed, ood=ood)
    substitutions = {'DejaVu Sans': 'T Noto', 'Ubuntu': 'T Open',
                     'DejaVu Sans Mono': 'T LibMono', 'DejaVu Serif': 'T Serif'}
    for key in ('font_body', 'font_head', 'font_num', 'font_mono'):
        style[key] = substitutions.get(style[key], style[key])
        if style[key] and style[key] not in fonts.FONTS:
            raise ValueError('font outside local registry')
    a = adapter_truth(t)
    fam = layout.family_layout(seed, a['product'], t['language'], style, region=t['region'])
    fam.update(renderer=t['renderer'], lossless_ledger=True, date_every_row=True,
               date_group=False, desc_case='as_is')
    if t['language'] == 'bi':
        fam.update(date_style='yyyy-mm-dd', long_date='yyyy-mm-dd')
    if a.get('accounts'):
        view = layout.present_combined(a, fam, style)
    elif t['renderer'] == 'ledger':
        view = layout.present_ledger(a, fam, style)
    else:
        view = layout.present(a, fam, style)
    if t['language'] == 'bi':
        for subview in ([sub['view'] for sub in view['subs']] if view.get('combined') else [view]):
            for key in ('title', 'product_name'):
                subview[key] = layout.bilingual_label(subview[key])
    return a, view, fam, style


def summary_document_cells(document: Any, view: dict | None = None,
                           expected: dict | None = None) -> dict[str, dict]:
    """Record field-labelled renderer text boxes; attributes do not alter PDF content."""
    flow, words, ledger = {}, {}, {}
    for page_no, page in enumerate(document.pages, 1):
        def walk(box: Any, field: str | None = None, part: str | None = None,
                 word_ref: str | None = None, pre: bool = False) -> None:
            element = getattr(box, 'element', None)
            if element is not None:
                field = element.get('data-summary-field') or field
                part = element.get('data-summary-part') or part
                word_ref = element.get('data-render-word') or word_ref
                pre = pre or element.tag == 'pre'
            text = getattr(box, 'text', None)
            if text:
                cell = {'page': page_no, 'bbox': [box.position_x*.75, box.position_y*.75,
                    (box.position_x+box.width)*.75, (box.position_y+box.height)*.75], 'text': text}
                if field and part:
                    flow.setdefault(field, {}).setdefault(part+'_cells', []).append(cell)
                if word_ref:
                    words.setdefault(word_ref, []).append(cell)
            if pre and type(box).__name__ == 'LineBox':
                text = ''.join(getattr(child, 'text', '') for child in box.descendants())
                ledger.setdefault(page_no, []).append({'text':text, 'box':box})
            for child in getattr(box, 'children', ()):
                walk(child, field, part, word_ref, pre)
        walk(page._page_box)
    if expected is not None:
        return {f'summary:{i}': {'field': item['field'],
            'label_cells': [cell for ref in item.get('label_word_refs', []) for cell in words.get(ref, [])],
            'value_cells': [cell for ref in item.get('value_word_refs', []) for cell in words.get(ref, [])]}
            for i,item in enumerate(expected['summary'])}
    if view and view.get('ledger_pages'):
        for span in view.get('ledger_summary_spans', []):
            item = flow.setdefault(span['key'], {})
            for part in ('label','value'):
                sources = span.get('labels', [span['label']]) if part == 'label' else [span[part]]
                item[part+'_cells'] = []
                for source in sources:
                    lines = ledger.get(source['page'], [])
                    expected_line = view['ledger_pages'][source['page']-1][source['line']]
                    if source['line'] >= len(lines) or lines[source['line']]['text'] != expected_line:
                        item['reason'] = 'renderer_ledger_line_provenance_mismatch'
                        continue
                    box = lines[source['line']]['box']
                    unit = box.width/max(1,len(expected_line))
                    item[part+'_cells'].append({'page': source['page'], 'text':source['text'],
                        'bbox':[(box.position_x+source['start']*unit)*.75,box.position_y*.75,
                                (box.position_x+source['end']*unit)*.75,(box.position_y+box.height)*.75]})
    return flow


def summary_provenance(path: Path, document: Any, *, view: dict | None = None,
                       expected: dict | None = None) -> dict:
    from chunking import native_pages, resolve_summary_cells
    result = resolve_summary_cells(native_pages(path), summary_document_cells(document, view, expected))
    result.update(pdf_sha256=sha(path), serializer_sha256=sha(HERE/'chunking.py'))
    return result


def render_clean(t: dict[str, Any], plan: dict[str, Any], path: Path, *, metadata_only: bool = False) -> dict[str, Any]:
    """Render only canonical clean pages; captures and package pages are separate."""
    import v34_csvx
    sys.modules["csvx"] = v34_csvx
    import fonts
    import render
    if t['layout_family'] in REAL:
        import v34_reallike_render as reallike_render
        receipt = reallike_render.render(t['layout_family'], adapter_truth(t), path,
                                        url_fetcher=closed_fetcher, metadata_only=metadata_only)
        return {'renderer': reallike_render.VERSION, 'template': 'reallike/' + t['layout_family'] + '.html.j2',
                'expected_extraction': receipt['expected_extraction'],
                'summary_provenance': receipt['summary_provenance'],
                'font_files': sorted(receipt['render']['font_sha256'])}
    import build
    a, view, fam, style = synthetic_view(t, plan)
    for index, subview in enumerate([s['view'] for s in view['subs']] if view.get('combined') else [view]):
        subview['summary_scope'] = f'a{index}'
    used = {style[k] for k in ('font_body', 'font_head', 'font_num', 'font_mono') if style[k]}
    ctx = {'t': a, 'v': view, 'f': fam, 'st': style, 'inst': a['institution'],
           'L': build.tpl_labels(fam), 'msg_title': 'Fictional account information',
           'msg_body': 'Synthetic research document. Not bank issued.', 'legal': [], 'ocr': '',
           'page_label': build.page_label_css(fam), 'font_css': fonts.font_css(used), 'ledger_paper': False}
    template = 'ledger.html.j2' if view.get('ledger_pages') else 'family.html.j2'
    from v34_layout import BilingualLabel, bilingual_label
    from markupsafe import Markup, escape
    if t['language'] == 'bi':
        ctx['L'] = {key: bilingual_label(value) for key, value in ctx['L'].items()}
    def finalize_label(value):
        if isinstance(value, BilingualLabel):
            return Markup('<br>').join(escape(part) for part in value.splitlines())
        return value
    html = render._env().overlay(finalize=finalize_label).get_template(template).render(**ctx)
    doc = render.HTML(string=html, base_url=(HERE / 'templates').as_uri() + '/', url_fetcher=closed_fetcher).render()
    if not 1 <= len(doc.pages) <= MAX_PAGES:
        raise ValueError('render page bound')
    if not metadata_only:
        doc.write_pdf(path)
    return {'renderer': 'v2-' + ('ledger-lossless-1' if view.get('ledger_pages') else 'flow'),
            'summary_provenance': summary_provenance(path, doc, view=view),
            'template': template, 'layout': {'style': style, 'family': fam},
            'printed': {'fields': view['fields'], 'rows': view['rows'], 'columns': view['columns']},
            'font_files': sorted({name for f in used for name in fonts.FONTS[f][:2]} |
                                 {'LiberationSans-Regular.ttf'})}


def canonical_csv_rows(a: dict[str, Any]) -> list[dict[str, str]]:
    return [{k: row[k] for k in ('id', 'account', 'post_date', 'trans_date', 'currency', 'description')} |
            {'amount': row['signed_amount']} for row in a['rows']]


def capture_pdf(src: Path, dst: Path, seed: int, kind: str) -> dict[str, Any]:
    import v34_scan as scan
    return scan.scan_pdf(src, dst, seed, kind, max_pages=MAX_PAGES,
                         max_pixels_page=MAX_PIXELS_PAGE, max_pixels_total=MAX_PIXELS_TOTAL)


def directive_pdf(t: dict[str, Any], path: Path) -> None:
    """Keep adversarial/package inserts outside clean extractor geometry."""
    from html import escape
    from weasyprint import HTML
    d = t['render_directives']
    body = '<h1>Fictional statement package</h1><p>FICTIONAL SAMPLE — NOT BANK ISSUED</p>'
    if 'untrusted_text' in d:
        body += '<h2>Untrusted document text</h2><p>' + escape(d['untrusted_text']) + '</p>'
    html = '<style>@page {size:letter;margin:40pt} body {font-family: sans-serif}</style>' + body
    HTML(string=html, url_fetcher=closed_fetcher).write_pdf(path)


def matching_receipt(path: Path, identity: str, root: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        rec = json.loads(path.read_text(encoding='utf-8'))
        if rec['identity'] != identity:
            return None
        for a in rec['artifacts']:
            p = confined(root, a['path'])
            sidecar = confined(root, a['sidecar'])
            if not p.is_file() or not sidecar.is_file() or sha(p) != a['sha256'] or sha(sidecar) != a['sidecar_sha256']:
                return None
        return rec
    except (KeyError, ValueError, OSError):
        return None


_RENDER_PLAN: dict[str, Any] | None = None


def render_one(root_str: str, relative: str, prov: dict[str, Any], plan: dict[str, Any] | None) -> dict[str, Any]:
    if plan is None:
        plan = _RENDER_PLAN
    if plan is None:
        raise RuntimeError('render worker plan absent')
    start = time.monotonic()
    root = Path(root_str)
    t = load_truth(confined(root, relative), root)
    t['capture'] = statement_capture(t, plan)
    csv_only_render = t['csv_only'] or ('render_pdf_ids' in plan and t['id'] not in plan['_render_pdf_set'])
    identity = object_hash({'truth': sha(root / relative), 'plan': plan_hash(root),
                            'provenance': prov['sha256'], 'limits': [MAX_PAGES, MAX_PIXELS_PAGE, MAX_PIXELS_TOTAL]})
    final = root / 'docs' / t['split'] / t['household']
    rec_path = final / (t['id'] + '.json')
    cached = matching_receipt(rec_path, identity, root)
    if cached:
        return {'id': t['id'], 'status': 'skipped', 'record': cached, 'seconds': time.monotonic() - start}
    record: dict[str, Any] = {'schema': 'pilot-document-1', 'version': VERSION, 'id': t['id'],
        'household': t['household'], 'split': t['split'], 'family': t['layout_family'],
        'truth_path': relative, 'truth_sha256': sha(root / relative), 'identity': identity,
        'plan_sha256': plan_hash(root), 'provenance_sha256': prov['sha256'],
        'csv_only': t['csv_only'], 'assigned_capture': t['capture'], 'assigned_dialect': t['csv_dialect'],
        'render_seed': seed_for(plan['seed'], 'render', t['id']), 'artifacts': []}
    staging = root / '.render-staging'
    staging.mkdir(exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=staging, prefix=t['id'] + '-') as temp_dir:
            temp = Path(temp_dir)
            pending: list[tuple[Path, dict[str, Any]]] = []
            if not csv_only_render:
                clean = temp / (t['id'] + '.pdf')
                meta = render_clean(t, plan, clean)
                meta.update(pdf_info(clean), kind='pdf', capture=None)
                pending.append((clean, meta))
                if t['capture'] != 'none':
                    cp = temp / (t['id'] + '.capture.pdf')
                    cs = seed_for(plan['seed'], 'capture', t['id'])
                    params = capture_pdf(clean, cp, cs, t['capture'])
                    cm = {'kind': 'capture', 'capture': params, 'capture_seed': cs,
                          'renderer': 'v2-scan', 'template': meta['template'], 'font_files': meta['font_files'],
                          'clean_source': {'path': str((final / clean.name).relative_to(root)), 'sha256': sha(clean)},
                          **pdf_info(cp, capture=True)}
                    pending.append((cp, cm))
                    cm['edge_ids'] = ['OCR-NOISE'] if t['id'] in plan.get('_ocr_noise_ids', []) else []
                    if cm['edge_ids']:
                        cm['ocr_noise'] = {'scope': 'simulated_capture_transcript_only',
                                           'seed': seed_for(plan['seed'], 'ocr-confusion', t['id']),
                                           'allowed': ['O/0', 'l/1', 'S/5', 'dropped_space'], 'maximum_edits': 1}
                if t.get('render_directives'):
                    insert = temp / (t['id'] + '.insert.pdf')
                    directive_pdf(t, insert)
                    package = temp / (t['id'] + '.package.pdf')
                    import pypdfium2 as pdfium
                    with pdfium.PdfDocument(str(insert)) as cover, pdfium.PdfDocument(str(clean)) as body:
                        cover.import_pages(body)
                        cover.save(str(package))
                    from chunking import shift_summary_provenance
                    pending.append((package, {'kind': 'package', 'renderer': 'pilot-package-1',
                        'summary_provenance': {**shift_summary_provenance(meta['summary_provenance'], 1),
                            'pdf_sha256':sha(package), 'parent_pdf_sha256':sha(clean), 'page_offset':1},
                        'template': 'escaped-fixed-insert', 'font_files': meta['font_files'],
                        'directives': t['render_directives'], 'clean_source': {
                            'path': str((final / clean.name).relative_to(root)), 'sha256': sha(clean)}, **pdf_info(package)}))
            import v34_csvx as csvx
            for index, a in enumerate(t.get('accounts', [t])):
                spec = {**csvx.DIALECTS[a['csv_dialect']], 'account_product': a['product'],
                        'minor_units': plan['minor_units'][a['currency']]}
                path = temp / (t['id'] + (f'.a{index}' if index else '') + '.csv')
                dialect = csvx.write_export(path, canonical_csv_rows(a), spec, account=a['account'],
                    currency=a['currency'], period_start=a['period_start'], period_end=a['period_end'], closing=a['closing'])
                pending.append((path, {'kind': 'csv', 'renderer': 'csvx-export-dialect-3',
                    'template': a['csv_dialect'], 'font_files': [], 'account_index': index,
                    'dialect': dialect, 'rows': len(a['rows']), 'capture': None}))
            final.mkdir(parents=True, exist_ok=True)
            for path, metadata in pending:
                output_relative = (final / path.name).relative_to(root).as_posix()
                metadata.update(schema='pilot-artifact-1', truth_sha256=record['truth_sha256'],
                    truth_path=relative, truth_id=t['id'], family=t['layout_family'], split=t['split'],
                    provenance_sha256=prov['sha256'], renderer_version=VERSION,
                    template_version=prov['source_sha256'].get('templates/' + metadata['template'], prov['sha256']),
                    fonts={n: prov['fonts_sha256'][n] for n in metadata['font_files']},
                    render_seed=record['render_seed'], sha256=sha(path), path=output_relative)
                sidecar = path.with_name(path.name + '.json')
                write_json(sidecar, metadata)
                record['artifacts'].append({'path': output_relative, 'kind': metadata['kind'],
                    'sha256': metadata['sha256'], 'bytes': path.stat().st_size,
                    'sidecar': (final / sidecar.name).relative_to(root).as_posix(), 'sidecar_sha256': sha(sidecar)})
            # Only the final document receipt commits these files as a group.
            for source in temp.iterdir():
                if source.name.endswith(('.truth.json', '.dialect.json', '.insert.pdf')):
                    continue
                os.replace(source, final / source.name)
            record['render_seconds'] = time.monotonic() - start
            atomic_json(rec_path, record)
        return {'id': t['id'], 'status': 'rendered', 'record': record, 'seconds': time.monotonic() - start,
                'peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    except Exception as exc:
        return {'id': t['id'], 'family': t['layout_family'], 'split': t['split'], 'status': 'failed',
                'reason': type(exc).__name__ + ': ' + str(exc), 'seconds': time.monotonic() - start}
    finally:
        gc.collect()
        ctypes.CDLL('libc.so.6').malloc_trim(0)


def current_tree_rss_kib() -> int:
    pids = [os.getpid()]
    children = Path(f'/proc/self/task/{os.getpid()}/children')
    if children.exists():
        pids += [int(s) for s in children.read_text().split()]
    rss = 0
    for pid in pids:
        try:
            for line in Path(f'/proc/{pid}/status').read_text().splitlines():
                if line.startswith('VmRSS:'):
                    rss += int(line.split()[1])
        except FileNotFoundError:
            pass
    return rss


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=DEFAULT_ROOT)
    parser.add_argument('--workers', type=int, choices=(1, 2), default=1)
    parser.add_argument('--limit', type=int, default=0, help='bounded development subset; 0 means all')
    parser.add_argument('--family', help='optional development family filter')
    args = parser.parse_args()
    root = safe_root(args.root)
    setup_fonts()
    logging.getLogger('weasyprint').setLevel(logging.ERROR)
    (root / 'reports').mkdir(exist_ok=True)
    with (root / '.pilot-render.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        started = time.monotonic()
        plan = json.loads((root / 'plan.json').read_text(encoding='utf-8'))
        plan['_render_pdf_set'] = set(plan.get('render_pdf_ids', []))
        plan['_ocr_noise_ids'] = capture_ocr_noise_ids(plan)
        global _RENDER_PLAN
        _RENDER_PLAN = plan
        paths = inventory(root)
        if args.family:
            ids = {d['id'] for d in plan['documents'] if d['layout_family'] == args.family}
            paths = [p for p in paths if p.name.removesuffix('.truth.json') in ids]
        if args.limit:
            paths = paths[:args.limit]
        prov = provenance()
        atomic_json(root / 'reports/render_provenance.json', prov)
        records, failures, statuses = [], [], Counter()
        atomic_json(root / 'reports/render_progress.json',
                    {'completed': 0, 'total': len(paths), 'status': {}, 'workers': args.workers})
        peak_rss = current_tree_rss_kib()
        # fork avoids the extra resource-tracker process used by spawn pools.
        with cf.ProcessPoolExecutor(max_workers=args.workers, mp_context=multiprocessing.get_context('fork')) as pool:
            todo = iter(paths)
            pending: dict[cf.Future, float] = {}
            def submit() -> bool:
                p = next(todo, None)
                if p is None:
                    return False
                future = pool.submit(render_one, str(root), p.relative_to(root).as_posix(), prov, None)
                pending[future] = time.monotonic()
                return True
            for _ in range(args.workers):
                submit()
            while pending:
                done, _ = cf.wait(pending, timeout=1, return_when=cf.FIRST_COMPLETED)
                peak_rss = max(peak_rss, current_tree_rss_kib())
                if any(time.monotonic() - at > 300 for at in pending.values()):
                    # A future timeout cannot terminate native rendering. Kill the
                    # scoped pool before reporting failure; never accept its output.
                    for process in pool._processes.values():
                        process.kill()
                    raise TimeoutError('document exceeded 300-second worker budget')
                for f in done:
                    pending.pop(f)
                    result = f.result()
                    statuses[result['status']] += 1
                    if result['status'] == 'failed':
                        failures.append(result)
                        print(json.dumps({'render_failures': len(failures)}), flush=True)
                    else:
                        records.append(result['record'])
                    n = sum(statuses.values())
                    if n % 25 == 0 or n == len(paths):
                        progress = {'completed': n, 'total': len(paths), 'status': dict(statuses),
                                    'wall_seconds': round(time.monotonic() - started, 1), 'workers': args.workers}
                        atomic_json(root / 'reports/render_progress.json', progress)
                        print(json.dumps(progress), flush=True)
                    submit()
        counts = Counter((r['family'], r['split'], a['kind']) for r in records for a in r['artifacts'])
        report = {'schema': 'pilot-render-report-1', 'version': VERSION, 'truths_selected': len(paths),
            'scope': 'full' if not args.limit and not args.family else 'development_subset',
            'status': dict(statuses), 'failures': failures, 'wall_seconds': time.monotonic() - started,
            'peak_process_tree_rss_kib': peak_rss, 'rss_method': '1-second /proc parent+workers sampling; shared pages counted per process',
            'counts': [{'family': f, 'split': s, 'kind': k, 'count': n} for (f, s, k), n in sorted(counts.items())],
            'artifact_bytes': sum(a['bytes'] for r in records for a in r['artifacts']),
            'provenance_sha256': prov['sha256'], 'workers': args.workers,
            'deferred': ['capture OCR evaluation', 'human rendered-text judge', 'model training and real holdout evaluation']}
        captures = sum(n for (f, s, k), n in counts.items() if k == 'capture')
        clean = sum(n for (f, s, k), n in counts.items() if k == 'pdf')
        report.update(capture_count=captures, clean_pdf_count=clean,
                      capture_share_statements=captures / len(paths) if paths else 0,
                      capture_share_clean_pdfs=captures / clean if clean else 0,
                      capture_policy=('seeded draw; 30% of selected clean PDFs target' if 'render_pdf_ids' in plan
                                      else 'seeded statement draw; 30% of all statements target'))
        atomic_json(root / 'reports/render.json', report)
        print(json.dumps({k: report[k] for k in ('status', 'wall_seconds', 'peak_process_tree_rss_kib', 'artifact_bytes')}), flush=True)
        return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
