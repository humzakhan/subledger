from catv46_common import *
from collections import defaultdict
V43=DATA/'synthetic/categorizer-v4.3'
NSI=REF/'raw/chains/v3.1-catpatch3/lookup_brands.json'
NSI_URL='https://github.com/osmlab/name-suggestion-index'
OVERRIDES={
 'maxi':{'include':['ca-qc'],'exclude':[],'url':'https://www.maxi.ca/en/store-locator'},
 'provigo':{'include':['ca-qc'],'exclude':[],'url':'https://www.provigo.ca/en/store-locator'},
 'real canadian superstore':{'include':['ca'],'exclude':[],'url':'https://www.realcanadiansuperstore.ca/en/store-locator'},
}

def region_match(code: str,p: dict) -> bool:
    if not isinstance(code,str):return False
    code=code.lower()
    # These ISO country/subdivision GeoJSON names denote the complete region,
    # not arbitrary geometry. Retain exclusions (QC-localized banners matter).
    if re.fullmatch(r'[a-z]{2}(?:-[a-z0-9]+)?\.geojson',code):code=code[:-8]
    if code=='mainland china':code='cn'
    return code in ('001',p['country'].lower(),(p['country']+'-'+p['region']).lower())

def allowed(spec: dict,p: dict) -> bool:
    if any(not isinstance(x,str) or not (re.fullmatch(r'(?:001|[a-z]{2}(?:-[a-z0-9]+)?)(?:\.geojson)?',x.lower()) or x.lower()=='mainland china') for x in spec.get('exclude',[])):return False
    return any(region_match(x,p) for x in spec.get('include',[])) and not any(region_match(x,p) for x in spec.get('exclude',[]))

def brands(mapping: dict) -> tuple[dict,dict]:
    groups=defaultdict(list);aliases={}
    for b in json.loads(NSI.read_text()):
        gs={mapping['alias_groups'][norm_key(a)] for a in b['aliases'] if norm_key(a) in mapping['alias_groups']}
        gs.update(mapping['qid_groups'][q] for q in b.get('qids',[]) if q in mapping['qid_groups'])
        for g in gs:groups[g].append(b)
        for a in b['aliases']:
            k=norm_key(a)
            if len(k)>=4:aliases.setdefault(k,[]).append(b)
    return dict(groups),aliases

