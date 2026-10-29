"""Filter/replenish matcher pairs using only frozen genuine v3.2 links."""
from __future__ import annotations
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
import json,hashlib
from decimal import Decimal
from collections import Counter,defaultdict
from pathlib import Path
from v33_deadline_build import ROOT,BASE,SPLITS,read,records,dump,Descriptors
from v33_deadline_labels import fix_description,fold
from v32_pilot_tasks import raw_row,transfer_candidate
from matcher_contract import signature,pair_key

def main():
    plan=read(BASE/'plan.json');policy=Descriptors(plan['seed']);blocked_links=set();blocked_rows=set();candidates={};owners={h['hid']:h['split'] for h in plan['households']}
    for spec in plan['households']:
        hid=spec['hid'];hp=BASE/'households'/hid
        accounts={a['id']:a for a in read(hp/'world.json')['accounts']}
        ledger=list(records(hp/'ledger.jsonl'));byid={r['id']:r for r in ledger};links=list(records(hp/'links.jsonl'))
        groups=defaultdict(list)
        for link in links:
            if int(link.get('installments','1'))>1:groups[(link.get('intended_account'),link.get('statement_cycle_id',link.get('statement_close')))].append(link)
        for group in groups.values():
            if any(len({byid[l['txn_ids'][side]]['post_date'] for l in group})<len(group) for side in (0,1)):
                for link in group:blocked_links.add(link['id']);blocked_rows.update(link['txn_ids'])
        duplicate=Counter((r['account'],r['post_date'],r['amount'],r['currency'],fold(r['description'])) for r in ledger if r['kind'] in ('card_payment','transfer','fx_transfer'))
        blocked_rows.update(r['id'] for r in ledger if r['kind'] in ('card_payment','transfer','fx_transfer') and duplicate[(r['account'],r['post_date'],r['amount'],r['currency'],fold(r['description']))]>1)
        eligible=[]
        for link in links:
            if link['id'] in blocked_links or any(k in blocked_rows for k in link['txn_ids']) or str(link.get('payment_mode','')).startswith('matcher_lookalike'):continue
            if link['kind'] not in ('card_payment','transfer','fx_transfer','refund') or link['kind']=='refund' and link.get('refund_mode')!='partial':continue
            a,b=(raw_row(byid[k],accounts[byid[k]['account']]) for k in link['txn_ids'])
            if Decimal(a['amount'])>0:a,b=b,a
            if not Decimal(a['amount']) or not Decimal(b['amount']):continue
            if transfer_candidate(a,b) or link['kind'] in ('fx_transfer','refund'):
                eligible.append((link['id'],a,b,'fx_converted' if link['kind']=='fx_transfer' else 'partial_refund' if link['kind']=='refund' else 'ordinary_transfer'))
        candidates[hid]=eligible
    counts=Counter();coverage={hid:set() for hid in owners};kept={s:[] for s in SPLITS};positive_sigs=set();negative_sigs=set();seen_pairs=set()
    def rewrite(row):
        row={**row,'left':dict(row['left']),'right':dict(row['right'])}
        for side in ('left','right'):
            r=row[side];r['descriptor']=fix_description(r['descriptor'],r['amount'],policy.repair)
        return row
    for split in SPLITS:
        for original in records(BASE/'tasks/matcher'/(split+'.jsonl')):
            counts['base_pairs']+=1
            if original.get('link_id') in blocked_links or any(original[s]['row_id'] in blocked_rows for s in ('left','right')):
                counts['dropped_same_day_interchangeable_pairs']+=1;continue
            row=rewrite(original);key=pair_key(row['left'],row['right']);sig=signature(row['left'],row['right'])
            if key in seen_pairs:counts['dropped_duplicate_pairs']+=1;continue
            seen_pairs.add(key)
            if row['label']=='positive':
                hid=row['left']['row_id'].split('-')[0];coverage[hid].add(row['link_id']);positive_sigs.add(sig)
            else:negative_sigs.add(sig)
            kept[split].append(row)
    for hid,choices in candidates.items():
        if len(coverage[hid])>=12:continue
        split=owners[hid]
        for lid,a,b,case in choices:
            if lid in coverage[hid]:continue
            row=rewrite({'id':'v33-genuine-'+lid,'left':a,'right':b,'label':'positive','negative_hardness':None,'link_id':lid,'case_type':case,'negative_case_type':None,'reason':'existing genuine frozen v3.2 link; deadline replenishment'})
            key=pair_key(row['left'],row['right']);sig=signature(row['left'],row['right'])
            if key in seen_pairs or sig in negative_sigs:continue
            seen_pairs.add(key);positive_sigs.add(sig);coverage[hid].add(lid);kept[split].append(row);counts['genuine_pairs_replenished']+=1
            if len(coverage[hid])>=12:break
    hard=sum(r.get('negative_hardness')=='hard' for rows in kept.values() for r in rows)
    positives=sum(r['label']=='positive' for rows in kept.values() for r in rows);easy_budget=max(0,hard-positives);easy=0
    files={}
    for split,rows in kept.items():
        path=ROOT/'tasks/matcher'/(split+'.jsonl');path.parent.mkdir(parents=True,exist_ok=True);n=0
        with path.open('w') as out:
            for row in rows:
                if row['label']=='negative' and signature(row['left'],row['right']) in positive_sigs:counts['dropped_conflicting_negative_pairs']+=1;continue
                if row.get('negative_hardness')=='easy':
                    if easy>=easy_budget:counts['dropped_easy_for_inherited_hard_share']+=1;continue
                    easy+=1
                out.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n');n+=1
        files[split]=n
    sizes={hid:len(ids) for hid,ids in coverage.items()};short={hid:n for hid,n in sizes.items() if n<12}
    result={**counts,'retained_pairs_by_split':files,'blocked_installment_links':len(blocked_links),'blocked_interchangeable_rows':len(blocked_rows),'minimum_genuine_links':min(sizes.values()),'households_below_12':short,'households_at_least_12':1000-len(short),'households':len(sizes),'coverage':sizes,'genuine_eligible_available':{h:len(v) for h,v in candidates.items()},'same_day_interchangeable_retained':0,'no_worlds_regenerated':True}
    dump(ROOT/'reports/matcher_filter.json',result);dump(ROOT/'reports/blocked_matcher_rows.json',{'row_ids':sorted(blocked_rows),'link_ids':sorted(blocked_links)})
    print(json.dumps({k:v for k,v in result.items() if k not in ('coverage','genuine_eligible_available','households_below_12')}),flush=True)
if __name__=='__main__':main()
