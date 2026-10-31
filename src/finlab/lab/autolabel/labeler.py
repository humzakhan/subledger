"""Local monochrome labeling page for pairs and queued category groups.

Build: python -m finlab.lab.autolabel.labeler build [--out PATH]
Apply: python -m finlab.lab.autolabel.labeler apply EXPORT.json
The page is self-contained (no network) and autosaves in browser storage.
Export downloads a JSON file; apply validates it against the frozen queue and
feeds it through import_review, so events stay append-only. Counts only on stdout.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

from finlab.lab.autolabel import home, import_review, read
from finlab.lab.paths import check_path
from finlab.lab.review import CATEGORIES

REASONS = ('disagree', 'bar_rule', 'high_spend')
MAX_EXPORT = 4 * 1024 * 1024

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Tickmark - label</title><style>
:root{--fg:#111;--mid:#666;--line:#ddd;--soft:#f4f4f4;--bg:#fff}
@media (prefers-color-scheme:dark){:root{--fg:#eee;--mid:#999;--line:#333;--soft:#1a1a1a;--bg:#0d0d0d}}
*{box-sizing:border-box}body{margin:0;padding:24px 32px 80px;background:var(--bg);color:var(--fg);font:13px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
h1{font-size:15px;letter-spacing:.08em;text-transform:uppercase;margin:0 0 4px}.sub{color:var(--mid);margin-bottom:16px}
.top{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--fg);padding:10px 0;display:flex;gap:14px;align-items:center;flex-wrap:wrap;z-index:2}
.tabs button,.btn{font:inherit;color:var(--fg);background:var(--bg);border:1px solid var(--fg);padding:5px 12px;cursor:pointer}
.tabs button.on,.btn.solid{background:var(--fg);color:var(--bg)}
.prog{flex:1;min-width:200px}.track{height:6px;background:var(--soft)}.fill{height:6px;background:var(--fg)}
.pct{color:var(--mid);font-size:11px;margin-top:3px}
select,label{font:inherit;color:var(--fg);background:var(--bg)}select{border:1px solid var(--line);padding:4px 6px}
.card{border:1px solid var(--line);margin:14px 0;padding:12px 14px}.card.done{border-color:var(--fg)}.card.done .head{opacity:.55}
.card.cur{outline:2px solid var(--fg);outline-offset:2px}
.head{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:8px}.key{font-weight:600}
.tag{border:1px solid var(--mid);color:var(--mid);padding:0 5px;font-size:11px}.tag.ok{border-color:var(--fg);background:var(--fg);color:var(--bg)}
.diff{color:var(--mid);font-size:11px}table{width:100%;border-collapse:collapse}td{padding:3px 8px;border-bottom:1px solid var(--line);vertical-align:top}
td.d{color:var(--mid);white-space:nowrap}td.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.yn button{min-width:70px}.yn button.on{background:var(--fg);color:var(--bg)}
.help{color:var(--mid);font-size:11px}.filter{display:flex;gap:8px;align-items:center}
</style></head><body>
<h1>Tickmark / label</h1><div class="sub" id="sub"></div>
<div class="top"><div class="tabs"><button id="t-pairs">pairs</button> <button id="t-cats">categories</button></div>
<div class="prog"><div class="track"><div class="fill" id="bar"></div></div><div class="pct" id="pct"></div></div>
<label class="filter"><input type="checkbox" id="todo"> to-do only</label>
<button class="btn" id="bulk">accept all remaining drafts</button>
<button class="btn solid" id="export">export labels</button></div>
<div class="help" id="help"></div><div id="list"></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent),KEY='tickmark-label-'+D.queue;
// Storage is optional: sandboxed viewers throw on localStorage access.
const store=(()=>{try{const t=window.localStorage;t.getItem(KEY);return t}catch(e){return null}})();
const S=Object.assign({pairs:{},cats:{}},(()=>{try{return JSON.parse(store&&store.getItem(KEY)||'{}')}catch(e){return {}}})());
const $=id=>document.getElementById(id),el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const money=v=>(v<0?'-':'')+'$'+Math.abs(v).toLocaleString('en-CA',{minimumFractionDigits:2,maximumFractionDigits:2});
const save=()=>{try{if(store)store.setItem(KEY,JSON.stringify(S))}catch(e){}progress()};
let tab='pairs',cur=0;
$('sub').textContent='work split only - '+(store?'autosaves in this browser':'NOT autosaving here: open the file in Chrome/Edge to keep progress')+' - export when done, then tell Claude';
function progress(){const p=Object.keys(S.pairs).length,c=Object.keys(S.cats).length,t=D.pairs.length+D.groups.length;
$('bar').style.width=(100*(p+c)/t)+'%';$('pct').textContent='pairs '+p+'/'+D.pairs.length+'  -  categories '+c+'/'+D.groups.length+' groups ('+D.groups.reduce((n,g)=>n+(S.cats[g.key]?g.rows.length:0),0)+'/'+D.groups.reduce((n,g)=>n+g.rows.length,0)+' rows)'}
function rows(list){const t=el('table');list.forEach(r=>{const tr=el('tr');tr.append(el('td','d',r.date),el('td','d',r.account),el('td',null,r.desc),el('td','n',money(r.amt)));t.append(tr)});return t}
function pairCard(p,i){const c=el('div','card'+(p.id in S.pairs?' done':''));c.dataset.i=i;const h=el('div','head');
h.append(el('span','key','#'+(i+1)),el('span','tag',p.kind),el('span','diff',p.lag+' day(s) apart'+(p.why?'  -  '+p.why:'')));
const yn=el('span','yn');[['same money',true],['not a match',false]].forEach(([k,v])=>{const b=el('button','btn'+(S.pairs[p.id]===v?' on':''),k);b.onclick=()=>{S.pairs[p.id]=v;save();next(i)};yn.append(b)});
h.append(yn);c.append(h,rows([p.a,p.b]));return c}
function catCard(g,i){const c=el('div','card'+(g.key in S.cats?' done':''));c.dataset.i=i;const h=el('div','head');
h.append(el('span','key',g.merchant),el('span','tag',g.reason),el('span','diff',g.rows.length+' row(s)'));
if(g.a&&g.b&&g.a!==g.b)h.append(el('span','diff','sonnet: '+g.a+' / opus: '+g.b));
const s=el('select');D.categories.forEach(k=>{const o=el('option',null,k);o.value=k;s.append(o)});s.value=S.cats[g.key]||g.draft||'Other';
const ok=el('button','btn'+(g.key in S.cats?' solid':''),g.key in S.cats?'saved':'confirm');
ok.onclick=()=>{S.cats[g.key]=s.value;save();next(i)};s.onchange=()=>{S.cats[g.key]=s.value;save();ok.textContent='saved';ok.className='btn solid';c.classList.add('done')};
h.append(s,ok);if(g.key in S.cats){const u=el('button','btn','undo');u.onclick=()=>{delete S.cats[g.key];save();draw()};h.append(u)}
c.append(h,rows(g.rows));return c}
function items(){return tab==='pairs'?D.pairs:D.groups}
function draw(){$('t-pairs').className=tab==='pairs'?'on':'';$('t-cats').className=tab==='cats'?'on':'';
$('help').textContent=tab==='pairs'?'Is this the same money moving between your accounts?  keys: y = same, n = not, j/k = move':'Opus draft is preselected. Confirm if right, or pick the right category.  keys: enter = confirm, j/k = move';
const L=$('list');L.replaceChildren();const todo=$('todo').checked;
items().forEach((x,i)=>{const done=tab==='pairs'?x.id in S.pairs:x.key in S.cats;if(todo&&done)return;L.append(tab==='pairs'?pairCard(x,i):catCard(x,i))});mark();progress()}
function mark(){document.querySelectorAll('.card').forEach(c=>c.classList.toggle('cur',+c.dataset.i===cur));const e=document.querySelector('.card.cur');if(e)e.scrollIntoView({block:'nearest'})}
function next(i){const it=items();let j=i+1;while(j<it.length&&(tab==='pairs'?it[j].id in S.pairs:it[j].key in S.cats))j++;cur=Math.min(j,it.length-1);draw()}
document.addEventListener('keydown',e=>{if(e.target.tagName==='SELECT')return;const it=items();
if(e.key==='j'){cur=Math.min(cur+1,it.length-1);mark()}else if(e.key==='k'){cur=Math.max(cur-1,0);mark()}
else if(tab==='pairs'&&(e.key==='y'||e.key==='n')){S.pairs[it[cur].id]=e.key==='y';save();next(cur)}
else if(tab==='cats'&&e.key==='Enter'){const c=document.querySelector('.card.cur select');if(c){S.cats[it[cur].key]=c.value;save();next(cur)}}});
$('t-pairs').onclick=()=>{tab='pairs';cur=0;draw()};$('t-cats').onclick=()=>{tab='cats';cur=0;draw()};$('todo').onchange=draw;
// Skim mode: fix the wrong ones first, then accept every untouched Opus draft at once.
$('bulk').onclick=()=>{const left=D.groups.filter(g=>!(g.key in S.cats));
if(!left.length||!confirm('Accept Opus draft for '+left.length+' remaining group(s)? Only do this after skimming them.'))return;
left.forEach(g=>{S.cats[g.key]=g.draft||'Other'});save();draw()};
$('export').onclick=()=>{const cats={};D.groups.forEach(g=>{if(g.key in S.cats)cats[g.key]={category:S.cats[g.key],txn_ids:g.rows.map(r=>r.id)}});
const blob=new Blob([JSON.stringify({schema:'tickmark-labels-v1',queue:D.queue,pairs:S.pairs,cats},null,1)],{type:'application/json'});
try{const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='tickmark-labels.json';document.body.append(a);a.click();a.remove()}catch(e){}
// Fallback when downloads are blocked: show the JSON to copy and paste to Claude's file.
blob.text().then(t=>{let x=$('out');if(!x){x=el('textarea');x.id='out';x.style.cssText='width:100%;height:160px;margin-top:12px;font:inherit;color:var(--fg);background:var(--bg);border:1px solid var(--fg)';$('list').before(x)}x.value=t;x.select();try{navigator.clipboard.writeText(t)}catch(e){}})};
draw();
</script></body></html>"""


