"""Requested full dataset diagnostics and blinded independent-review draw."""
from catv46_common import *
from catv46_rules import *
from catv46_prepare import accept
from collections import Counter,defaultdict
import time

def main() -> None:
    start=time.time();tax=taxonomy();limits=json.loads((OUT/'contracts/amount_ranges.json').read_text())
    mapping=json.loads((REF/'taxonomy_mapping.json').read_text())['overture']
    chains=json.loads((OUT/'contracts/chain_map.json').read_text())['chain_l3']
    parents={p['id']:p for p in map(json.loads,(OUT/'merchant_parents.jsonl').open(buffering=1048576))}
    parent_invalid=Counter();parent_veto={}
    aliases=json.loads((OUT/'contracts/chain_map.json').read_text())['alias_groups']
    for p in parents.values():
        path,evidence=accept(p,tax,chains,mapping)
        if path!=p['acceptance_path'] or evidence!=p['acceptance_evidence']:parent_invalid['acceptance_evidence_changed']+=1
        parent_veto[p['id']]=source_veto(p,tax,aliases)
    # Broader whitespace-independent R7 readback check, separate from acceptance.
    def intersection(name: str) -> bool:
        parts=re.split(r'&|/|@|\b(?:at|and|et)\b',name,flags=re.I)
        return len(parts)==2 and all(re.search(r'\b'+STREET+r'\b',fold(part)) for part in parts)
    address_ids={p['id'] for p in parents.values() if nonbusiness(p['name']) or intersection(p['name'])}
    rng={s:random.Random(SEED+67+SPLITS.index(s)) for s in SPLITS}
    sample={s:[] for s in SPLITS};merchant_n=Counter();paths=Counter();by_l3=Counter();by_split=Counter()
    train=Counter();amounts=defaultdict(lambda:{'n':0,'min':None,'max':None});bad=Counter();n=0;subtype_n=0
    list_keys={(name,leaf,url) for name,leaf,country,region,url in BILLERS}
    biller_groups=json.loads((OUT/'contracts/biller_identity_groups.json').read_text())
    group_events=Counter(p.get('chain_id') for p in parents.values() for _ in range(p['event_count']) if p.get('chain_id'))
    for p in sorted((OUT/'data').glob('*/*.jsonl')):
        for line in p.open(encoding='utf-8',buffering=1048576):
            r=json.loads(line);n+=1;s=r['split'];leaf=r['l3'];value=Decimal(r['amount']);lim=limits[leaf]
            if not Decimal(lim['min'])<=value<=Decimal(lim['max']):bad['amount_outside_l3_range']+=1
            a=amounts[leaf];a['n']+=1;a['min']=value if a['min'] is None else min(a['min'],value);a['max']=value if a['max'] is None else max(a['max'],value)
            if r.get('amount_subtype')=='chauffeured_vehicle':
                subtype_n+=1
                if value<Decimal('60.00'):bad['chauffeur_tiny_fare']+=1
            merchant=r['place_id'] is not None or r.get('digital_service') or r.get('transit_service') or r.get('biller')
            if leaf in BILL_LEAVES and (not r.get('biller') or (r.get('biller_name'),leaf,r.get('biller_source')) not in list_keys):bad['biller_outside_authored_list']+=1
            if re.match(r'^(?:PREAUTHORIZED DEBIT|PRÉLÈVEMENT AUTORISÉ|RECURRING PAYMENT|PAIEMENT RÉCURRENT|ACH DEBIT)\b',r['descriptor'],re.I) and leaf not in RECURRING:bad['implausible_recurring_leaf']+=1
            if not merchant:continue
            if r.get('biller'):
                identity=biller_groups['families'][family(r['biller_name'])]
                if r['group_ids'].get('chain')!=identity['group'] or s!=identity['split']:bad['biller_identity_assignment']+=1
                group_events[identity['group']]+=1
            path=r.get('acceptance_path')
            if not path:bad['missing_acceptance_path']+=1
            if r['place_id'] is not None:
                parent=parents[r['place_id']]
                if parent['id'] in address_ids:bad['nonbusiness_name']+=1
                if parent_veto[parent['id']]:bad['contradiction']+=1
                if r.get('processor') and parent['id'] in address_ids:bad['prefix_on_nonbusiness']+=1
            paths[path]+=1;by_l3[path,leaf]+=1;by_split[s,path]+=1;merchant_n[s]+=1
            if s=='train':train[leaf]+=1
            item={k:r.get(k) for k in ('id','split','descriptor','l1','l2','l3','acceptance_path','acceptance_evidence','merchant_name','place_id','source_file','amount','currency',
              'label_source','source_id','source_version','source_license','source_row_id','country','region','city','transport_source','biller_source','price_point_id')}
            item['path']=r.get('acceptance_path')
            if r['place_id'] is not None:
                source_parent=parents[r['place_id']]
                item['source_categories']=json.loads(source_parent['source_category_labels']) if source_parent.get('source_category_labels') else None
                item['original_l3']=source_parent.get('original_l3')
                item['specific_evidence']=source_parent.get('specific_evidence')
            if len(sample[s])<50:sample[s].append(item)
            elif (j:=rng[s].randrange(merchant_n[s]))<50:sample[s][j]=item
            if n%250000==0:print('precision readback',n,'seconds',round(time.time()-start),flush=True)
    # Never print or judge the independent precision draw in this agent's workflow.
    with (OUT/'reports/precision_sample.jsonl').open('wb',buffering=1048576) as f:
        for s in SPLITS:
            for r in sample[s]:f.write(encode(r))
    write(OUT/'reports/precision_sample_receipt.json',{'seed':SEED+67,'per_split_seed':'seed + split ordinal',
      'sampling':'uniform merchant event reservoir within each split; includes physical, explicit digital/fare and consumer biller events',
      'rows':sum(map(len,sample.values())),'per_split':{s:len(v) for s,v in sample.items()},
      'population':dict(merchant_n),'sha256':sha(OUT/'reports/precision_sample.jsonl'),
      'judgments':'pending independent parent reviewer; implementation agent has not read or judged this sample'})
    accepted=json.loads((OUT/'frozen_splits.json').read_text())['source_l3_place_counts']
    for identity in biller_groups['families'].values():
        if group_events[identity['group']]>2000:bad['biller_shared_chain_event_cap']+=1
    thin={k:{'train_rows':train[k],'accepted_sources':accepted[k]} for k in sorted(accepted) if train[k]<200}
    v41source=json.loads((V41/'frozen_splits.json').read_text())['source_l3_place_counts']
    write(OUT/'reports/precision_audit.json',{'rows':n,'violations':dict(bad),'parent_violations':dict(parent_invalid),
      'chauffeured_rows':subtype_n,'acceptance_path_rows':dict(paths),
      'per_l3_acceptance':[{'path':p,'l3':l,'rows':v} for (p,l),v in sorted(by_l3.items())],
      'split_acceptance':{s:{p:by_split[s,p] for p in paths} for s in SPLITS},
      'coverage':{'accepted_source_l3':len(accepted),'at_200':sum(train[k]>=200 for k in accepted),
        'fraction':sum(train[k]>=200 for k in accepted)/len(accepted),'thin':thin,
        'retained':sorted(k for k in accepted if train[k]>=200),'absent':sorted(set(tax['l3'])-set(accepted)),
        'literal_v41_source_denominator':len(v41source),'literal_v41_at_200':sum(train[k]>=200 for k in v41source)},
      'amounts_by_l3':{k:{'n':v['n'],'min':str(v['min']),'max':str(v['max']),'allowed_min':limits[k]['min'],'allowed_max':limits[k]['max']} for k,v in amounts.items()},
      'sample_sha256':sha(OUT/'reports/precision_sample.jsonl'),'wall_seconds':time.time()-start})
    print('PRECISION AUDIT',n,dict(bad),'paths',dict(paths),'coverage',len(accepted)-len(thin),'/',len(accepted),flush=True)

if __name__=='__main__':main()
