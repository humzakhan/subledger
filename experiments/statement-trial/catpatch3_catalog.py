"""Bounded public Wikidata/NSI expansion with transitive holdout exclusion."""
from __future__ import annotations
import json,re,time,urllib.parse
from collections import Counter,defaultdict
from catpatch3_setup import ROOT,OLD,fetch,write,sha
from catpatch3_normalize import alias_keys,repair

CLASSES={
 'Q63241860':('streaming service','subscriptions_software'),
 'Q1058914':('software company','subscriptions_software'),
 'Q2143354':('insurance company','insurance'),
 'Q2401749':('telecommunications company','utilities_telecom'),
 'Q1326624':('electricity supply company','utilities_telecom'),
 'Q2127330':('public transport company','transportation'),
 'Q507619':('retail chain','shopping_retail'),
 'Q18043413':('supermarket chain','groceries'),
 'Q18534542':('restaurant chain','dining_coffee'),
 'Q64027599':('gas station chain','fuel'),
 'Q46970':('airline','travel'),
}
PREFIX='PREFIX wd: <http://www.wikidata.org/entity/> PREFIX wdt: <http://www.wikidata.org/prop/direct/> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> PREFIX skos: <http://www.w3.org/2004/02/skos/core#> '
LOG=[]

def sparql(query: str,name: str) -> list[dict]:
    full=PREFIX+query
    path=ROOT/'sources/wikidata'/f'{name}.json'
    (path.parent/(name+'.sparql')).parent.mkdir(parents=True,exist_ok=True)
    (path.parent/(name+'.sparql')).write_text(full,encoding='utf-8')
    url='https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':full,'format':'json'})
    error=None
    for attempt in range(2):
        try:
            obj=json.loads(path.read_text()) if path.exists() else json.loads(fetch(url,path,12_000_000))
            rows=obj['results']['bindings'];LOG.append({'name':name,'sha256':sha(path),'rows':len(rows),'license':'CC0-1.0','endpoint':'https://query.wikidata.org/sparql'})
            time.sleep(1.1);return rows
        except Exception as e:
            error=f'{type(e).__name__}: {e}';time.sleep(3*(attempt+1))
    LOG.append({'name':name,'error':error});print('query failed',name,error,flush=True)
    return []

def qid(value: str) -> str:
    return value.rsplit('/',1)[-1]

