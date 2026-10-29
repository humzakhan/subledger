"""Conservative payee groups and bounded physical-only evaluation quotas."""
from catv45_common import *
from collections import Counter,defaultdict

def group(p: dict) -> str:
    return 'chain:'+p['chain_id'] if p.get('chain_id') else 'payee:'+p['norm_key']

def french_quota(pool: list[dict],target: int=10000) -> tuple[list[dict],dict]:
    """Preserve ten designs/source; use exact 1%/3% bounds, no fake identities."""
    by=defaultdict(list)
    for p in pool:by[group(p)].append(p)
    per_place=min(900,target//100);per_group=min(2000,3*target//100)
    selected=[];caps={};used=Counter();dropped=0
    for key,items in sorted(by.items()):
        items=sorted(items,key=lambda p:number('frquota45|'+str(p['id'])))
        # Every retained physical source exposes the ten inherited designs.
        keep=items[:per_group//10];dropped+=len(items)-len(keep)
        caps[key]=min(per_group,len(keep)*per_place)
        for p in keep:p['event_count']=10;used[key]+=10;selected.append(p)
    if sum(caps.values())<target or sum(used.values())>target:
        raise ValueError('frozen French source pool cannot support exact repetition quota')
    remaining=target-sum(used.values())
    while remaining:
        free=[p for p in selected if p['event_count']<per_place and used[group(p)]<caps[group(p)]]
        if not free:raise ValueError('French quota capacity exhausted')
        step=max(1,remaining//len(free))
        for p in free:
            key=group(p);add=min(step,remaining,per_place-p['event_count'],caps[key]-used[key])
            p['event_count']+=add;used[key]+=add;remaining-=add
    return selected,{'rows':target,'source_parents':len(selected),'source_cap_drops':dropped,
      'max_place_rows':max(p['event_count'] for p in selected),'max_group_rows':max(used.values()),
      'group_capacity':sum(caps.values()),'group_definition':'Known chain id; otherwise exact normalized payee identity. Fallback is conservative, not a claim of corporate affiliation.'}
