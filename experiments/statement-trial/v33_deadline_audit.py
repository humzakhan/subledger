"""Population audit of final text-only v3.3; no rendering or OCR."""
from __future__ import annotations
import json,re,hashlib,csv
from collections import Counter,defaultdict
from decimal import Decimal
from pathlib import Path
from jsonschema import Draft202012Validator
from v33_deadline_build import ROOT,BASE,SPLITS,read,records,dump,Descriptors,defects
from v33_deadline_labels import LINE,DATE,PRODUCT,fold,csv_view,MONEY
from v33_evidence import numeric_date
from v33_deadline_qa import bind
from v33_deadline_policy import PATTERN
from copy import deepcopy

def audit():
    plan=read(BASE/'plan.json');owners={h['hid']:h['split'] for h in plan['households']};policy=Descriptors(plan['seed'])
    validator=Draft202012Validator(read(Path(__file__).with_name('tickmark-extract-3.schema.json')))
    bad=Counter();examples=defaultdict(list);population=Counter();inputs={};households=set();sources={};signs=defaultdict(set)
    def fail(kind,row,detail):
        bad[kind]+=1
        if len(examples[kind])<50:examples[kind].append([row['id'],detail])
    for split in SPLITS:
        for row in records(ROOT/'tasks/llm'/(split+'.jsonl')):
            population['llm']+=1;population['llm_'+split]+=1;households.add(row['household'])
            user=next(m['content'] for m in row['messages'] if m['role']=='user');target=json.loads(row['messages'][-1]['content']);meta=target['metadata'];lines=dict(LINE.findall(user))
            if bind(row,deepcopy(target)):fail('qa_binding',row,'answer does not match final printed cells')
            if row['input_format']!='csv' and any(PATTERN.search(t) and MONEY.search(t) for t in lines.values()):fail('descriptor',row,'opaque fused stem in native input')
            if row['v33_lineage'].get('input_sha256')!=hashlib.sha256(user.encode()).hexdigest():fail('input_lineage',row,'input hash mismatch')
            if next(validator.iter_errors(target),None):fail('schema',row,'target schema')
            if owners.get(row['household'])!=split:fail('split_leakage',row,'household ownership')
            if row['source_id'] in sources and sources[row['source_id']]!=split:fail('split_leakage',row,'parent ownership')
            sources[row['source_id']]=split
            if re.search(r'private[/\\]|real-v1|Documents[/\\]Statements',json.dumps(row),re.I):fail('private_references',row,'prohibited reference')
            key=hashlib.sha256(json.dumps(row['messages'][:-1],sort_keys=True).encode()).hexdigest();label=hashlib.sha256(json.dumps(target,sort_keys=True).encode()).hexdigest()
            if key in inputs and inputs[key]!=label:fail('identical_input_labels',row,'conflicting target')
            inputs[key]=label
            state_match=re.search(r'<state>(.*?)</state>',user,re.S);state=json.loads(state_match[1]) if state_match else {};convention=state.get('date_convention')
            modes=set()
            for a,b in re.findall(r'(?<!\d)(\d{1,2})/(\d{1,2})/\d{4}(?!\d)',user):
                if int(a)>12:modes.add('DMY')
                if int(b)>12:modes.add('MDY')
            if len(modes)==1:convention=next(iter(modes))
            if 'JJ/MM/AAAA' in user:convention='DMY'
            printed_codes={c for c in ('CAD','USD','MXN','JPY') if re.search(r'\b'+c+r'\b',user)}
            for code,words in [('CAD','canadian dollars'),('CAD','dollars canadiens'),('USD','us dollars')]:
                if words in fold(user):printed_codes.add(code)
            if len(printed_codes)==1 and meta.get('currency') is None:fail('evidenced_but_null',row,'metadata.currency')
            headerlines={r:t for r,t in lines.items() if int(r.split('l')[1])<=18}
            for ref,text in headerlines.items():
                if (re.match(r'^BANQUE\b|^.*?\bBANK\b',text,re.I) or re.search(r'\bFICTIVA\b',text,re.I)) and meta.get('institution') is None:fail('evidenced_but_null',row,'metadata.institution')
                if PRODUCT.search(text) and meta.get('product') is None:fail('evidenced_but_null',row,'metadata.product')
            parsed=csv_view(user) if row['input_format']=='csv' else None;lookup={}
            if parsed:
                for refs,data,_ in parsed[-1]:
                    for ref in refs:lookup[ref]=data
                    for column in ('amount','Montant','debit','Débit','credit','Crédit','balance','Solde'):
                        value=data.get(column,'').strip()
                        if re.fullmatch(r'\([\d., ]+\)',value):signs[row['source_id']].add('parentheses')
                        if re.fullmatch(r'[\d., ]+-',value):signs[row['source_id']].add('trailing')
                        if re.fullmatch(r'-[\d., ]+',value):signs[row['source_id']].add('leading')
                    if 'Date comptable' in data:
                        for col in ('Date comptable','Date opération'):
                            if data.get(col) and not re.fullmatch(r'\d{2}/\d{2}/\d{4}',data[col]):fail('french_dates',row,col)
            for index,t in enumerate(target.get('transactions') or []):
                refs=t['evidence_refs'];data=next((lookup[r] for r in refs if r in lookup),{})
                for field,cols in [('posting_date',('post_date','Date comptable')),('transaction_date',('trans_date','Date opération'))]:
                    raw=next((data[c] for c in cols if data.get(c)),None)
                    if raw and numeric_date(raw,convention) and t.get(field) is None:fail('evidenced_but_null',row,f'transactions[{index}].{field}')
                local=' '.join(lines[r] for r in refs if r in lines)
                if not DATE.search(local):
                    for ref in refs:
                        p,l=map(int,re.findall(r'\d+',ref));following=lines.get(f'p{p}l{l+1}','')
                        match=DATE.search(following)
                        if match and not re.search(r'[A-Za-z]',MONEY.sub('',following.replace(match[0],''))):local+=' '+following;break
                if any(numeric_date(d,convention,meta.get('period_start'),meta.get('period_end')) for d in DATE.findall(local)) and not (t.get('posting_date') or t.get('transaction_date')):fail('evidenced_but_null',row,f'transactions[{index}].date')
                if not t.get('account') and (state.get('account_section') or data.get('account') or data.get('Compte')):fail('evidenced_but_null',row,f'transactions[{index}].account')
                if not t.get('currency') and (data.get('currency') or data.get('Devise') or len(printed_codes)==1):fail('evidenced_but_null',row,f'transactions[{index}].currency')
                if policy.bad(t.get('description') or ''):fail('descriptor',row,'placeholder descriptor')
                if t.get('amount'):
                    desc=t.get('description') or '';amount=Decimal(t['amount'])
                    if re.search(r'\bTRANSFER TO\b',desc,re.I) and amount>0 or re.search(r'\bTRANSFER FROM\b',desc,re.I) and amount<0:fail('transfer_direction',row,'sign mismatch')
            if re.search(r'\bTRANSIT[:\s]+0{5}\b',user,re.I):fail('descriptor',row,'zero transit')
            for s in target.get('summary') or []:
                if state.get('account_section') and s.get('account') is None:fail('evidenced_but_null',row,'summary.account')
                if s['field'] in ('interest_rate','apr'):fail('summary_schema',row,'undiscriminated rate')
                expected={'annual_interest_rate':('percent','annual'),'daily_periodic_rate':('percent','daily_periodic'),'interest_charged':('amount','interest_charged')}.get(s['field'])
                if expected and (s.get('unit')!=expected[0] or (not str(s.get('rate_type','')).endswith('annual') if expected[1]=='annual' else s.get('rate_type')!=expected[1])):fail('summary_schema',row,'rate type/unit')
            if meta.get('product') and 'fictional financial services' in fold(meta['product']):fail('summary_schema',row,'product tagline')
            for issue in defects(row,policy):fail(issue,row,'retained input defect')
            if population['llm']%10000==0:print(json.dumps({'audited':population['llm'],'violations':dict(bad)}),flush=True)
    for source,dialects in signs.items():
        if len(dialects)>1:bad['sign_dialect']+=1;examples['sign_dialect'].append([source,sorted(dialects)])
    blocked=read(ROOT/'reports/blocked_matcher_rows.json');blockedrows=set(blocked['row_ids']);blockedlinks=set(blocked['link_ids']);coverage=defaultdict(set);hard=0;matcher=0;positive=set();negative=set()
    from matcher_contract import signature
    for split in SPLITS:
        for row in records(ROOT/'tasks/matcher'/(split+'.jsonl')):
            matcher+=1;hard+=row.get('negative_hardness')=='hard'
            if re.search(r'private[/\\]|real-v1|Documents[/\\]Statements',json.dumps(row),re.I):fail('private_references',row,'matcher prohibited reference')
            for side in ('left','right'):
                if policy.bad(row[side]['descriptor']):fail('descriptor',row,'matcher placeholder descriptor')
            if row.get('link_id') in blockedlinks or any(row[side]['row_id'] in blockedrows for side in ('left','right')):fail('installment_same_day',row,'blocked interchangeable row/link')
            hid=row['left']['row_id'].split('-')[0]
            if owners.get(hid)!=split:fail('split_leakage',row,'matcher household')
            if row['label']=='positive':coverage[hid].add(row['link_id']);positive.add(signature(row['left'],row['right']))
            else:negative.add(signature(row['left'],row['right']))
    bad['matcher_conflicting_features']=len(positive & negative)
    population.update({'households':len(households),'csv_sources':len(signs),'matcher_pairs':matcher,'hard_matcher_pairs':hard})
    short={h:len(coverage[h]) for h in owners if len(coverage[h])<12}
    names=['schema','evidenced_but_null','sign_dialect','descriptor','french_dates','transfer_direction','summary_schema','installment_same_day','unmasked_full_card_number','zero_interest_on_carried_balance','us_po_box_on_canadian_statement','same_day_installment_rows','identical_input_labels','private_references','split_leakage','matcher_conflicting_features','qa_binding','input_lineage']
    result={'population':dict(population),'gates':{n:{'violations':bad[n],'pass':bad[n]==0,'examples':examples[n]} for n in names},'minimum_links_per_household':min(len(coverage[h]) for h in owners),'households_below_12':short,'hard_negative_share':hard/matcher if matcher else 0}
    dump(ROOT/'reports/population_gates.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ('gates','households_below_12')}),flush=True)
    print(json.dumps({n:v['violations'] for n,v in result['gates'].items()}),flush=True)
    return result
if __name__=='__main__':audit()


