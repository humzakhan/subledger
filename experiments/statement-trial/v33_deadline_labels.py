"""Full v3.2 deterministic text relabeling. No world/PDF/OCR execution."""
from __future__ import annotations
import csv,io,json,re,hashlib,unicodedata
from copy import deepcopy
from collections import Counter
from decimal import Decimal
from v33_evidence import numeric_date,CURRENCIES
from v33_extract import money
LINE=re.compile(r'^\[(p\d+l\d+)\] (.*)$',re.M)
MONTH=r'(?:Jan(?:uary|v(?:ier)?)?|Feb(?:ruary)?|F[eé]vr?(?:ier)?|Mar(?:ch|s)?|Apr(?:il)?|Avr(?:il)?|May|Mai|Jun(?:e)?|Juin|Jul(?:y)?|Juil(?:let)?|Aug(?:ust)?|Ao[uû]t|Sep(?:t(?:ember|embre)?)?|Oct(?:ober|obre)?|Nov(?:ember|embre)?|D[eé]c(?:ember|embre)?)'
DATE=re.compile(r'(?<!\w)(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(?:/\d{2,4})?|\d{1,2}[- ]?'+MONTH+r'(?:[- ,]*\d{4})?|'+MONTH+r'[- ]?\d{1,2}(?:,?\s*\d{4})?)(?!\w)',re.I)
PRODUCT=re.compile(r'FICTIVA EXAMPLE CREDIT CARD|Fictional reward credit card|Fictiva Chequing Account|(?:Visa|Mastercard|Card) (?:Travel Rewards|No Fee|Classic|Gold|Platinum|Cashback|Infinite|Student)(?:\s*[–-]\s*carte de cr[eé]dit)?|Personal Line of Credit|Marge de cr[eé]dit personnelle|Business Chequing|Small Business Plan|Commercial Operating Account|Everyday Chequing|Value Plus|Unlimited Chequing|Basic Banking|Student Chequing|High Interest Savings|Tax-Free Savings|Everyday Savings|Goal Saver|Compte ch[eè]ques courant|Forfait Valeur|Compte illimit[eé]|Compte de base|[EÉ]pargne [aà] int[eé]r[eê]t [eé]lev[eé]|Compte d.[eé]pargne libre d.imp[oô]t|[EÉ]pargne quotidienne|But [eé]pargne',re.I)
MONEY=re.compile(r'(?<![\w])[-+]?\(?\s*(?:CA\$|US\$|\$)?\s*\d[\d, .\u00a0\u202f]*[.,]\d{2}\)?-?(?:\s*(?:CR|DR))?(?![\w])',re.I)
NOUNS=('MARKET','COFFEE','DINING','RETAIL','STORE','SHOP','PHARMACY','FUEL','TRANSIT','SALON','ACADEMY','THEATRE','AIR','SERVICES','ADVISORY','COLLECTIVE','SOFTWARE','ENERGY','REVENUE','FOUNDATION','HOMES','RENTALS','PROPERTIES','MANAGEMENT','PAYROLL','PAYMENT','TRANSFER','VIREMENT','INTERAC','RETRAIT','WITHDRAWAL','DEPOSIT','INTEREST','FRAIS','ABONNEMENT','LO YER','LOYER','RENT','ELECTRONICS','HARDWARE','BISTRO','CAFE')

