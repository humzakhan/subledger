"""Deadline-scoped full text-only v3.3 build; immutable v3.2 source."""
from __future__ import annotations
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import cProfile,csv,fcntl,hashlib,json,re,time
from functools import lru_cache
from collections import Counter,defaultdict
from pathlib import Path
from decimal import Decimal
from datetime import datetime,timezone
import v32_descriptors as names
from v33_deadline_labels import relabel,fold,compact,LINE,MONEY,num,NOUNS
BASE=Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full')
ROOT=BASE.parent/'v3.3-full'
SPLITS=('train','val','test','ood_test')
STOP_TOKENS=datetime(2026,10,28,20,21,tzinfo=timezone.utc).timestamp()

def read(p):return json.loads(p.read_text())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()
def dump(p,obj):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def records(p):
    with p.open() as f:
        for line in f:yield json.loads(line)

class Descriptors:
    def __init__(self,seed):
        self.byword=defaultdict(list);self.patterns={}
        compounds={s.replace('-',''):s.replace('-',' ') for s in names.MERCHANT_STEM_POOL if '-' in s}
        for split in SPLITS:
            catalogue,_=names.heldout_catalogue(seed,split)
            for m in catalogue:
                stem=m.descriptor_stem.upper()
                if not stem:continue
                noun=names.CATEGORY_NAMES[m.category_seed]
                self.patterns.setdefault(stem,re.compile(r'(?<!\w)'+re.escape(stem)+r'(?!\w)',re.I))
                entry=(stem,noun,compounds.get(stem))
                if entry not in self.byword[stem.split()[0]]:self.byword[stem.split()[0]].append(entry)
    def matches(self,desc):
        text=' '.join(desc.upper().split());seen=set()
        for word in re.findall(r'[A-Z][A-Z-]*',text):
            for stem,noun,split in self.byword.get(word,[]):
                if stem not in seen and self.patterns[stem].search(text):seen.add(stem);yield stem,noun,split
    def bad(self,desc):
        from v33_deadline_policy import PATTERN,bare
        if PATTERN.search(desc) or bare(desc):return True
        if re.search(r'FICTI[O0]NAL|SYNTHETIC|FIXTURE|MIXED SIGN EXAMPLE',desc,re.I):return True
        if desc.upper().startswith('AMZN MKTP CA*'):return False
        upper=desc.upper()
        for stem,noun,split in self.matches(desc):
            if split:return True
            if not any(word in upper for word in NOUNS):return True
        return False
    def repair(self,desc):
        result=' '.join(desc.split())
        for stem,noun,split in self.matches(result):
            replacement=split or stem
            if not any(word in result.upper() for word in NOUNS):replacement+=' '+noun
            result=self.patterns[stem].sub(replacement,result)
        from v33_deadline_policy import opaque_repair,bare
        result=opaque_repair(result)
        if bare(result):result+=' GENERAL STORE'
        return result

@lru_cache(maxsize=512)
def artifact(parent,hid,split,digest,kind):
    receipt=read(BASE/'docs'/split/hid/(parent+'.json'))
    a=next((a for a in receipt['artifacts'] if a['sha256']==digest),None)
    if a is None:a=next(a for a in receipt['artifacts'] if a['kind']==kind)
    meta=read(BASE/a['sidecar'])
    if kind=='capture' and meta.get('clean_source'):
        clean=read(BASE/(meta['clean_source']['path']+'.json'))
        mapping={m['reference_ref']:m['evidence_refs'] for m in read(BASE/'ocr/aligned'/(digest+'.json'))['line_alignment']}
    else:clean=meta;mapping=None
    result={'dialect':meta.get('dialect'), 'summaries':[]}
    expected=clean.get('expected_extraction',{}).get('summary',[])
    provenance=meta.get('summary_provenance') or clean.get('summary_provenance',{})
    for i,s in enumerate(expected):
        refs=provenance.get('fields',{}).get(f'summary:{i}',{}).get('evidence_refs',[])
        if mapping:refs=list(dict.fromkeys(r for ref in refs for r in mapping.get(ref,[])))
        result['summaries'].append({**{k:s.get(k) for k in ('field','value','unit','rate_type','rate_category')},'refs':set(refs),'index':i})
    return result

def mapper(meta):
    cursor=-1
    def match(item,index):
        nonlocal cursor
        candidates=[]
        for s in meta['summaries']:
            if s['index']<=cursor or s['field']!=item['field']:continue
            if item.get('value') is not None and str(s['value'])!=str(item['value']):
                try:
                    if Decimal(s['value'])!=Decimal(item['value']):continue
                except (ArithmeticError,TypeError):continue
            refs=set(item.get('evidence_refs',[]))
            if refs and s['refs'] and (refs==s['refs'] or refs<=s['refs'] or s['refs']<=refs):candidates.append(s)
        if not candidates:return None
        selected=candidates[0];cursor=selected['index'];return selected
    return match

