"""Loopback HTTP interface. No assets or requests leave this server."""
from __future__ import annotations

import argparse
import csv
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import secrets
import webbrowser

from finlab.lab.paths import real_root
from . import CATEGORIES, Queue, merchant_key

PAGE = r'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>Category review</title>
<style>body{font:18px system-ui;max-width:950px;margin:2rem auto;padding:1rem;background:#f4f6f8;color:#172435}button,select{font:inherit;padding:.6rem;margin:.3rem}article{background:white;padding:1.5rem;border-radius:12px}table{width:100%;text-align:left}td{padding:.5rem;overflow-wrap:anywhere}progress{width:100%}.muted{color:#526174}#error{color:#a00}summary{cursor:pointer}</style>
<h1>Category review</h1><p id="progress"></p><progress id="bar"></progress>
<p class="muted">A: focus Accept all · C: category · I: individual rows · S: skip. Every save requires a click. Ctrl+C in the console stops the server.</p>
<p id="error" role="alert"></p><article id="card"></article>
<script>
let state, offset=0; const $=id=>document.getElementById(id);
function el(tag,text,parent){let e=document.createElement(tag);e.textContent=text;if(parent)parent.append(e);return e;}
async function request(path,body){let r=await fetch(location.pathname+path,{method:body?'POST':'GET',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined});if(!r.ok)throw Error('Request refused. The queue may have changed; restart if needed.');return r.json();}
function options(parent){let s=el('select','',parent);s.setAttribute('aria-label','Category');for(let c of state.categories){let o=el('option',c,s);o.value=c;}return s;}
function button(text,parent,fn){let b=el('button',text,parent);b.onclick=fn;return b;}
async function decide(action,ids,category){try{await request('decision',{action,ids,category,group:state.group});offset=0;await load();}catch(e){$('error').textContent=e.message;}}
function samples(rows,parent,individual=false){let t=el('table','',parent);let h=el('tr','',t);for(let s of ['Descriptor','Amount','Date',...(individual?['Review']:[])])el('th',s,h);for(let row of rows){let tr=el('tr','',t);for(let key of ['raw_description','amount','txn_date'])el('td',row[key],tr);if(individual){let td=el('td','',tr),s=options(td);s.value=row.corrected_category||row.category;button('Save row',td,()=>decide('save',[row.index],s.value));}}}
async function load(){state=await request('state');$('error').textContent='';let p=state.stats;$('progress').textContent=`${p.reviewed} / ${p.total} rows reviewed · ${p.groups_reviewed} / ${p.groups_total} groups reviewed · ${p.groups_left} groups left`;$('bar').max=p.total||1;$('bar').value=p.reviewed;let card=$('card');card.replaceChildren();if(!state.rows.length){el('p','No groups left in this session.',card);button('Revisit skipped groups',card,()=>decide('reset',[]));return;}
el('h2',state.merchant||'(unnamed merchant)',card);el('p',`${state.count} rows · suggestions: ${state.suggestions} · confidence: ${state.confidence}`,card);samples(state.rows.slice(0,5),card);button('Accept all (A)',card,()=>decide('save',null,null)).id='accept';let s=options(card);s.id='category';s.value=state.rows[0].corrected_category||state.rows[0].category;button('Apply category to all',card,()=>decide('save',null,s.value));button('Skip (S)',card,()=>decide('skip',[])).id='skip';let d=el('details','',card);d.id='individual';el('summary','Mark rows individually (I)',d);let section=el('div','',d);function render(){section.replaceChildren();samples(state.rows.slice(offset,offset+25),section,true);el('p',`${offset+1}–${Math.min(offset+25,state.rows.length)} of ${state.rows.length}`,section);if(offset)button('Previous rows',section,()=>{offset-=25;render();});if(offset+25<state.rows.length)button('Next rows',section,()=>{offset+=25;render();});}render();}
document.addEventListener('keydown',e=>{if(e.repeat||['INPUT','SELECT','TEXTAREA','BUTTON'].includes(e.target.tagName))return;let k=e.key.toLowerCase();if(k==='a')$('accept')?.focus();if(k==='s')$('skip')?.click();if(k==='c')$('category')?.focus();if(k==='i'&&$('individual')){$('individual').open=!$('individual').open;} });
load().catch(()=>{$('error').textContent='Unable to load queue.';});
</script></html>'''


def make_server(queue: Queue) -> HTTPServer:
    token = secrets.token_urlsafe(32)

    def current() -> list[int]:
        return next((ids for ids in queue.groups()
                     if merchant_key(queue.rows[ids[0]]['merchant_clean']) not in queue.skipped), [])

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            pass  # Never log URLs, content or row-level errors.

        def reply(self, status: int, content: bytes, kind: str = 'application/json') -> None:
            self.send_response(status)
            self.send_header('Content-Type', kind + '; charset=utf-8')
            self.send_header('Content-Length', str(len(content)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(content)

        def allowed(self) -> bool:
            return self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}' and self.path.startswith('/' + token + '/')

        def do_GET(self) -> None:
            if not self.allowed():
                self.reply(403, b'{}')
                return
            if self.path == '/' + token + '/':
                self.reply(200, PAGE.encode(), 'text/html')
            elif self.path == '/' + token + '/state':
                ids = current()
                rows = [dict(queue.rows[i], index=i) for i in ids]
                payload = {'stats': queue.stats(), 'categories': CATEGORIES, 'rows': rows,
                           'group': ids[0] if ids else None, 'count': len(ids),
                           'merchant': rows[0]['merchant_clean'] if rows else '',
                           'suggestions': ', '.join(sorted({r['category'] for r in rows})),
                           'confidence': ', '.join(sorted({r['confidence'] for r in rows}))}
                self.reply(200, json.dumps(payload).encode())
            else:
                self.reply(404, b'{}')

        def do_POST(self) -> None:
            origin = self.headers.get('Origin')
            if (not self.allowed() or self.path != '/' + token + '/decision'
                    or origin not in (None, f'http://127.0.0.1:{self.server.server_port}')
                    or self.headers.get('Content-Type') != 'application/json'):
                self.reply(403, b'{}')
                return
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 1024 * 1024:
                    raise ValueError('request_size')
                body = json.loads(self.rfile.read(length))
                ids = current()
                if body['action'] == 'reset':
                    queue.skipped.clear()
                else:
                    if not ids or body['group'] != ids[0]:
                        raise ValueError('stale_group')
                    if body['action'] == 'skip':
                        queue.skipped.add(merchant_key(queue.rows[ids[0]]['merchant_clean']))
                    elif body['action'] == 'save':
                        selected = body['ids'] if body['ids'] is not None else ids
                        if not isinstance(selected, list) or any(type(i) is not int or i not in ids for i in selected):
                            raise ValueError('selection')
                        queue.save(selected, body.get('category'))
                    else:
                        raise ValueError('action')
                self.reply(200, b'{}')
            except (ValueError, KeyError, TypeError, OSError):
                self.reply(409, b'{}')

    server = HTTPServer(('127.0.0.1', 0), Handler)
    server.timeout = 1
    server.review_url = f'http://127.0.0.1:{server.server_port}/{token}/'
    return server


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--queue', type=Path)
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--stats', action='store_true')
    args = parser.parse_args()
    try:
        queue = Queue(args.queue if args.queue is not None else real_root() / 'labels' / 'review.csv')
        print(json.dumps(queue.stats(), sort_keys=True))
        if args.stats:
            return 0
        with make_server(queue) as server:
            # This address is a local session capability; never contains queue data.
            print('Open local review: ' + server.review_url, flush=True)
            if not args.no_browser:
                webbrowser.open(server.review_url)
            server.serve_forever(poll_interval=0.5)
        return 0
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError, csv.Error, UnicodeError):
        print('Review unavailable; queue rejected or inaccessible.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
