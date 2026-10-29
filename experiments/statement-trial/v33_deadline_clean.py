"""Final residual repairs and conservative filters; token counts refreshed on edits."""
from __future__ import annotations
import json,re,hashlib,time
from collections import Counter
from decimal import Decimal
from v33_deadline_build import ROOT,BASE,SPLITS,read,records,dump,Descriptors
from v33_deadline_labels import LINE,DATE,fold,MONEY,relabel
from v33_evidence import numeric_date

def main():
    census=read(ROOT/'reports/empty_accounts.json');zeros={a['account'] for a in census['accounts']};policy=Descriptors(read(BASE/'plan.json')['seed']);prior=read(ROOT/'reports/residual_filter.json') if (ROOT/'reports/residual_filter.json').exists() else {};drops=Counter(prior.get('drops',{}));changes=Counter(prior.get('repairs',{}));length=None;total=0
    def measure(batch):
        nonlocal length
        if not batch:return
        if length is None:
            from v32_pilot_tasks import Length
            length=Length()
        texts=[length.tokenizer.apply_chat_template(r['messages'],tokenize=False,enable_thinking=False) for r in batch]
        first=length.tokenizer(texts,add_special_tokens=False,return_attention_mask=False,return_length=True)['length']
        # Both complete encoder/template fingerprints were verified identical by
        # the full build, not merely inferred from model names.
        if not read(ROOT/'reports/token_measurement.json')['identical_complete_tokenizer_backend_and_template']:raise ValueError('tokenizer mismatch')
        for row,n in zip(batch,first):row.update(token_lengths={'4b':n,'9b':n},tokens=n,token_measurement='exact')
    for split in SPLITS:
        path=ROOT/'tasks/llm'/(split+'.jsonl');batch=[]
        with path.with_suffix('.clean.tmp').open('w') as out:
            def emit():
                measure([r for r,c in batch if c])
                for r,_ in batch:out.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
                batch.clear()
            for row in records(path):
                original_messages=json.dumps(row['messages'],ensure_ascii=False)
                if row['input_format']=='csv':
                    lineage=row['v33_lineage'];row,_=relabel(row,{'date_format':'%Y-%m-%d','decimal_comma':'Date comptable' in row['messages'][1]['content']},None,policy.repair);row['v33_lineage']=lineage
                user=row['messages'][1]['content'];target=json.loads(row['messages'][-1]['content']);original=row['messages'][-1]['content'];reasons=set();lines=dict(LINE.findall(user));meta=target['metadata'];sm=re.search(r'<state>(.*?)</state>',user,re.S);state=json.loads(sm[1]) if sm else {}
                aid=re.match(r'(h\d+-a\d+)-',row['source_id'])
                if aid and aid[1] in zeros:reasons.add('zero_row_generator_account')
                if re.search(r'\bTRANSIT[:\s]+0{5}\b',user,re.I):reasons.add('zero_transit_in_input')
                for t in target.get('transactions') or []:
                    desc=t.get('description') or '';a=Decimal(t.get('amount') or '0')
                    if (re.search(r'\bTRANSFER TO\b',desc,re.I) and a>0) or (re.search(r'\bTRANSFER FROM\b',desc,re.I) and a<0):reasons.add('unrepairable_input_transfer_direction')
                    if policy.bad(desc):reasons.add('residual_unrepairable_descriptor')
                if reasons:drops.update(reasons);drops['unique_examples']+=1;continue
                codes={c for c in ('CAD','USD','MXN','JPY') if re.search(r'\b'+c+r'\b',user)}
                for code,words in [('CAD','canadian dollars'),('CAD','dollars canadiens'),('USD','us dollars')]:
                    if words in fold(user):codes.add(code)
                if meta.get('currency') is None and len(codes)==1:
                    meta['currency']=next(iter(codes));meta['evidence_refs']=list(dict.fromkeys(meta['evidence_refs']+[r for r,t in lines.items() if re.search(r'\b'+meta['currency']+r'\b',t) or any(w in fold(t) for w in ('canadian dollars','dollars canadiens','us dollars'))]));changes['literal_currency']+=1
                convention=state.get('date_convention');modes=set()
                for a,b in re.findall(r'(?<!\d)(\d{1,2})/(\d{1,2})/\d{4}(?!\d)',user):
                    if int(a)>12:modes.add('DMY')
                    if int(b)>12:modes.add('MDY')
                if len(modes)==1:convention=next(iter(modes))
                for t in target.get('transactions') or []:
                    if t.get('currency') is None and meta.get('currency'):t['currency']=meta['currency'];changes['transaction_currency']+=1
                    if t.get('account') is None and state.get('account_section'):t['account']=state['account_section'];changes['transaction_account']+=1
                    if not t.get('posting_date') and not t.get('transaction_date'):
                        local=' '.join(lines[r] for r in t['evidence_refs'] if r in lines);dates=[numeric_date(d,convention,meta.get('period_start'),meta.get('period_end')) for d in DATE.findall(local)];dates=[d for d in dates if d]
                        if dates:t['posting_date']=dates[-1];changes['literal_date']+=1
                for s in target.get('summary') or []:
                    if s.get('currency') is None and meta.get('currency'):s['currency']=meta['currency'];changes['summary_currency']+=1
                if target.get('answer') and target['answer'].get('value') is None and 'currency' in user.split('Extract only this chunk')[0].lower() and meta.get('currency'):
                    target['answer'].update(value=meta['currency'],reason=None,evidence_refs=meta['evidence_refs']);changes['qa_currency']+=1
                if row['input_format']!='capture':
                    for obj in [target.get('answer')]+list(target.get('summary') or [])+list(target.get('transactions') or [])+target.get('unresolved',[]):
                        if obj and obj.get('reason')=='ocr_error_or_unreviewed_image':obj['reason']='not_read_from_this_printed_evidence';changes['clean_text_reason']+=1
                def resolved(path):
                    obj=target
                    try:
                        for k in re.findall(r'[^.\[\]]+',path):obj=obj[int(k)] if isinstance(obj,list) else obj[k]
                        return obj is not None
                    except (KeyError,IndexError,TypeError,ValueError):return False
                target['unresolved']=[u for u in target.get('unresolved',[]) if not resolved(u['field'])]
                content=json.dumps(target,ensure_ascii=False,separators=(',',':'));row['messages'][-1]['content']=content;changed=json.dumps(row['messages'],ensure_ascii=False)!=original_messages
                if changed:changes['changed_examples']+=1
                # Baseline input-only counts are stale after text repair; do not
                # expose them as v3.3 measurements.
                for k in ('input_token_lengths','input_tokens','max_new_tokens'):row.pop(k,None)
                row['length_method']='exact full-chat local Qwen3.5 tokenizer; identical 4B/9B encoder/template fingerprints'
                row['v33_lineage']['final_policy']='v33-residual-1';batch.append((row,changed));total+=1
                if len(batch)>=64:emit()
            emit()
        path.with_suffix('.clean.tmp').replace(path)
        print(json.dumps({'cleaned_split':split,'retained':total,'drops':dict(drops),'repairs':dict(changes)}),flush=True)
    for a in census['accounts']:a.update(cause='zero-activity generator slot: no posted ledger rows over declared account life',removed_from_v33_examples=True,base_preserved=True)
    census.update(removal_mode='exclude statement examples; immutable base worlds are not copied or modified',removed_from_v33_declared_accounts=len(zeros));dump(ROOT/'reports/empty_accounts.json',census)
    dump(ROOT/'reports/residual_filter.json',{'drops':dict(drops),'repairs':dict(changes),'retained_examples':total})
if __name__=='__main__':main()