def main() -> None:
    cat=json.loads((OLD/'brands.json').read_text());brands=cat['brands']
    raw={i['id']:i for p in json.loads((OLD/'nsi-raw.json').read_text()) for i in p['data']['items'] if i.get('id')}
    qids=set();nsi_aliases=Counter()
    for b in brands:
        aliases=set(b['aliases']);ids=set()
        for r in b['records']:
            item=raw.get(r['nsi_id'],{});tags=item.get('tags',r['tags'])
            # matchNames are literal aliases, never interpreted as regex/code.
            for a in item.get('matchNames',[]):
                if isinstance(a,str) and not re.search(r'[\[\]{}^$|\\]',a):aliases.add(repair(a));nsi_aliases['matchNames']+=1
            for key,val in tags.items():
                if key in ('operator','operator:en','operator:fr','name','short_name','official_name','alt_name','old_name','brand') or key.startswith(('name:','brand:','alt_name:')) and not key.endswith('wikidata'):
                    if isinstance(val,str):aliases.update(repair(a) for a in val.split(';') if a)
                if key in ('brand:wikidata','operator:wikidata','wikidata'):
                    ids.update(re.findall(r'\bQ\d+\b',str(val)))
        b['aliases']=sorted(a for a in aliases if alias_keys(a));b['qids']=sorted(ids);qids.update(ids)
    additions=defaultdict(lambda:{'classes':set(),'categories':set(),'properties':set()})
    for cls,(label,category) in CLASSES.items():
        # Retail chain superclass includes supermarkets/restaurants; classify these
        # only at their specific classes, not the overly broad retail superclass.
        if cls=='Q507619':continue
        query=f'''SELECT DISTINCT ?item ?property WHERE {{
          {{ SELECT DISTINCT ?item ?property WHERE {{
            {{ ?item wdt:P31 wd:{cls}. BIND("P31" AS ?property) }} UNION
            {{ ?item wdt:P452 wd:{cls}. BIND("P452" AS ?property) }}
          }} ORDER BY ?item LIMIT 1200 }}
          FILTER EXISTS {{
            {{ ?item wdt:P17 ?country }} UNION {{ ?item wdt:P159/wdt:P17 ?country }}
            FILTER(?country IN (wd:Q16,wd:Q30))
          }}
        }} ORDER BY ?item ?property LIMIT 250'''
        rows=sparql(query,'class-'+cls)
        for r in rows:
            q=qid(r['item']['value']);a=additions[q];a['classes'].add(cls);a['categories'].add(category);a['properties'].add(r['property']['value'])
        print('class',label,'rows',len(rows),flush=True)
    qids.update(additions)
    names=defaultdict(set)
    ordered=sorted(qids)
    for offset in range(0,len(ordered),60):
        batch=ordered[offset:offset+60]
        query='SELECT DISTINCT ?item ?name WHERE { VALUES ?item { '+' '.join('wd:'+q for q in batch)+' } { ?item rdfs:label ?name } UNION { ?item skos:altLabel ?name } FILTER(LANG(?name) IN ("en","fr")) }'
        for r in sparql(query,f'names-{offset:05d}'):
            names[qid(r['item']['value'])].add(repair(r['name']['value']))
        if offset%300==0:print('names',offset,len(ordered),flush=True)
    for b in brands:
        b['aliases']=sorted(set(b['aliases']) | {a for q in b['qids'] for a in names[q] if alias_keys(a)})
    # Extend holdout closure through operator QIDs and aliases. Remove connected
    # train brands instead of weakening a frozen holdout, and filter their rows.
    heldq={q for b in brands if b['split']!='train' for q in b['qids']}
    heldkeys={k for b in brands if b['split']!='train' for a in b['aliases'] for k in alias_keys(a)}
    excluded={b['brand_id'] for b in brands if b['split']!='train'}
    while True:
        before=(len(heldq),len(heldkeys),len(excluded))
        for b in brands:
            keys={k for a in b['aliases'] for k in alias_keys(a)}
            if b['brand_id'] in excluded or heldq.intersection(b['qids']) or heldkeys&keys:
                excluded.add(b['brand_id']);heldq.update(b['qids']);heldkeys.update(keys)
        for q,a in additions.items():
            keys={k for s in names[q] for k in alias_keys(s)}
            if q in heldq or keys&heldkeys:heldq.add(q);heldkeys.update(keys)
        if before==(len(heldq),len(heldkeys),len(excluded)):break
    lookup=[b for b in brands if b['brand_id'] not in excluded]
    existingq={q for b in brands for q in b['qids']};drops=Counter()
    for q,a in sorted(additions.items()):
        if q in existingq:drops['already_in_NSI']+=1;continue
        if len(a['categories'])!=1:drops['multi_category']+=1;continue
        aliases=sorted(s for s in names[q] if alias_keys(s))
        keys={k for s in aliases for k in alias_keys(s)}
        if q in heldq or keys&heldkeys:drops['heldout_closure']+=1;continue
        if not aliases:drops['missing_en_fr_name']+=1;continue
        lookup.append({'brand_id':'wikidata-'+q,'name':aliases[0],'aliases':aliases,'qids':[q],'category':next(iter(a['categories'])),'source_classes':sorted(a['classes']),'source_properties':sorted(a['properties']),'region':'CA/US country or headquarters country'})
    ambiguous=json.loads((OLD/'ambiguous_brands.json').read_text())
    # Alias category conflicts remain blocked, including NSI vs new WD classes.
    owners=defaultdict(set)
    for b in lookup:
        for a in b['aliases']:
            for k in alias_keys(a):owners[k].add(b['category'])
    conflicts={k for k,c in owners.items() if len(c)>1}
    write(ROOT/'lookup_brands.json',lookup)
    write(ROOT/'brands.json',cat)  # Frozen IDs/splits retained; aliases/QIDs additive.
    write(ROOT/'holdout_exclusions.json',{'qids':sorted(heldq),'alias_keys':sorted(heldkeys),'brand_ids':sorted(excluded),'ambiguity_keys':sorted(conflicts)})
    write(ROOT/'sources/wikidata_classes.json',{q:{'label':v[0],'category':v[1],'used':q!='Q507619'} for q,v in CLASSES.items()})
    write(ROOT/'sources/wikidata_queries.json',{'license':'CC0-1.0','user_agent':'FinanceModelsLab-catpatch3/1.0 (public offline categorizer research)','batch_size':60,'minimum_delay_seconds':1.1,'max_attempts':2,'queries':LOG})
    write(ROOT/'reports/lookup_build.json',{'before_brands':2588,'after_brands':len(lookup),'alias_keys':len(owners),'conflicting_keys':len(conflicts),'heldout_qids':len(heldq),'heldout_alias_keys':len(heldkeys),'excluded_connected_train_brands':sum(b['split']=='train' and b['brand_id'] in excluded for b in brands),'nsi_alias_inputs':dict(nsi_aliases),'new_wikidata_brands':sum(b['brand_id'].startswith('wikidata') for b in lookup),'drops':dict(drops),'failed_queries':sum('error' in r for r in LOG),'lookup_sha256':sha(ROOT/'lookup_brands.json')})
    print(json.dumps(json.loads((ROOT/'reports/lookup_build.json').read_text()),indent=2),flush=True)

if __name__=='__main__':main()
