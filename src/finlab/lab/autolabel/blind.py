"""Blind dev labeling for v5: no model drafts are shown.

Build: python -m finlab.lab.autolabel.blind build --split-version V --groups N --seed S
Apply: python -m finlab.lab.autolabel.blind apply EXPORT.json
Samples whole merchant groups uniformly from ALL work transactions in the frozen
real-dev statements (including rows excluded from the earlier release), so each
transaction has equal inclusion probability. Mixed merchants are labeled per row.
Labels are appended to lab_root/v5/dev-blind.jsonl. Counts only on stdout.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from finlab.lab.autolabel import home, read
from finlab.lab.autolabel.labeler import PAGE as BASE, view
from finlab.lab.paths import check_path, lab_root
from finlab.lab.review import CATEGORIES

MAX_EXPORT = 4 * 1024 * 1024
OUT = 'v5'

SCRIPT = """<script>
const D=JSON.parse(document.getElementById('data').textContent),KEY='tickmark-blind-'+D.queue;
const store=(()=>{try{const t=window.localStorage;t.getItem(KEY);return t}catch(e){return null}})();
const S=(()=>{try{return JSON.parse(store&&store.getItem(KEY)||'{}')}catch(e){return {}}})();
const R=(()=>{try{return JSON.parse(store&&store.getItem(KEY+'-r')||'{}')}catch(e){return {}}})(),DR=D.drafts||{};
const saveR=()=>{try{if(store)store.setItem(KEY+'-r',JSON.stringify(R))}catch(e){}};
const $=id=>document.getElementById(id),el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const money=v=>(v<0?'-':'')+'$'+Math.abs(v).toLocaleString('en-CA',{minimumFractionDigits:2,maximumFractionDigits:2});
const save=()=>{try{if(store)store.setItem(KEY,JSON.stringify(S))}catch(e){}progress()};
const ROWS=D.groups.flatMap(g=>g.rows.map(r=>r.id));let cur=0;
$('sub').textContent=(D.drafts?'Dev labels - confirm or correct the suggested category - ':'BLIND dev labels - no model guesses shown - ')+(store?'autosaves in this browser':'NOT autosaving here: open in Chrome/Edge')+' - export when done';
document.querySelector('.tabs').replaceChildren();$('bulk').remove();
$('help').textContent=D.drafts?'Each merchant has a suggested category: click it if right, "wrong" to pick the correct one. Mixed merchants ("per row") are checked row by row. keys: j/k move, y right, n wrong':'Pick the category for each merchant. Mixed merchants (marked "per row") need a pick on every row. keys: j/k move';
function progress(){const n=ROWS.filter(i=>S[i]).length;$('bar').style.width=(100*n/ROWS.length)+'%';
$('pct').textContent=D.groups.filter(g=>g.rows.every(r=>S[r.id])).length+'/'+D.groups.length+' merchants  -  '+n+'/'+ROWS.length+' rows'}
function pick(value,on){const s=el('select');const o=el('option',null,'- choose -');o.value='';s.append(o);
D.categories.forEach(k=>{const x=el('option',null,k);x.value=k;s.append(x)});s.value=value||'';s.onchange=()=>on(s.value);return s}
function unit(ids,i){const d=DR[ids[0]],vals=[...new Set(ids.map(r=>S[r]))],cur=vals.length===1?vals[0]:'',w=el('span','yn');
const set=v=>{ids.forEach(r=>{if(v)S[r]=v;else delete S[r]});save();redraw(i)};
if(d&&!R[ids[0]]){const ok=el('button',cur===d?'on':null,'✓ '+d);ok.onclick=()=>set(d);
const no=el('button',null,'✗ wrong');no.onclick=()=>{R[ids[0]]=1;saveR();set('')};w.append(ok,no);return w}
w.append(pick(cur,set));if(d){const u=el('button',null,'undo');u.onclick=()=>{delete R[ids[0]];saveR();set('')};w.append(u)}return w}
function card(g,i){const done=g.rows.every(r=>S[r.id]);const c=el('div','card'+(done?' done':''));c.dataset.i=i;const h=el('div','head');
h.append(el('span','key',g.merchant),el('span','diff',g.rows.length+' row(s)'));if(g.mixed)h.append(el('span','tag','per row'));
const t=el('table');
if(!g.mixed)h.append(unit(g.rows.map(r=>r.id),i));
g.rows.forEach(r=>{const tr=el('tr');tr.append(el('td','d',r.date),el('td','d',r.account),el('td',null,r.desc),el('td','n',money(r.amt)));
if(g.mixed){const td=el('td');td.append(unit([r.id],i));tr.append(td)}t.append(tr)});
c.append(h,t);return c}
function redraw(i){const old=document.querySelector('.card[data-i="'+i+'"]');if(old){const n=card(D.groups[i],i);n.classList.toggle('cur',i===cur);old.replaceWith(n)}}
function draw(){const L=$('list');L.replaceChildren();const todo=$('todo').checked;
D.groups.forEach((g,i)=>{if(todo&&g.rows.every(r=>S[r.id]))return;L.append(card(g,i))});mark();progress()}
function mark(){document.querySelectorAll('.card').forEach(c=>c.classList.toggle('cur',+c.dataset.i===cur));const e=document.querySelector('.card.cur');if(e)e.scrollIntoView({block:'nearest'})}
document.addEventListener('keydown',e=>{if(e.target.tagName==='SELECT')return;if(e.key==='j'){cur=Math.min(cur+1,D.groups.length-1);mark()}else if(e.key==='k'){cur=Math.max(cur-1,0);mark()}
else if((e.key==='y'||e.key==='n')&&D.drafts){const g=D.groups[cur],ids=g.rows.map(r=>r.id);if(g.mixed||!DR[ids[0]])return;
if(e.key==='y'){ids.forEach(r=>S[r]=DR[r]);save();redraw(cur);cur=Math.min(cur+1,D.groups.length-1);mark()}else{R[ids[0]]=1;saveR();ids.forEach(r=>delete S[r]);save();redraw(cur)}}});
$('todo').onchange=draw;
$('export').onclick=()=>{const labels={};ROWS.forEach(i=>{if(S[i])labels[i]=S[i]});
const t=JSON.stringify({schema:'tickmark-blind-v1',queue:D.queue,drafts_sha256:D.drafts_sha256||null,labels},null,1);
try{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t],{type:'application/json'}));a.download='tickmark-blind.json';document.body.append(a);a.click();a.remove()}catch(e){}
let x=$('out');if(!x){x=el('textarea');x.id='out';x.style.cssText='width:100%;height:160px;margin-top:12px;font:inherit;color:var(--fg);background:var(--bg);border:1px solid var(--fg)';$('list').before(x)}x.value=t;x.select();try{navigator.clipboard.writeText(t)}catch(e){}};
draw();
</script></body></html>"""


def page() -> str:
    head = BASE.split('<script>\n', 1)[0]
    return head.replace('Tickmark / label', 'Tickmark / blind dev labels') + SCRIPT


def sample(split_version: str, groups: int, seed: int) -> tuple[list[dict], dict]:
    root = home()
    split = json.loads(check_path(lab_root() / 'registry' / 'datasets' / 'real-gold-split' / (split_version + '.json')).read_text(encoding='utf-8'))
    dev = set(split['split_receipt']['groups']['real-dev'])
    tx = [t for t in read(root / 'transactions.jsonl') if t['split'] == 'work' and t['statement_id'] in dev]
    with (root / 'review.csv').open(encoding='utf-8', newline='') as stream:
        mixed = {r['txn_id'] for r in csv.DictReader(stream) if r['review_reason'] == 'mixed'}
    by_key: dict[str, list[dict]] = defaultdict(list)
    for t in tx: by_key[t['merchant_key']].append(t)
    keys = sorted(by_key)
    chosen = sorted(random.Random(seed).sample(keys, min(groups, len(keys))))
    result = [{'key': k, 'merchant': k, 'mixed': any(t['txn_id'] in mixed for t in by_key[k]),
               'rows': [view(t) for t in sorted(by_key[k], key=lambda t: (t['txn_date'], t['txn_id']))]} for k in chosen]
    receipt = {'split_version': split_version, 'split_sha256': split['sha256'], 'seed': seed,
               'population_groups': len(keys), 'population_rows': len(tx), 'sampled_groups': len(chosen),
               'sampled_rows': sum(len(g['rows']) for g in result),
               'sample_sha256': hashlib.sha256(json.dumps(chosen).encode()).hexdigest()}
    return result, receipt


def drafts(path: Path, ids: set[str]) -> tuple[dict, str]:
    """Claude-drafted defaults, independent of the model under evaluation."""
    path = check_path(path)
    if path.stat().st_size > MAX_EXPORT: raise ValueError('draft_limit')
    raw = path.read_bytes(); data = json.loads(raw)
    labels = data.get('labels', {})
    if data.get('schema') != 'tickmark-draft-v1' or set(labels) != ids or any(v not in CATEGORIES for v in labels.values()):
        raise ValueError('draft_schema')
    return labels, hashlib.sha256(raw).hexdigest()


def build(split_version: str, groups: int, seed: int, draft_path: Path | None = None) -> dict:
    out = check_path(lab_root() / OUT); out.mkdir(parents=True, exist_ok=True)
    data, receipt = sample(split_version, groups, seed)
    queue = receipt['sample_sha256'][:16]
    extra = {}
    if draft_path:
        labels, digest = drafts(draft_path, {r['id'] for g in data for r in g['rows']})
        extra = {'drafts': labels, 'drafts_sha256': digest}
        receipt.update(drafts_sha256=digest, drafts_path=str(draft_path))
    payload = json.dumps({'queue': queue, 'categories': CATEGORIES, 'groups': data, **extra}, ensure_ascii=False).replace('<', '\\u003c')
    (out / 'label-blind.html').write_text(page().replace('__DATA__', payload), encoding='utf-8')
    (out / 'dev-blind-sample.json').write_text(json.dumps({**receipt, 'queue': queue,
        'txn_ids': [r['id'] for g in data for r in g['rows']]}, indent=1), encoding='utf-8')
    return {k: receipt[k] for k in ('population_groups', 'population_rows', 'sampled_groups', 'sampled_rows')}


def apply(path: Path) -> dict:
    out = check_path(lab_root() / OUT); path = check_path(path)
    if path.stat().st_size > MAX_EXPORT: raise ValueError('export_limit')
    data = json.loads(path.read_text(encoding='utf-8'))
    sample_receipt = json.loads((out / 'dev-blind-sample.json').read_text(encoding='utf-8'))
    if data.get('schema') != 'tickmark-blind-v1' or data.get('queue') != sample_receipt['queue']: raise ValueError('export_schema')
    allowed = set(sample_receipt['txn_ids'])
    labels = data['labels']
    draft = {}
    if sample_receipt.get('drafts_sha256'):
        if data.get('drafts_sha256') != sample_receipt['drafts_sha256']: raise ValueError('export_drafts')
        draft, _ = drafts(Path(sample_receipt['drafts_path']), allowed)
    if not set(labels) <= allowed or any(v not in CATEGORIES for v in labels.values()): raise ValueError('export_label')
    at = datetime.now(timezone.utc).isoformat()
    with (out / 'dev-blind.jsonl').open('a', encoding='utf-8') as stream:
        for tid, value in sorted(labels.items()):
            # Confirm/correct mode keeps the draft so anchoring can be audited later.
            source = ('user-confirmed-draft' if draft[tid] == value else 'user-corrected-draft') if draft else 'user-blind'
            stream.write(json.dumps({'txn_id': tid, 'category': value, 'source': source, 'at': at,
                                     **({'draft': draft[tid]} if draft else {}),
                                     'sample_sha256': sample_receipt['sample_sha256']}) + '\n')
    return {'labeled_rows': len(labels), 'sampled_rows': len(allowed),
            'corrected_rows': sum(draft[t] != v for t, v in labels.items()) if draft else None}


def main() -> int:
    parser = argparse.ArgumentParser(); sub = parser.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build'); b.add_argument('--split-version', required=True)
    b.add_argument('--groups', type=int, required=True); b.add_argument('--seed', type=int, required=True)
    b.add_argument('--drafts', type=Path)
    a = sub.add_parser('apply'); a.add_argument('export', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(build(args.split_version, args.groups, args.seed, args.drafts) if args.cmd == 'build' else apply(args.export)))
        return 0
    except Exception:
        print(json.dumps({'errors': 1})); return 1


if __name__ == '__main__':
    raise SystemExit(main())
