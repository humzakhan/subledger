"""Independent literal-input and repaired-world audits for this pilot population."""
from __future__ import annotations
import csv,json,re,unicodedata,hashlib,random
from collections import Counter
from datetime import datetime
from decimal import Decimal,ROUND_HALF_UP
from pathlib import Path
ROOT=Path('/mnt/f/projects/finance-models-data/synthetic/v3.3-full/batches/pilot-001')

def read(path):return json.loads(path.read_text())
def records(path):
    with path.open() as stream:
        for line in stream:yield json.loads(line)
def fold(text):return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())
def audit():
    bad={name:[] for name in ['evidenced_but_null','summary_schema','sign_dialect','descriptor','installment','interest_and_address','masked_card_and_product','identical_input_labels']}
    total=Counter()
    metadata_cache={}
    input_labels={}
    code_words={'CAD':'canadian dollars','USD':'us dollars','MXN':'mexican pesos','JPY':'japanese yen'}
    for path in (ROOT/'tasks/llm').glob('*.jsonl'):
        for row in records(path):
            total['llm']+=1
            user=next(m['content'] for m in row['messages'] if m['role']=='user')
            target=json.loads(next(m['content'] for m in row['messages'] if m['role']=='assistant'))
            input_key=hashlib.sha256(json.dumps([m for m in row['messages'] if m['role']!='assistant'],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            label_key=hashlib.sha256(json.dumps(target,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            if input_key in input_labels and input_labels[input_key][0]!=label_key:bad['identical_input_labels'].append([input_labels[input_key][1],row['id']])
            else:input_labels[input_key]=(label_key,row['id'])
            text=fold(user)
            if re.search(r'\bTRANSIT[:\s]+0{5}\b',user,re.I):bad['descriptor'].append(row['id']+':zero-transit')
            lines=dict(re.findall(r'^\[(p\d+l\d+)\] (.*)$',user,re.M))
            state_match=re.search(r'<state>(.*?)</state>',user,re.S)
            state=json.loads(state_match[1]) if state_match else {}
            codes=[code for code,words in code_words.items() if re.search(r'\b'+code+r'\b',user) or words in text]
            if len(codes)==1 and ('post_date' in user or 'Date comptable' in user) and target['metadata'].get('currency') is None:bad['evidenced_but_null'].append([row['id'],'metadata.currency'])
            header=next((v for v in lines.values() if 'post_date' in v or 'Date comptable' in v),None)
            parsed={}
            if header:
                delimiter=max(',;\t|',key=header.count);cols=next(csv.reader([header],delimiter=delimiter))
                for ref,value in lines.items():
                    cells=next(csv.reader([value],delimiter=delimiter))
                    if len(cells)==len(cols) and cells!=cols:parsed[ref]=dict(zip(cols,cells))
            context_match=re.search(r'<context>(.*?)</context>',user,re.S)
            context=fold(context_match[1]) if context_match else ''
            parent=row['source_id']
            if parent not in metadata_cache:
                receipt_path=ROOT/'docs'/path.stem/row['household']/(parent+'.json')
                metadata_cache[parent]=[]
                if receipt_path.exists():
                    receipt=read(receipt_path)
                    for artifact in receipt['artifacts']:
                        if artifact['kind'] not in ('pdf','capture','package'):continue
                        meta=read(ROOT/artifact['sidecar'])
                        if meta.get('expected_extraction'):
                            st=meta['expected_extraction']['statement']
                            metadata_cache[parent].append({key:st.get(key+'_raw') or st.get(key) for key in ('institution','product','period_start','period_end','currency')})
                        elif meta.get('printed'):
                            f=meta['printed']['fields']
                            truth=read(ROOT/meta['truth_path'])
                            import layout
                            product_truth={**truth,'product':'combined' if truth.get('accounts') else truth['product']}
                            product=layout._product_name(product_truth,meta['layout']['family'],random.Random(0))
                            metadata_cache[parent].append({'institution':read(ROOT/meta['truth_path'])['institution']['name'],'product':product,'period_start':f.get('period_start'),'period_end':f.get('period_end'),'currency':f.get('currency_evidence')})
            for candidates in metadata_cache[parent]:
                for key,raw in candidates.items():
                    haystack=text if key=='currency' else context
                    literal=bool(raw) and fold(str(raw)) in haystack
                    if key=='currency' and raw and str(raw).strip()!='$':
                        needle=re.sub(r'\s+','',fold(str(raw)))
                        literal=needle in re.sub(r'\s+','',haystack) if not re.fullmatch(r'[a-z]{3}',needle) else bool(re.search(r'(?<!\w)'+re.escape(needle)+r'(?!\w)',haystack))
                    if literal and target['metadata'].get(key) is None:
                        bad['evidenced_but_null'].append([row['id'],'metadata.'+key])
            for i,txn in enumerate(target.get('transactions') or []):
                data=next((parsed[ref] for ref in txn['evidence_refs'] if ref in parsed),{})
                for field,aliases in [('transaction_date',('trans_date','Date opération')),('posting_date',('post_date','Date comptable'))]:
                    raw=next((data[k] for k in aliases if k in data),'')
                    # Literal ISO or a day >12 resolves independently of state.
                    literal=False
                    if re.fullmatch(r'\d{4}-\d{2}-\d{2}',raw):
                        try:datetime.strptime(raw,'%Y-%m-%d');literal=True
                        except ValueError:pass
                    parts=re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})',raw)
                    literal=literal or bool(parts and (int(parts[1])>12 or int(parts[2])>12 or parts[1]==parts[2] or state.get('date_convention')))
                    if literal and txn.get(field) is None:bad['evidenced_but_null'].append([row['id'],f'transactions[{i}].{field}'])
                local=' '.join(lines[ref] for ref in txn['evidence_refs'] if ref in lines)
                explicit_date=re.search(r'\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}[- ](?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[- ]\d{4})\b',local,re.I)
                if explicit_date and txn.get('posting_date') is None and txn.get('transaction_date') is None:
                    bad['evidenced_but_null'].append([row['id'],f'transactions[{i}].printed_date'])
                if txn.get('account') is None and (state.get('account_section') or data.get('account') or data.get('Compte')):bad['evidenced_but_null'].append([row['id'],f'transactions[{i}].account'])
                if txn.get('currency') is None and (data.get('currency') or data.get('Devise')):bad['evidenced_but_null'].append([row['id'],f'transactions[{i}].currency'])
            for item in target.get('summary') or []:
                if item['field'] in ('interest_rate','apr') or item['field'] in ('annual_interest_rate','daily_periodic_rate','interest_charged') and not item.get('rate_type'):
                    bad['summary_schema'].append(row['id'])
                if item['field']=='interest_charged' and item['unit'] not in ('amount',):bad['summary_schema'].append(row['id'])
            if target['metadata'].get('product') and 'financial services' in target['metadata']['product'].lower():bad['masked_card_and_product','identical_input_labels'].append(row['id'])
    for path in (ROOT/'docs').glob('*/*/*.csv.json'):
        meta=read(path);spec=meta['dialect'];raw=(ROOT/meta['path']).read_text(encoding=spec['encoding']);signs=set()
        for cells in csv.reader(raw.splitlines(),delimiter=spec['delimiter']):
            for cell in cells:
                if re.fullmatch(r'\([\d., ]+\)',cell):signs.add('parentheses')
                if re.fullmatch(r'[\d., ]+-',cell):signs.add('trailing')
                if re.fullmatch(r'-[\d., ]+',cell):signs.add('leading')
        if len(signs)>1:bad['sign_dialect'].append(meta['truth_id'])
        if 'Date comptable' in spec['columns'].values() and spec['date_format'].startswith('%m/'):bad['descriptor'].append(meta['truth_id'])
        total['csv']+=1
    provinces={'AB','BC','MB','NB','NL','NS','NT','NU','ON','PE','QC','SK','YT'}
    for hp in (ROOT/'households').iterdir():
        world=read(hp/'world.json');ledger=list(records(hp/'ledger.jsonl'));accounts={a['id']:a for a in world['accounts']}
        counts=Counter(r['account'] for r in ledger)
        for a in accounts.values():
            if not counts[a['id']]:bad['descriptor'].append(a['id']+':empty-generator-slot')
            if world.get('region')=='ca' and a['institution'].get('region_code') not in provinces:bad['interest_and_address'].append(a['id']+':foreign-mailing-address')
            if a['product']=='credit_card' and re.fullmatch(r'\d{16}',a['account_number'].replace(' ','')):bad['masked_card_and_product','identical_input_labels'].append(a['id'])
        merchants={m['merchant_id']:m for m in world.get('merchants',[])}
        from v33_descriptors import CATEGORY_NAMES
        for r in ledger:
            desc=r['description'].upper()
            if re.search(r'FICTIONAL|SYNTHETIC|FIXTURE|MIXED SIGN EXAMPLE',desc):bad['descriptor'].append(r['id'])
            if re.search(r'\bTRANSFER TO\b',desc) and Decimal(r['amount'])>0 or re.search(r'\bTRANSFER FROM\b',desc) and Decimal(r['amount'])<0:bad['descriptor'].append(r['id'])
            if (re.search(r'\bVERS\b|\bENVOYE A\b',desc) and Decimal(r['amount'])>0) or (re.search(r'\bDEPUIS\b|\bRECU DE\b',desc) and Decimal(r['amount'])<0):bad['descriptor'].append(r['id']+':transfer-direction')
            merchant=merchants.get(r.get('merchant_id'))
            if merchant and r['kind'] in ('purchase','refund','chargeback') and merchant['category_seed']!='cash_atm' and not desc.startswith('AMZN MKTP CA*'):
                nouns=[CATEGORY_NAMES[merchant['category_seed']]]
                if merchant['category_seed']=='dining_coffee':nouns+=['COFFEE','DINING']
                if not any(noun in desc for noun in nouns):bad['descriptor'].append(r['id']+':missing-business-noun')
            if r['kind']=='interest' and accounts[r['account']]['product'] in ('credit_card','line_of_credit','heloc'):
                expected=Decimal(0) if r.get('previous_cycle_paid_in_full') else Decimal(r['interest_basis'])*Decimal(r['interest_apr'])*Decimal(r['interest_days'])/Decimal('36500')
                expected=expected.quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)
                if abs(abs(Decimal(r['amount']))-expected)>Decimal('.01'):bad['interest_and_address'].append(r['id'])
        by_id={r['id']:r for r in ledger}
        for link in records(hp/'links.jsonl'):
            if int(link.get('installments','1'))>1:
                bad['installment'].append(link['id']+':remaining-tranche')
        total['ledger']+=len(ledger)
    if not total['llm']:
        for name in ('evidenced_but_null','summary_schema','identical_input_labels'):bad[name].append('missing-LLM-population')
    if not total['csv']:bad['sign_dialect'].append('missing-CSV-population')
    if not total['ledger']:
        for name in ('descriptor','installment','interest_and_address','masked_card_and_product'):bad[name].append('missing-world-population')
    result={'schema':'v33-pilot-new-gates-1','population':dict(total),'gates':{name:{'violations':len(issues),'pass':not issues,'examples':issues[:100]} for name,issues in bad.items()}}
    (ROOT/'reports/new_gates.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
if __name__=='__main__':
    result=audit()
    print(json.dumps({name:gate['violations'] for name,gate in result['gates'].items()}))
    raise SystemExit(any(not gate['pass'] for gate in result['gates'].values()))
