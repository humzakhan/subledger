"""Twelve structural HTML layouts; manifest populated only at emission."""
from html import escape
from labels import row_ref

STYLES = (
 'body{font-family:serif} h1{border-bottom:4px solid #234}',
 'body{font-family:sans-serif} table{border:1px solid #888}',
 'body{font-family:monospace} h2{background:#ddd}',
 'body{font-family:serif} td{border-bottom:1px dotted #aaa}',
 'body{font-family:sans-serif} h1{text-align:center}',
 'body{font-family:monospace} table{border-left:6px solid #456}',
 'body{font-family:serif} th{background:#dde}',
 'body{font-family:sans-serif} h2{border:2px solid #567}',
 'body{font-family:monospace} td{padding:6px}',
 'body{font-family:serif} h1{letter-spacing:2px}',
 'body{font-family:sans-serif} tr:nth-child(even){background:#eee}',
 'body{font-family:monospace} h2{text-align:right}')

def render(fields: dict, layout: int) -> tuple[str, dict]:
    manifest = {}
    def emit(k):
        value = fields[k]
        if value is None:
            return ''
        manifest[k] = {'value': value, 'literal': value, 'row_ref':row_ref(k)}
        return escape(value)
    fr = fields['language'] == 'FR'
    out = ['<!doctype html><meta charset="utf-8"><style>@page{size:letter;margin:16mm} body{font-size:10pt} table{width:100%;border-collapse:collapse} td,th{text-align:left;padding:3px;font-size:8pt;white-space:nowrap} section+section{break-before:page} .continuation{break-before:page} '+STYLES[layout]+'</style>',
           '<h1>'+row_ref('institution')+' '+emit('institution')+'</h1>', '<p>'+row_ref('language')+' FICTITIOUS / FICTIF — '+emit('language')+' '+emit('country')+'</p>']
    accounts = sorted({k.split('.')[1] for k in fields if k.startswith('accounts.')})
    for a in accounts:
        p = f'accounts.{a}.'
        out.append('<section><h2>'+row_ref(p+'account')+' '+('Compte ' if fr else 'Account ')+emit(p+'account')+'</h2>')
        meta = [k for k in fields if k.startswith(p) and '.transactions.' not in k and k != p+'account']
        if layout % 3 == 0:
            out.append('<table>')
            for k in meta:
                if fields[k] is not None and not (layout % 2 and k.endswith('daily_rate')):
                    out.append('<tr><th>'+row_ref(k)+' '+escape(k.split('.')[-1])+'</th><td>'+emit(k)+'</td></tr>')
            out.append('</table>')
        else:
            out.append('<dl>' if layout % 3 == 1 else '<div>')
            for k in meta:
                if fields[k] is not None and not (layout % 2 and k.endswith('daily_rate')):
                    out.append('<p>'+row_ref(k)+' '+escape(k.split('.')[-1])+': '+emit(k)+'</p>')
            out.append('</dl>' if layout % 3 == 1 else '</div>')
        ids = sorted({int(k.split('.')[3]) for k in fields if k.startswith(p+'transactions.')})
        columns = ('date','posting_date','description','sign','amount')
        if layout % 4 == 1: columns = ('posting_date','date','description','amount','sign')
        if layout % 4 == 2: columns = ('description','date','posting_date','sign','amount')
        for start in range(0,len(ids),6):
            out.append('<div'+(' class="continuation"' if start else '')+'><h3>'+('Opérations' if fr else 'Transactions')+'</h3><table><tr>'+''.join('<th>'+c+'</th>' for c in ('Reference',)+columns)+'</tr>')
            for t in ids[start:start+6]:
                out.append('<tr><td>'+row_ref(p+f'transactions.{t}.date')+'</td>'+''.join('<td>'+emit(p+f'transactions.{t}.'+c)+'</td>' for c in columns)+'</tr>')
            out.append('</table></div>')
        out.append('</section>')
    return '\n'.join(out), manifest

