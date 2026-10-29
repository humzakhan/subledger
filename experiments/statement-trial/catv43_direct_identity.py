"""Known provider identity contract for authored remote merchant events."""
from catv43_common import *
from collections import defaultdict

PROVIDERS={
 'NETFLIX.COM':['Netflix'],'SPOTIFY':['Spotify'],'MICROSOFT*365':['Microsoft'],
 'ADOBE CREATIVE CLOUD':['Adobe'],'AWS AMAZON WEB SERVICES':['Amazon'],
 'DIGITALOCEAN':['DigitalOcean'],'AUDIBLE MEMBERSHIP':['Audible'],
 'KINDLE UNLIMITED':['Amazon'],'STM OPUS TRANSIT':['STM','Société de transport de Montréal'],
 'PRESTO TRANSIT':['Metrolinx','PRESTO'],'COMPASS TRANSIT':['TransLink'],
 'MTA NYCT PAYGO':['MTA'],'VENTRA TRANSIT':['CTA','VENTRA'],'CLIPPER TRANSIT':['CLIPPER']}

def direct_key(text: str) -> str:
    return re.sub(r'^(?:recurring payment|paiement recurrent|purchase|achat titre|bill payment|preauthorized debit|paiement facture|prelevement autorise)\s+','',re.sub(r'\s+ref\s+\d+$','',norm_key(text)))

def identities() -> dict:
    mapping=json.loads((OUT/'contracts/chain_map.json').read_text())['alias_groups']
    observed=defaultdict(set)
    for line in (OUT/'merchant_parents.jsonl').open():
        p=json.loads(line)
        for k in (p['chain_id'],p['business_group'],p['norm_key']):
            if k:observed[k].add(p['split'])
    result={}
    for descriptor,aliases in PROVIDERS.items():
        group=next((mapping[norm_key(a)] for a in aliases if norm_key(a) in mapping),norm_key(aliases[0]))
        seen=set(observed[group])
        for a in aliases:seen.update(observed[norm_key(a)])
        if len(seen)>1:raise ValueError('known provider already crosses source splits')
        owner=next(iter(seen)) if seen else partition('identity|'+group)
        if not seen and owner in SPLITS[3:]:owner='test_unseen_city'
        result[direct_key(descriptor)]={'group':group,'normalized_provider':norm_key(aliases[0]),
          'split':owner,'physical_source_splits':sorted(seen)}
    # New authored families without physical source constraints are stratified
    # before augmentation so each new L3 has a train provider when possible.
    classes=[['NETFLIX.COM','SPOTIFY'],['MICROSOFT*365','ADOBE CREATIVE CLOUD'],
      ['AWS AMAZON WEB SERVICES','DIGITALOCEAN'],['AUDIBLE MEMBERSHIP','KINDLE UNLIMITED'],
      ['STM OPUS TRANSIT','PRESTO TRANSIT','COMPASS TRANSIT','MTA NYCT PAYGO','VENTRA TRANSIT','CLIPPER TRANSIT']]
    for names in classes:
        candidates=[result[direct_key(n)] for n in names]
        if not any(v['split']=='train' for v in candidates):
            free=[v for v in candidates if not v['physical_source_splits']]
            if free:
                group=min(free,key=lambda v:number('direct_train|'+v['group']))['group']
                for v in result.values():
                    if v['group']==group:v['split']='train';v['stratified_train_coverage']=True
    return result

@lru_cache(maxsize=1)
def train_direct_rules() -> dict[str,str]:
    result={}
    for line in (OUT/'nonmerchant_parents.jsonl').open():
        p=json.loads(line)
        if p['split']=='train' and (p.get('digital_service') or p.get('transit_service') or p.get('biller')):
            key=direct_key(p['source']['descriptor'])
            if key in result and result[key]!=p['l3']:raise ValueError('ambiguous train direct mapping')
            result[key]=p['l3']
    return result

if __name__=='__main__':print(json.dumps(identities(),indent=2))
