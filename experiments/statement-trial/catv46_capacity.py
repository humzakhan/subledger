"""Restore inherited source-frequency tolerance using audited train capacity only."""
from catv46_common import *
from collections import Counter,defaultdict
from decimal import ROUND_CEILING

def restore(parents: list[dict],non: list[dict],tax: dict) -> dict:
    used=Counter();counts=Counter();weights=defaultdict(Decimal)
    for p in parents:
        counts[tax['l3'][p['l3']]['l2']]+=p['event_count']
        if p.get('chain_id'):used[p['chain_id']]+=p['event_count']
    for p in non:
        if p.get('biller') or p.get('digital_service') or p.get('transit_service'):
            counts[tax['l3'][p['l3']]['l2']]+=1
            if p.get('direct_group'):used[p['direct_group']]+=1
    for r in csv.DictReader((OUT/'contracts/l3_weights.csv').open()):weights[r['l2']]+=Decimal(r['frequency_weight'])
    changes=[]
    for l2 in sorted(weights,key=lambda k:-weights[k])[:10]:
        total=sum(counts.values());target=weights[l2]
        if Decimal(counts[l2])/Decimal(total)>=target*Decimal('.70'):continue
        desired=target*Decimal('.90')
        needed=int(((desired*Decimal(total)-Decimal(counts[l2]))/(Decimal(1)-desired)).to_integral_value(rounding=ROUND_CEILING))
        remaining=needed;pool=sorted((p for p in parents if p['split']=='train' and tax['l3'][p['l3']]['l2']==l2),key=lambda p:number('capacity45|'+str(p['id'])))
        while remaining:
            free=[p for p in pool if p['event_count']<900 and (not p.get('chain_id') or used[p['chain_id']]<2000)]
            if not free:break
            increment=max(1,remaining//len(free))
            for p in free:
                group=p.get('chain_id');add=min(increment,remaining,900-p['event_count'],max(0,2000-used[group]) if group else 900)
                p['event_count']+=add;remaining-=add
                if group:used[group]+=add
        added=needed-remaining;before=counts[l2];counts[l2]+=added
        changes.append({'l2':l2,'before_rows':before,'before_total':total,'target_share':str(target),
          'restoration_goal_share':str(desired),'requested':needed,'added_train_events':added,'unfilled':remaining})
    train=Counter();accepted=set()
    for p in parents:
        accepted.add(p['l3'])
        if p['split']=='train':train[p['l3']]+=p['event_count']
    for p in non:
        if p.get('biller') or p.get('digital_service') or p.get('transit_service'):
            accepted.add(p['l3'])
            if p['split']=='train':train[p['l3']]+=1
    floors=[]
    for leaf in sorted(accepted):
        if not 0<train[leaf]<220:continue
        remaining=220-train[leaf];requested=remaining
        pool=sorted((p for p in parents if p['split']=='train' and p['l3']==leaf),key=lambda p:number('floor45|'+str(p['id'])))
        while remaining:
            free=[p for p in pool if p['event_count']<900 and (not p.get('chain_id') or used[p['chain_id']]<2000)]
            if not free:break
            step=max(1,remaining//len(free))
            for p in free:
                group=p.get('chain_id');add=min(step,remaining,900-p['event_count'],max(0,2000-used[group]) if group else 900)
                p['event_count']+=add;remaining-=add
                if group:used[group]+=add
        floors.append({'l3':leaf,'before_train_rows':train[leaf],'added_train_events':requested-remaining,'unfilled':remaining})
    return {'policy':'Only already-audited train parents; inherited target weights/labels/identity splits/evaluation budgets unchanged.',
      'max_train_events_per_place':900,'max_combined_chain_events':2000,'changes':changes,
      'coverage_floor':{'target_train_rows':220,'reason':'Inherited 200-row coverage floor plus margin for train-only descriptor exclusions.',
        'changes':floors,'no_surviving_train_parent':sorted(k for k in accepted if train[k]==0)}}