def view(t: dict) -> dict:
    return {'id': t['txn_id'], 'date': t['txn_date'], 'account': t['account'],
            'desc': t['raw_description'], 'amt': float(t['amount'])}


def build(out: Path) -> dict:
    root = home()
    tx = {t['txn_id']: t for t in read(root / 'transactions.jsonl')}
    decisions = {d['merchant_key']: d for d in read(root / 'decisions.jsonl')}
    models: dict[str, dict[str, str]] = defaultdict(dict)
    for e in read(root / 'label_events.jsonl'):
        if e['field'] == 'category' and e['source'] in {'sonnet', 'opus'} and 'merchant_key' in e:
            models[e['merchant_key']][e['source']] = e['value']
    with (root / 'review.csv').open(encoding='utf-8', newline='') as stream:
        queued = [r for r in csv.DictReader(stream)
                  if r['review_reason'] in REASONS and r['reviewed'].strip().lower() != 'yes']
    by_key: dict[str, list[dict]] = defaultdict(list)
    for r in queued:
        by_key[tx[r['txn_id']]['merchant_key']].append(tx[r['txn_id']])
    order = {r: i for i, r in enumerate(REASONS)}
    reason = {tx[r['txn_id']]['merchant_key']: r['review_reason'] for r in queued}
    groups = [{'key': k, 'merchant': k, 'reason': reason[k], 'draft': decisions[k]['category'],
               'a': models[k].get('sonnet', ''), 'b': models[k].get('opus', ''),
               'rows': [view(t) for t in sorted(v, key=lambda t: t['txn_date'])]}
              for k, v in by_key.items()]
    groups.sort(key=lambda g: (order[g['reason']], -len(g['rows']), g['key']))
    pairs = []
    for p in read(root / 'pairs.jsonl'):
        a, b = tx[p['txn_a']], tx[p['txn_b']]
        lag = abs((date.fromisoformat(a['txn_date']) - date.fromisoformat(b['txn_date'])).days)
        pairs.append({'id': p['pair_id'], 'kind': 'card payment' if 'credit' in a['account'] + b['account'] else 'transfer', 'lag': lag,
                      'why': 'flagged ambiguous' if p.get('unresolved') else '', 'a': view(a), 'b': view(b)})
    pairs.sort(key=lambda p: (p['a']['date'], p['id']))
    data = {'queue': (root / 'review.csv').stat().st_mtime_ns, 'categories': CATEGORIES,
            'pairs': pairs, 'groups': groups}
    payload = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    out.write_text(PAGE.replace('__DATA__', payload), encoding='utf-8')
    return {'pairs': len(pairs), 'groups': len(groups), 'rows': sum(len(g['rows']) for g in groups)}


