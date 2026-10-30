"""Local monochrome HTML report of autolabel drafts; prints counts only.

Run: python -m finlab.lab.autolabel.report [--out PATH]
The page is self-contained (no network). Data is embedded as JSON and
rendered with textContent, so descriptions are never parsed as HTML.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from finlab.lab.autolabel import home, read

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Tickmark - real-gold drafts</title><style>
:root{--fg:#111;--mid:#666;--line:#ddd;--soft:#f4f4f4;--bg:#fff}
@media (prefers-color-scheme:dark){:root{--fg:#eee;--mid:#999;--line:#333;--soft:#1a1a1a;--bg:#0d0d0d}}
*{box-sizing:border-box}body{margin:0;padding:28px 32px;background:var(--bg);color:var(--fg);
font:13px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
h1{font-size:15px;letter-spacing:.08em;text-transform:uppercase;margin:0 0 4px}
.sub{color:var(--mid);margin-bottom:22px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:1px;background:var(--line);border:1px solid var(--line);margin-bottom:24px}
.kpi{background:var(--bg);padding:12px 14px}.kpi b{display:block;font-size:20px;font-weight:600}.kpi span{color:var(--mid);font-size:11px;text-transform:uppercase;letter-spacing:.06em}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-bottom:26px}
@media (max-width:900px){.cols{grid-template-columns:1fr}}
h2{font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--mid);font-weight:600;margin:0 0 10px;border-bottom:1px solid var(--line);padding-bottom:6px}
.bar{display:grid;grid-template-columns:170px 1fr 90px;gap:10px;align-items:center;padding:2px 0;cursor:pointer}
.bar:hover{background:var(--soft)}.track{height:8px;background:var(--soft)}.fill{height:8px;background:var(--fg)}
.num{text-align:right;font-variant-numeric:tabular-nums}
.controls{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px;position:sticky;top:0;background:var(--bg);padding:8px 0;border-bottom:1px solid var(--line)}
input,select{font:inherit;color:var(--fg);background:var(--bg);border:1px solid var(--line);padding:5px 8px}
input{flex:1;min-width:200px}.count{color:var(--mid);align-self:center}
table{width:100%;border-collapse:collapse}th{text-align:left;font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--mid);border-bottom:1px solid var(--fg);padding:6px 8px;cursor:pointer;user-select:none;white-space:nowrap}
td{padding:5px 8px;border-bottom:1px solid var(--line);vertical-align:top}tr:hover td{background:var(--soft)}
td.d{color:var(--mid);white-space:nowrap}td.desc{word-break:break-word}
.tag{display:inline-block;border:1px solid var(--fg);padding:0 5px;font-size:11px;white-space:nowrap}
.tag.q{border-style:dashed;color:var(--mid);border-color:var(--mid)}.tag.a{background:var(--fg);color:var(--bg)}
.diff{color:var(--mid);font-size:11px}.more{text-align:center;padding:14px;color:var(--mid);cursor:pointer}
</style></head><body>
<h1>Tickmark / real-gold drafts</h1>
<div class="sub" id="sub"></div>
<div class="kpis" id="kpis"></div>
<div class="cols"><div><h2>Spend by draft category (outflows)</h2><div id="spend"></div></div>
<div><h2>Review queue by reason</h2><div id="reasons"></div></div></div>
<div class="controls"><input id="q" placeholder="search description, merchant, category">
<select id="fc"><option value="">all categories</option></select>
<select id="fs"><option value="">all statuses</option></select>
<select id="fa"><option value="">all accounts</option></select><span class="count" id="count"></span></div>
<table><thead><tr><th data-k="date">date</th><th data-k="account">account</th><th data-k="desc">description</th>
<th data-k="amt" class="num">amount</th><th data-k="cat">draft</th><th data-k="status">status</th></tr></thead><tbody id="rows"></tbody></table>
<div class="more" id="more"></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent),R=D.rows;
const $=id=>document.getElementById(id),el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const money=v=>(v<0?'-':'')+'$'+Math.abs(v).toLocaleString('en-CA',{minimumFractionDigits:2,maximumFractionDigits:2});
$('sub').textContent=D.meta.range+'  -  work split only, holdout excluded  -  drafts, not gold';
[['transactions',D.meta.tx],['merchant groups',D.meta.groups],['auto-accepted rows',D.meta.auto],['in review queue',D.meta.queued],['pairs found',D.meta.pairs],['outflows',money(D.meta.out)]]
.forEach(([k,v])=>{const d=el('div','kpi');d.append(el('b',null,v),el('span',null,k));$('kpis').append(d)});
function bars(box,items,fmt,onclick){const m=Math.max(...items.map(i=>i[1]),1);items.forEach(([k,v])=>{const b=el('div','bar');const t=el('div','track'),f=el('div','fill');f.style.width=(100*v/m)+'%';t.append(f);b.append(el('span',null,k),t,el('span','num',fmt(v)));b.onclick=()=>onclick(k);box.append(b)})}
bars($('spend'),D.spend,money,k=>{$('fc').value=k;go()});bars($('reasons'),D.reasons,v=>v+' rows',k=>{$('fs').value=k;go()});
const opts=(s,vals)=>vals.forEach(v=>{const o=el('option',null,v);o.value=v;s.append(o)});
opts($('fc'),[...new Set(R.map(r=>r.cat||'(blind)'))].sort());opts($('fs'),[...new Set(R.map(r=>r.status))].sort());opts($('fa'),[...new Set(R.map(r=>r.account))].sort());
let key='date',dir=-1,limit=300;
document.querySelectorAll('th').forEach(th=>th.onclick=()=>{const k=th.dataset.k;dir=key===k?-dir:1;key=k;go()});
function go(reset=true){if(reset)limit=300;const q=$('q').value.toLowerCase(),fc=$('fc').value,fs=$('fs').value,fa=$('fa').value;
const v=R.filter(r=>(!fc||(r.cat||'(blind)')===fc)&&(!fs||r.status===fs)&&(!fa||r.account===fa)&&(!q||(r.desc+' '+r.merchant+' '+r.cat+' '+r.a+' '+r.b).toLowerCase().includes(q)));
v.sort((x,y)=>(x[key]>y[key]?1:x[key]<y[key]?-1:0)*dir);
const tb=$('rows');tb.replaceChildren();v.slice(0,limit).forEach(r=>{const tr=el('tr');tr.append(el('td','d',r.date),el('td','d',r.account),el('td','desc',r.desc),el('td','num',money(r.amt)));
const c=el('td');c.append(el('span',null,r.cat||'(blind audit)'));if(r.a!==r.b){c.append(el('br'),el('span','diff','sonnet: '+r.a+' / opus: '+r.b))}tr.append(c);
const s=el('td');s.append(el('span','tag '+(r.status==='auto'?'a':'q'),r.status));if(r.pair)s.append(el('span','diff',' paired'));tr.append(s);tb.append(tr)});
$('count').textContent=v.length+' rows';$('more').textContent=v.length>limit?'show more ('+(v.length-limit)+' hidden)':'';}
$('more').onclick=()=>{limit+=500;go(false)};['q','fc','fs','fa'].forEach(i=>$(i).addEventListener('input',()=>go()));go();
</script></body></html>"""