def visible_descriptors(row,target,user):
    lines=dict(LINE.findall(user))
    for txn in (target.get('transactions') or []):
        if txn.get('description'):yield txn['description']
        yield ' '.join(lines[r] for r in txn['evidence_refs'] if r in lines)
    for txn in row.get('scoring_rows',[]):
        if txn.get('description') and compact(txn['description']) in compact(user):yield txn['description']
        refs=txn.get('evidence_refs',[])
        if refs:yield ' '.join(lines[r] for r in refs if r in lines)

def defects(row,policy):
    user=next(m['content'] for m in row['messages'] if m['role']=='user');target=json.loads(next(m['content'] for m in row['messages'] if m['role']=='assistant'))
    reasons=set();text=fold(user)
    if re.search(r'(?<!\d)\d{16}(?!\d)|(?<!\d)(?:\d{4}[ -]){3}\d{4}(?!\d)',user):reasons.add('unmasked_full_card_number')
    if row['input_format']=='csv':return reasons
    if row['input_format']!='csv' and any(policy.bad(d) for d in visible_descriptors(row,target,user)):reasons.add('unrepairable_descriptor')
    us=r'AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC'
    canadian=bool(re.search(r'Canadian dollars|dollars canadiens|\bCAD\b|\b[A-Z]\d[A-Z]\s*\d[A-Z]\d\b',user,re.I))
    if canadian and any(re.search(r'P[.0O\s]*B[O0]X\b',line,re.I) and re.search(r'\b(?:'+us+r')\b',line) for _,line in LINE.findall(user)):reasons.add('us_po_box_on_canadian_statement')
    opening=[];payments=[];interest=[];apr=False
    for _,line in LINE.findall(user):
        norm=fold(line);amounts=[num(m[0]) for m in MONEY.finditer(line)];amounts=[Decimal(a) for a in amounts if a is not None]
        if any(Decimal(v.replace(',','.'))>0 for v in re.findall(r'(\d+[.,]\d+)\s*%',line)):apr=True
        if not amounts:continue
        if re.search(r'previous balance|opening balance|balance from last statement|balance forward|solde.*(?:dernier|pr[eé]c[eé]dent|ouverture)',norm):opening.append(abs(amounts[-1]))
        if re.match(r'(?:total\s+)?(?:payments?|paiements?)\b',norm) and not re.search(r'minimum|due date|payment due',norm):payments.append(abs(amounts[-1]))
        if re.match(r'^(?:\[p\d+l\d+\]\s*)?(?:interest|int[eé]r[eê]ts|finance charge)',norm) and '%' not in line:interest.append(abs(amounts[-1]))
    if apr and opening and interest and max(interest)==0 and max(opening)>max(payments or [Decimal(0)]):reasons.add('zero_interest_on_carried_balance')
    groups=defaultdict(list)
    for t in target.get('transactions') or []:
        if t.get('description') and re.search(r'PAYMENT|PAIEMENT',t['description'],re.I) and t.get('amount') and (t.get('posting_date') or t.get('transaction_date')):
            groups[(t.get('account'),t.get('posting_date') or t.get('transaction_date'),fold(t['description']))].append(abs(Decimal(t['amount'])))
    if any(len(v)>=2 and max(v)-min(v)<=Decimal('.02') for v in groups.values()):reasons.add('same_day_installment_rows')
    return reasons

