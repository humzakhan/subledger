"""Descriptor fingerprint contract shared by synthetic and external callers.

No file access; callers supply iterable rows. Missing monetary/month evidence is
reported as empty quantiles, never inferred from descriptor text.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from decimal import Decimal
from typing import Iterable

Q = ('p5', 'p25', 'p50', 'p75', 'p95')
PROVINCES = 'AB BC MB NB NL NS NT NU ON PE QC SK YT'.split()

def quantiles(values: list) -> dict:
    values = sorted(values)
    return {k: float(values[round((len(values)-1)*p)]) for k,p in zip(Q,(.05,.25,.5,.75,.95))} if values else {}

def flags(text: str) -> dict[str, bool]:
    return dict(digit=bool(re.search(r'\d', text)), star='*' in text,
                hash='#' in text, province_code=bool(re.search(r'\b('+'|'.join(PROVINCES)+r')\b',text)),
                url_like=bool(re.search(r'(?i)(?:www\.|\.(?:com|ca|net)\b)',text)),
                all_caps_word=bool(re.search(r'\b[A-Z]{2,}\b',text)),
                accented=any(ord(c)>127 and c.isalpha() for c in text),
                french_marker=bool(re.search(r'\b(VIREMENT|PAIEMENT|PRELEVEMENT|DEPOT|FRAIS|ACHAT|RETRAIT)\b',text.upper())))

def prefix_shape(text: str) -> str:
    return re.sub(r'\d','9', re.sub(r'[^\W\d_]', 'X', text[:6], flags=re.UNICODE))

def processor(text: str) -> str | None:
    m = re.match(r'^(SQ|TST|PAYPAL|GOOGLE|APPLE|AMZN|UBER|DD|SP)\s*\*',text)
    return m[1] if m else ('OTHER_STAR' if '*' in text[:12] else None)

def fingerprint(rows: Iterable[dict]) -> dict:
    rows = list(rows)
    n = len(rows)
    cats=Counter(r['category'] for r in rows)
    accounts=Counter(r.get('account_type','unknown') for r in rows)
    def shapes(rs: list[dict]) -> dict:
        return {'length_chars_q':quantiles([len(r['raw_description']) for r in rs]),
                'shape_flags':{k:sum(flags(r['raw_description'])[k] for r in rs)/len(rs) if rs else 0 for k in flags('')}}
    amounts=defaultdict(list)
    repeats=Counter(r.get('merchant_group',r.get('raw_description')) for r in rows)
    bins=Counter()
    for count in repeats.values():
        bins['1' if count==1 else '2-3' if count<=3 else '4-10' if count<=10 else '>10']+=count
    for r in rows:
        if r.get('amount') is not None: amounts[r['category']].append(abs(Decimal(str(r['amount']))))
    descriptions=[r['raw_description'] for r in rows]
    months=Counter((r.get('account_id'),r.get('statement_month')) for r in rows if r.get('statement_month'))
    tail={k:sum(bool(r.get('render_fields',{}).get(k)) for r in rows)/n if n else 0
          for k in ('store_number_share','city_tail_share','province_tail_share','phone_in_city_share')}
    return dict(version='v6-fingerprint-1',category_mix={c:v/n for c,v in cats.items()},
        account_type_by_category={c:{a:sum(r['category']==c and r.get('account_type')==a for r in rows)/v for a in ('credit_card','chequing')} for c,v in cats.items()},
        account_type_mix={a:accounts[a]/n if n else 0 for a in ('credit_card','chequing')},
        **shapes(rows),tokens_q=quantiles([len(d.split()) for d in descriptions]),
        prefix_shapes={k:v/n for k,v in Counter(map(prefix_shape,descriptions)).items()},tail=tail,
        processor_prefix_share={k:sum(processor(d)==k for d in descriptions)/n if n else 0 for k in ('SQ','TST','PAYPAL','GOOGLE','APPLE','AMZN','UBER','DD','SP','OTHER_STAR')},
        amount_q_by_category={c:{**quantiles(v),'n':len(v)} for c,v in amounts.items()},
        round_amount_share=sum(Decimal(str(r['amount']))%1==0 for r in rows if r.get('amount') is not None)/sum(r.get('amount') is not None for r in rows) if amounts else 0,
        merchant_repeat_rows_share={k:bins[k]/n if n else 0 for k in ('1','2-3','4-10','>10')},
        txn_per_statement_month_q=quantiles(list(months.values())),
        by_account_type={a:shapes([r for r in rows if r.get('account_type')==a]) for a in ('credit_card','chequing')})