def build(out: Path) -> dict:
    root = home()
    tx = read(root / 'transactions.jsonl')
    decisions = {d['merchant_key']: d for d in read(root / 'decisions.jsonl')}
    models: dict[str, dict[str, str]] = defaultdict(dict)
    for e in read(root / 'label_events.jsonl'):
        if e['field'] == 'category' and e['source'] in {'sonnet', 'opus'} and 'merchant_key' in e:
            models[e['merchant_key']][e['source']] = e['value']
    with (root / 'review.csv').open(encoding='utf-8', newline='') as stream:
        reasons = {r['txn_id']: r['review_reason'] for r in csv.DictReader(stream)}
    paired = {i for p in read(root / 'pairs.jsonl') for i in (p['txn_a'], p['txn_b'])}
    rows, spend, by_reason, outflow = [], defaultdict(Decimal), defaultdict(int), Decimal(0)
    for t in tx:
        d = decisions[t['merchant_key']]; m = models[t['merchant_key']]
        status = reasons.get(t['txn_id'], 'auto'); amount = Decimal(t['amount'])
        blind = status == 'audit'
        if status != 'auto': by_reason[status] += 1
        if amount < 0:
            outflow += amount; spend[d['category'] or 'unresolved'] += -amount
        rows.append({'date': t['txn_date'], 'account': t['account'], 'desc': t['raw_description'],
                     'merchant': t['merchant_key'], 'amt': float(amount), 'status': status,
                     'cat': '' if blind else d['category'], 'a': '' if blind else m.get('sonnet', ''),
                     'b': '' if blind else m.get('opus', ''), 'pair': t['txn_id'] in paired})
    dates = sorted(t['txn_date'] for t in tx)
    data = {'rows': rows,
            'spend': [[k, float(v)] for k, v in sorted(spend.items(), key=lambda x: -x[1])],
            'reasons': sorted(by_reason.items(), key=lambda x: -x[1]),
            'meta': {'tx': len(tx), 'groups': len(decisions), 'auto': sum(r['status'] == 'auto' for r in rows),
                     'queued': sum(r['status'] != 'auto' for r in rows), 'pairs': len(paired) // 2,
                     'out': float(outflow), 'range': (dates[0] + ' to ' + dates[-1]) if dates else ''}}
    # Escape '<' so no description can close the JSON script element.
    payload = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(PAGE.replace('__DATA__', payload), encoding='utf-8')
    return {'rows': len(rows), 'bytes': out.stat().st_size}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    try:
        out = args.out or home() / 'report.html'
        print(json.dumps({**build(out), 'out': str(out)})); return 0
    except Exception:
        print(json.dumps({'errors': 1})); return 1


if __name__ == '__main__':
    raise SystemExit(main())
