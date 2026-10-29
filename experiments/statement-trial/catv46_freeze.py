"""Apply changed local audit verdicts, freeze source support and immutable recipes."""
from __future__ import annotations
from catv46_common import *
from catv46_policy import *
from catv46_rules import source_veto, valid_leaves, NEW_RULES
from catv46_llm import valid
from catv46_prepare import V45,dump_rows
from collections import Counter,defaultdict

def main() -> None:
    if (OUT/'frozen_splits.json').exists():raise FileExistsError('freeze exists')
    tax=taxonomy();cm=json.loads((OUT/'contracts/chain_map.json').read_text())
    identities=json.loads((OUT/'audit/identities.json').read_text());model=json.loads((OUT/'audit/model.json').read_text())
    records={};drops=Counter();verdicts=Counter()
    for key,d in identities.items():
        path=OUT/'audit/cache'/(key+'.json')
        if not path.exists():path=V45/'audit/cache'/(key+'.json')
        r=json.loads(path.read_text());v=r['verdict']
        if r['identity']!=key or r['input']!=d or r['model_sha256']!=model['sha256'] or r['prompt_version']!=model['prompt_version'] or not valid(v,d):raise ValueError(('invalid audit',key))
        records[key]=r;verdicts[v['l3']]+=1
    rows=[];non=[]
    for name,dest in [('candidates',rows),('nonmerchant_candidates',non)]:
        for p in map(json.loads,(OUT/(name+'.jsonl')).open()):
            key=p.get('audit_identity')
            if key:
                v=records[key]['verdict']
                if not v['consumer_payable'] or v['l3']=='DROP':drops['audit_nonpayable']+=1;continue
                if v['l3']!=p['l3']:
                    drops['audit_disagrees_with_frozen_purpose']+=1;continue
                p['typical_ticket']=v['typical_ticket']
            if name=='candidates':
                reason=identity_reject(p) or source_veto(p,tax,cm['alias_groups'])
                if reason:drops[reason]+=1;continue
            dest.append(p)
    # A frozen source-only retry is required if local audit consumes quota
    # headroom. Do not invent identities or silently relax caps.
    for split in ('test_unseen_chain','test_fr_qc'):
        pool=[p for p in rows if p['split']==split];by=defaultdict(list)
        for p in pool:by[p['norm_key']].append(p)
        if len(by)<101:raise ValueError(('post-audit payee support',split,len(by)))
        quota,remainder=divmod(10000,len(by))
        for i,(key,pp) in enumerate(sorted(by.items())):
            q,r=divmod(quota+(i<remainder),len(pp))
            for j,p in enumerate(sorted(pp,key=lambda p:p['id'])):p['event_count']=q+(j<r)
    rows=[p for p in rows if p['event_count']]
    train=Counter(p['l3'] for p in non if p['split']=='train')
    for p in rows:
        if p['split']=='train':train[p['l3']]+=p['event_count']
    accepted=Counter(p['l3'] for p in rows)
    accepted.update(p['l3'] for p in non if p.get('biller') or p.get('digital_service') or p.get('transit_service'))
    unsupported=sorted(k for k in accepted if not train[k])
    if unsupported:raise ValueError(('unsupported post-audit leaves',unsupported))
    # One bounded pass restores inherited top-L2 tolerance and thin train
    # coverage using retained audited training parents only.
    from catv46_capacity import restore
    restoration=restore(rows,non,tax)
    write(OUT/'reports/capacity_restoration.json',restoration)
    ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text())
    for p in rows:
        low=Decimal(ranges[p['l3']]['min']);cap=amount_cap(p,ranges)
        if low>cap:
            ranges[p['l3']]['min']=str(min(cap/Decimal('4'),Decimal('5')))
    write(OUT/'contracts/amount_ranges.json',ranges)
    write(OUT/'contracts/consumer_amounts.json',{'version':VERSION,'caps':CAPS,'distribution':'minimum of two seeded integer-cent uniforms; lower-centred bounded tail','subtypes':{'pizza':'62','steakhouse':'115','nails':'85','single_yoga':'35'},'tiers':'inherited luxury/furniture upper bounds retained where lower','prices':'unchanged exact provider plan/currency/tax price points; no fabricated price jitter'})
    dump_rows('merchant_parents',rows);dump_rows('nonmerchant_parents',non)
    selection=json.loads((OUT/'reports/selection.json').read_text())
    selection['v46_drops']=dict(drops)
    for key in NEW_RULES:selection['veto_rules'].setdefault(key,{'dropped_parents':0,'relabelled_parents':0,'cleaned_parents':0})
    write(OUT/'reports/selection.json',selection)
    frozen={'seed':SEED,'assignment_seed':202610274,'frozen_before_rendering':True,'parents':{name:sha(OUT/(name+'.jsonl')) for name in ('merchant_parents','nonmerchant_parents')},
            'source_l3_place_counts':dict(accepted),'contracts_sha256':{p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()},
            'code_sha256':{p.name:sha(p) for p in HERE.glob('catv46*.py')},'v45_frozen_sha256':sha(V45/'frozen_splits.json'),'audit_identities_sha256':sha(OUT/'audit/identities.json'),'audit_model':model}
    write(OUT/'frozen_splits.json',frozen)
    write(OUT/'reports/llm_audit.json',{'identities_audited':len(records),'verdict_counts':dict(verdicts),'drops':dict(drops),'model':model,'exemptions':[],'retained_merchant_parents':len(rows),'retained_nonmerchant_parents':len(non),'cache_policy':'own changed-identity cache, fallback exact immutable v4.5 cache'})
    print('FROZEN46',len(rows),len(non),'drops',dict(drops),'restoration',restoration,flush=True)

if __name__=='__main__':main()