def fold(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def compact(s):return re.sub(r'\s+','',fold(s))
def num(raw):
    try:return money(raw)
    except (ValueError,ArithmeticError):return None

def csv_view(user):
    lines=dict(LINE.findall(user));header_ref=next((ref for ref,t in lines.items() if ('post_date' in t or 'Date comptable' in t)),None)
    if not header_ref:return None
    header=lines[header_ref];delimiter=max(',;\t|',key=header.count)
    columns=next(csv.reader([header],delimiter=delimiter));basecols=[c.split(' (')[0] for c in columns]
    ordered=sorted(lines,key=lambda ref:tuple(map(int,re.findall(r'\d+',ref))))
    datarefs=[ref for ref in ordered if ref!=header_ref]
    records=[]
    for start in range(len(datarefs)):
        # Records are consumed once, including wrapped quoted fields.
        if records and start<=records[-1][2]:continue
        for stop in range(start,min(start+6,len(datarefs))):
            text='\n'.join(lines[r] for r in datarefs[start:stop+1])
            try:values=list(csv.reader(io.StringIO(text),delimiter=delimiter,strict=True))
            except csv.Error:continue
            if len(values)==1 and len(values[0])==len(columns):
                records.append((datarefs[start:stop+1],dict(zip(basecols,values[0])),stop));break
    return lines,header_ref,columns,basecols,delimiter,records

def fix_description(desc,amount=None,repair_stem=None):
    if repair_stem:desc=repair_stem(desc)
    if re.search('FICTIONAL|MIXED SIGN EXAMPLE|FIXTURE|SYNTHETIC',desc,re.I):
        if re.search(r'RENT|LOYER|HOMES',desc,re.I):desc='HARBOURVIEW PROPERTY MANAGEMENT'
        elif re.search(r'PAYROLL|PAIE',desc,re.I):desc='PAYROLL AURORA BUSINESS SERVICES'
        else:desc='NORTHVIEW GENERAL STORE'
    if amount is not None:
        incoming=Decimal(amount)>0
        desc=re.sub(r'\bTRANSFER (?:TO|FROM)\b','TRANSFER FROM' if incoming else 'TRANSFER TO',desc,flags=re.I)
        desc=re.sub(r'\bE-TRANSFER (?:TO|FROM)\b','E-TRANSFER FROM' if incoming else 'E-TRANSFER TO',desc,flags=re.I)
    return desc.replace('\n',' / ')

def rewrite_csv(user,spec,repair_stem=None):
    parsed=csv_view(user)
    if not parsed:return user,{},None
    lines,header_ref,columns,keys,delimiter,records=parsed
    french='Date comptable' in keys;date_format='%d/%m/%Y' if french else '%Y-%m-%d'
    convention='DMY' if french else None
    import datetime
    replacements={};lookup={}
    newcols=[c+' (JJ/MM/AAAA)' if french and c in ('Date comptable','Date opération') else c for c in keys]
    buf=io.StringIO();csv.writer(buf,delimiter=delimiter,lineterminator='').writerow(newcols);replacements[header_ref]=buf.getvalue()
    for refs,data,_ in records:
        if data.get('id')=='SUMMARY':continue
        for key in ('post_date','trans_date','Date comptable','Date opération'):
            if key in data:
                try:data[key]=datetime.datetime.strptime(data[key],spec['date_format']).strftime(date_format)
                except ValueError:pass
        amount=None
        for key in ('amount','Montant','debit','Débit','credit','Crédit'):
            if key in data and data[key]:
                value=num(data[key])
                if value is not None:
                    if key in ('debit','Débit'):amount=str(-abs(Decimal(value)))
                    else:amount=value
                    data[key]=value.replace('.',',') if spec.get('decimal_comma') else value
        dkey=next((k for k in ('description','Libellé') if k in data),None)
        if dkey:
            desc=data[dkey]
            if spec.get('description_encoding')=='ascii-backslash-escapes':
                try:desc=desc.encode('ascii').decode('unicode_escape')
                except (UnicodeError,ValueError):pass
            data[dkey]=fix_description(desc,amount,repair_stem)
        buf=io.StringIO();csv.writer(buf,delimiter=delimiter,lineterminator='').writerow([data[k] for k in keys])
        replacements[refs[0]]=buf.getvalue()
        for ref in refs[1:]:replacements[ref]=''
        for ref in refs:lookup[ref]=data
    user=LINE.sub(lambda m:'['+m[1]+'] '+replacements.get(m[1],m[2]),user)
    if convention:
        user=re.sub(r'<state>(.*?)</state>',lambda m:'<state>'+json.dumps({**json.loads(m[1]),'date_convention':convention},ensure_ascii=False,separators=(',',':'))+'</state>',user,flags=re.S)
    return user,lookup,convention

def relabel(example,spec=None,summary_mapper=None,repair_stem=None):
    row=deepcopy(example);user_message=next(m for m in row['messages'] if m['role']=='user');assistant=next(m for m in row['messages'] if m['role']=='assistant')
    original=json.dumps(row['messages'],ensure_ascii=False)
    target=json.loads(assistant['content']);user=user_message['content'];lookup={}
    if row['input_format']=='csv' and spec:user,lookup,_=rewrite_csv(user,spec,repair_stem)
    lines=dict(LINE.findall(user));state_match=re.search(r'<state>(.*?)</state>',user,re.S);state=json.loads(state_match[1]) if state_match else {}
    convention=state.get('date_convention');modes=set()
    if re.search(r'\b(?:DD|JJ)/MM\b',user):modes.add('DMY')
    if re.search(r'\bMM/DD\b',user):modes.add('MDY')
    for a,b in re.findall(r'(?<!\d)(\d{1,2})/(\d{1,2})(?:/\d{2,4})?(?!\d)',user):
        if int(a)>12:modes.add('DMY')
        if int(b)>12:modes.add('MDY')
    if len(modes)==1:convention=next(iter(modes))
    metadata=target['metadata'];meta_refs=list(metadata.get('evidence_refs',[]));context=re.search(r'<context>(.*?)</context>',user,re.S);context_lines=dict(LINE.findall(context[1])) if context else {}
    header_lines={**context_lines,**{r:t for r,t in lines.items() if int(re.findall(r'l(\d+)',r)[0])<=18}}
    for ref,text in header_lines.items():
        institution=None
        if re.match(r'^BANQUE\b',text,re.I):institution=re.split(r'\s+(?:P\.?O\.?|Page\s+\d)',text)[0]
        else:
            m=re.match(r'^(.*?\bBANK)\b',text,re.I)
            if m:institution=m[1]
        if re.search(r'\bFICTIVA\b',text,re.I) and not institution:institution='FICTIVA'
        if institution and (metadata.get('institution') is None or metadata.get('institution') in ('American Express','Tangerine')):metadata['institution']=institution;meta_refs.append(ref)
        product=PRODUCT.search(text)
        if product and metadata.get('product') is None:metadata['product']=product[0];meta_refs.append(ref)
        if metadata.get('product') is None and re.search(r'ACCOUNT STATEMENT|CREDIT CARD STATEMENT|RELEV[EÉ] DE (?:COMPTE|CARTE)',text,re.I):metadata['product']=text;meta_refs.append(ref)
        tokens=DATE.findall(text)
        if len(tokens)==2 and (re.search(r'period|période|\bto\b|\bau\b|\s[-–]\s',text,re.I) or not re.search(r'\b(?:PAYMENT|PURCHASE|WITHDRAWAL|DEPOSIT)\b',text,re.I)):
            end=numeric_date(tokens[1],convention)
            start=numeric_date(tokens[0],convention,metadata.get('period_start'),end or metadata.get('period_end'))
            if end and not start:
                from datetime import date,timedelta
                lo=(date.fromisoformat(end)-timedelta(days=70)).isoformat();start=numeric_date(tokens[0],convention,lo,end)
            if start and end and start<=end:
                if metadata.get('period_start') is None:metadata['period_start']=start;meta_refs.append(ref)
                if metadata.get('period_end') is None:metadata['period_end']=end;meta_refs.append(ref)
    if metadata.get('product'):metadata['product']=re.sub(r'\s*Fictional financial services\s*','',metadata['product'],flags=re.I).strip()
    currency_codes=set()
    for data in lookup.values():
        code=data.get('currency') or data.get('Devise')
        if code:currency_codes.add(code)
    if not currency_codes:
        for code,pattern in CURRENCIES.items():
            if any(re.search(pattern,text,re.I) and (re.search('dollars|pesos|currency|devise|CA\\$|US\\$|\\$\\s*(?:CA|US)',text,re.I)) for text in header_lines.values()):currency_codes.add(code)
    if metadata.get('currency') is None and len(currency_codes)==1:
        code=next(iter(currency_codes));metadata['currency']=code
        meta_refs.extend(ref for ref,text in lines.items() if re.search(CURRENCIES.get(code,r'\b'+re.escape(code)+r'\b'),text,re.I))
    metadata['evidence_refs']=list(dict.fromkeys(meta_refs))
    for txn in target.get('transactions') or []:
        refs=txn['evidence_refs'];data=next((lookup[r] for r in refs if r in lookup),{})
        if data:
            for field,names in [('transaction_date',('trans_date','Date opération')),('posting_date',('post_date','Date comptable'))]:
                raw=next((data[k] for k in names if k in data),None)
                if raw:txn[field]=numeric_date(raw,convention)
            txn['account']=data.get('account') or data.get('Compte') or txn.get('account')
            txn['currency']=data.get('currency') or data.get('Devise') or txn.get('currency')
            txn['description']=data.get('description') or data.get('Libellé') or txn.get('description')
            for key in ('amount','Montant','debit','Débit','credit','Crédit'):
                if data.get(key):
                    value=num(data[key]);txn['raw_amount']=data[key]
                    if value is not None:txn['amount']=txn['posted_amount']=str(-abs(Decimal(value))) if key in ('debit','Débit') else value
        else:
            local=' '.join(lines[r] for r in refs if r in lines)
            if not DATE.search(local):
                for ref in list(refs):
                    p,l=map(int,re.findall(r'\d+',ref));following=f'p{p}l{l+1}'
                    text=lines.get(following,'');match=DATE.search(text)
                    if match and not re.search(r'[A-Za-z]',MONEY.sub('',text.replace(match[0],''))):local+=' '+text;refs.append(following);break
            dates=[numeric_date(t,convention,metadata.get('period_start'),metadata.get('period_end')) for t in DATE.findall(local)]
            dates=[d for d in dates if d]
            if len(dates)>=2:
                txn['transaction_date']=txn.get('transaction_date') or dates[0];txn['posting_date']=txn.get('posting_date') or dates[1]
            elif len(dates)==1 and not txn.get('transaction_date') and not txn.get('posting_date'):
                field='transaction_date' if re.search(r'transaction\s+date|date\s+(?:de\s+)?(?:transaction|opération)',user,re.I) else 'posting_date';txn[field]=dates[0]
            if txn.get('account') is None and state.get('account_section'):txn['account']=state['account_section']
            if txn.get('currency') is None:txn['currency']=metadata.get('currency')
    for index,item in enumerate(target.get('summary') or []):
        if item.get('account') is None and state.get('account_section'):item['account']=state['account_section']
        if item.get('currency') is None:item['currency']=metadata.get('currency')
        if item['field'] in ('interest_rate','apr','annual_rate','interest'):
            mapping=summary_mapper(item,index) if summary_mapper else None
            kind=mapping.get('rate_type') if mapping else None
            category=mapping.get('rate_category') if mapping else None
            if item['field']=='interest' or item.get('unit')=='amount':kind='interest_charged'
            elif not kind:kind='daily_periodic' if 'daily periodic' in fold(user) and item.get('value') is not None and Decimal(item['value'])<1 and len(str(item['value']).split('.')[-1])>=3 else 'annual'
            item.update(field='interest_charged' if kind=='interest_charged' else 'daily_periodic_rate' if kind=='daily_periodic' else 'annual_interest_rate',rate_type=kind,unit='amount' if kind=='interest_charged' else 'percent',rate_category=category if category and compact(category) in compact(user) else None)
    if target.get('answer') is not None and target['answer'].get('value') is None:
        question=user.split('Extract only this chunk')[0].lower();value=None;answer_refs=[]
        keys=[('currency','currency'),('institution','institution'),('product','product'),('period start','period_start'),('period end','period_end')]
        for needle,key in keys:
            if needle in question:value=metadata.get(key);answer_refs=metadata['evidence_refs'];break
        if value is None:
            refmatch=re.search(r'line (p\d+l\d+)',question)
            chosen=next((t for t in target.get('transactions') or [] if refmatch and refmatch[1] in t['evidence_refs']),None)
            if chosen:
                for needle,key in [('posting date','posting_date'),('transaction date','transaction_date'),('account','account')]:
                    if needle in question:value=chosen.get(key);answer_refs=chosen['evidence_refs'];break
        if value is not None:target['answer'].update(value=value,reason=None,evidence_refs=answer_refs)
    def resolved(path):
        obj=target
        try:
            for key in re.findall(r'[^.\[\]]+',path):obj=obj[int(key)] if isinstance(obj,list) else obj[key]
            return obj is not None
        except (KeyError,IndexError,ValueError,TypeError):return False
    target['unresolved']=[u for u in target.get('unresolved',[]) if not resolved(u['field'])]
    for u in target['unresolved']:
        if u.get('reason')=='ocr_error_or_unreviewed_image' and row['input_format'] not in ('capture',):u['reason']='not_read_from_this_printed_evidence'
    # Flags must describe this example, not an unseen negative transform.
    target['document_flags']=[flag for flag in target.get('document_flags',[]) if flag not in ('missing_page','duplicated_page','damaged_amount')]
    if '[amount obscured]' in user:target['document_flags'].append('damaged_amount')
    target['schema']='tickmark-extract-3'
    for m in row['messages']:
        if m['role']=='system':m['content']=m['content'].replace('tickmark-extract-2','tickmark-extract-3')
    user_message['content']=user;assistant['content']=json.dumps(target,ensure_ascii=False,separators=(',',':'))
    row.pop('scoring_rows',None)
    row['v33_lineage']={'base_example_sha256':hashlib.sha256(json.dumps(example,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'base_source_sha256':example['source_sha256'],'input_sha256':hashlib.sha256(user.encode()).hexdigest(),'policy':'v33-text-filter-1'}
    return row,int(original!=json.dumps(row['messages'],ensure_ascii=False))