def apply(path: Path) -> dict:
    root = home(); path = check_path(path)
    if path.stat().st_size > MAX_EXPORT: raise ValueError('export_limit')
    data = json.loads(path.read_text(encoding='utf-8'))
    if data.get('schema') != 'tickmark-labels-v1': raise ValueError('export_schema')
    with (root / 'review.csv').open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream); fields = reader.fieldnames; queue = {r['txn_id']: r for r in reader}
    tx = {t['txn_id']: t for t in read(root / 'transactions.jsonl')}
    rows = []
    for key, value in data.get('cats', {}).items():
        if value['category'] not in CATEGORIES: raise ValueError('export_category')
        for tid in value['txn_ids']:
            # Only queued rows of the named merchant group may be labeled.
            if tid not in queue or tx[tid]['merchant_key'] != key: raise ValueError('export_row')
            rows.append({**queue[tid], 'corrected_category': value['category'], 'reviewed': 'yes', 'reviewer': 'user-ui'})
    result = {}
    if rows:
        stream = io.StringIO(newline=''); w = csv.DictWriter(stream, fieldnames=fields)
        w.writeheader(); w.writerows(rows)
        target = root / 'ui-review.csv'; target.write_text(stream.getvalue(), encoding='utf-8', newline='')
        result['category_rows'] = import_review(target)['imported']
    pairs = data.get('pairs', {})
    if pairs:
        if not all(isinstance(v, bool) for v in pairs.values()): raise ValueError('export_pair')
        stream = io.StringIO(newline=''); w = csv.DictWriter(stream, fieldnames=['pair_id', 'label', 'reviewed'])
        w.writeheader(); w.writerows({'pair_id': k, 'label': str(v).lower(), 'reviewed': 'yes'} for k, v in pairs.items())
        target = root / 'ui-pairs.csv'; target.write_text(stream.getvalue(), encoding='utf-8', newline='')
        result['pairs'] = import_review(target)['imported']
    return result


def main() -> int:
    parser = argparse.ArgumentParser(); sub = parser.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build'); b.add_argument('--out', type=Path)
    a = sub.add_parser('apply'); a.add_argument('export', type=Path)
    args = parser.parse_args()
    try:
        if args.cmd == 'build':
            out = args.out or home() / 'label.html'
            print(json.dumps({**build(out), 'out': str(out)}))
        else:
            print(json.dumps(apply(args.export)))
        return 0
    except Exception:
        print(json.dumps({'errors': 1})); return 1


if __name__ == '__main__':
    raise SystemExit(main())