def prepare():
    import csvx as v32_csvx
    plan=read(BASE/'plan.json');account_dialects={a['id']:a['csv_dialect'] for a in plan['account_assignments']};policy=Descriptors(plan['seed']);stats=Counter();drops=Counter();byformat=Counter();changed=0;retained_houses=set();input_labels={}
    for split in SPLITS:
        dest=ROOT/'tasks/llm'/(split+'.jsonl');dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.with_suffix('.tmp').open('w') as out:
            for ordinal,row in enumerate(records(BASE/'tasks/llm'/(split+'.jsonl'))):
                stats['input_examples']+=1
                reasons=defects(row,policy)
                if reasons:
                    stats['dropped_examples']+=1;drops.update(reasons);continue
                try:
                    oldtarget=json.loads(row['messages'][-1]['content'])
                    need_meta=row['input_format']=='csv' or any(s['field'] in ('interest_rate','apr') for s in oldtarget.get('summary') or [])
                    user=next(m['content'] for m in row['messages'] if m['role']=='user')
                    account=re.search(r'\bh\d{5}-a\d+\b',user) if row['input_format']=='csv' else None
                    if account and account[0] in account_dialects:meta={'dialect':v32_csvx.DIALECTS[account_dialects[account[0]]],'summaries':[]}
                    else:meta=artifact(row['source_id'],row['household'],split,row['source_sha256'],row['input_format']) if need_meta else {'dialect':None,'summaries':[]}
                    new,was_changed=relabel(row,meta['dialect'],mapper(meta),policy.repair)
                    newtarget=json.loads(new['messages'][-1]['content'])
                    # Discriminated columns may only be claimed when visible/source
                    # cell bindings identify them; otherwise drop the example.
                    rates=[s for s in newtarget.get('summary') or [] if s['field']=='annual_interest_rate']
                    if len(rates)>1 and any(s.get('rate_type')=='annual' and s.get('rate_category') is None for s in rates):
                        drops['unresolved_summary_discriminator']+=1;stats['dropped_examples']+=1;continue
                    if row['input_format']=='csv' and any(policy.bad(t.get('description') or '') for t in newtarget.get('transactions') or []):
                        drops['unrepaired_csv_descriptor']+=1;stats['dropped_examples']+=1;continue
                    key=hashlib.sha256(json.dumps(new['messages'][:-1],sort_keys=True).encode()).hexdigest()
                    label=hashlib.sha256(json.dumps(newtarget,sort_keys=True).encode()).hexdigest()
                    if key in input_labels and input_labels[key]!=label:
                        drops['conflicting_identical_input']+=1;stats['dropped_examples']+=1;continue
                    input_labels[key]=label
                    new['token_measurement']='pending';new['v33_lineage']['base_split']=split
                    out.write(json.dumps(new,ensure_ascii=False,separators=(',',':'))+'\n');stats['retained_examples']+=1;changed+=was_changed;byformat[new['input_format']]+=1;retained_houses.add(new['household'])
                except (ValueError,KeyError,ArithmeticError,StopIteration,csv.Error) as exc:
                    drops['unfixable_relabel_'+type(exc).__name__]+=1;stats['dropped_examples']+=1
                if (ordinal+1)%1000==0:
                    dump(ROOT/'reports/text_progress.json',{'phase':'relabel','split':split,**stats,'drop_classes':dict(drops)})
                    print(json.dumps({'phase':'relabel','split':split,**stats}),flush=True)
        dest.with_suffix('.tmp').replace(dest)
    receipt={**stats,'changed_examples':changed,'drop_classes':dict(drops),'drop_counts_overlap':True,'retained_by_format':dict(byformat),'retained_households':len(retained_houses),'base_plan_sha256':sha(BASE/'plan.json'),'policy_sha256':sha(Path(__file__).with_name('v33_deadline_labels.py')),'build_sha256':sha(Path(__file__))}
    dump(ROOT/'reports/filter_receipt.json',receipt)
    return receipt

def tokenize():
    from v32_pilot_tasks import Length
    length=Length()
    def fingerprint(t):return (hashlib.sha256(t.backend_tokenizer.to_str().encode()).hexdigest(),hashlib.sha256(str(t.chat_template).encode()).hexdigest(),str(t.special_tokens_map),str(type(t)),getattr(t,'split_special_tokens',None))
    identical=fingerprint(length.tokenizer)==fingerprint(length.secondary)
    report={'identical_complete_tokenizer_backend_and_template':identical,'tokenizer_4b_sha256':length.files,'tokenizer_9b_sha256':length.secondary_files,'exact_examples':0,'unmeasured_examples':0,'over_8192':0,'input_over_3072':0}
    for split in SPLITS:
        path=ROOT/'tasks/llm'/(split+'.jsonl')
        with path.with_suffix('.tokens.tmp').open('w') as out:
            batch=[]
            def emit():
                if not batch:return
                if time.time()<STOP_TOKENS:
                    rendered=[length.tokenizer.apply_chat_template(r['messages'],tokenize=False,enable_thinking=False) for r in batch]
                    encoded=length.tokenizer(rendered,add_special_tokens=False,return_attention_mask=False,return_length=True)['length']
                    second=encoded if identical else length.secondary(rendered,add_special_tokens=False,return_attention_mask=False,return_length=True)['length']
                    for r,a,b in zip(batch,encoded,second):
                        r['token_lengths']={'4b':a,'9b':b};r['tokens']=max(a,b);r['token_measurement']='exact';report['exact_examples']+=1;report['over_8192']+=max(a,b)>8192
                else:
                    for r in batch:r['token_measurement']='unmeasured-deadline';report['unmeasured_examples']+=1
                for r in batch:out.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
                batch.clear()
            for r in records(path):
                batch.append(r)
                if len(batch)==64:emit()
                if (report['exact_examples']+report['unmeasured_examples'])%1024==0 and not batch:
                    dump(ROOT/'reports/token_progress.json',report);print(json.dumps({'phase':'tokens','exact':report['exact_examples'],'unmeasured':report['unmeasured_examples']}),flush=True)
            emit()
        path.with_suffix('.tokens.tmp').replace(path)
    dump(ROOT/'reports/token_measurement.json',report)
    return report

def main():
    ROOT.mkdir(exist_ok=True);(ROOT/'reports').mkdir(exist_ok=True)
    with (ROOT/'.text_build.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        receipt=prepare();print(json.dumps({'phase':'relabel_complete',**receipt}),flush=True)
        token=tokenize();print(json.dumps({'phase':'token_complete','exact':token['exact_examples'],'unmeasured':token['unmeasured_examples']}),flush=True)
if __name__=='__main__':main()
