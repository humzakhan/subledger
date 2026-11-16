"""Draft map application and NSI vendor keys. Never opens sealed Toronto rows."""
from __future__ import annotations
import csv,hashlib,json,math,random,re,unicodedata,zipfile
from functools import lru_cache
from collections import Counter,defaultdict
from pathlib import Path
import yaml
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DATA=Path('F:/projects/finance-models-data/opencat')
TAX=HERE.parent/'taxonomy'
STOP=set('LE LA LES THE DE DU DES AU AUX ET AND L D CAFE RESTAURANT BAR PIZZA STORE INC LTD LTEE LLC CORP CO ENR CIE COMPANY LIMITED INCORPORATED ENTERPRISES SENC SARL'.split())
LEGAL=set('INC INCORPORATED LLC LLP LP LTD LIMITED CORP CORPORATION CO COMPANY LTEE ENR'.split())
def fold(value:str)->str: return unicodedata.normalize('NFKD',value).encode('ascii','ignore').decode().upper()
def normalize_name(value:str)->str:
 value=re.sub(r'^(?:SQ|TST|SP|PAYPAL)\s*\*\s*','',fold(value))
 value=re.sub(r'#\s*\d+\b',' ',value)
 value=re.sub(r'(?<=[A-Z])\d{2,}\b','',value)
 tokens=re.findall('[A-Z0-9]+',value)
 return ' '.join(t for t in tokens if not t.isdigit() and t not in LEGAL)
def old_key(value:str)->str:
 tokens=re.findall('[A-Z0-9]+',fold(value[:50]));good=[t for t in tokens if not t.isdigit() and t not in STOP]
 return ' '.join((good or tokens)[:2])
def brand_index()->dict[str,str]:
 candidates=defaultdict(dict)
 with zipfile.ZipFile(TAX/'evidence/nsi.zip') as z:
  for name in sorted(z.namelist()):
   if '/data/brands/' not in name or not name.endswith('.json'):continue
   for item in json.loads(z.read(name)).get('items',[]):
    if 'id' not in item:continue
    loc=item.get('locationSet',{});includes=loc.get('include',[]);excludes=loc.get('exclude',[])
    allowed=lambda x:isinstance(x,str) and (x=='001' or x in ('us','ca') or x.startswith(('us-','ca-')))
    if not any(allowed(x) for x in includes) or any(x in ('us','ca','001') for x in excludes):continue
    tags=item.get('tags',{});aliases=list(item.get('matchNames',[]))
    for k,v in tags.items():
     if k in ('name','brand','official_name','short_name','alt_name') or k.startswith(('name:','brand:','alt_name:','official_name:','short_name:')):aliases.extend(v.split(';'))
    for alias in aliases:
     key=normalize_name(alias)
     if key:candidates[key][item['id']]=tags.get('brand:wikidata',item['id'])
 result={}
 for key,ids in candidates.items():
  if len(set(ids.values()))==1:result[key]=min(ids)
 (HERE/'nsi-aliases-v1.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2),encoding='utf-8')
 return result
class Mapper:
 def __init__(self,source:str,version:str="v2"):
  if source not in ('delaware','dc','ct','la','toronto'):raise ValueError('unknown source')
  if version not in ('v1','v2'):raise ValueError('unknown map version')
  self.source=source;self.data=yaml.safe_load((HERE/(source+'-'+version+'.yaml')).read_text(encoding='utf-8'))
  self.old=yaml.safe_load((ROOT/'experiments/public_ledgers/label_map.yaml').read_text(encoding='utf-8'))
  legacy=self.data.get('legacy_guide23')
  if legacy and hashlib.sha256((ROOT/legacy['path']).read_bytes()).hexdigest()!=legacy['sha256']:raise ValueError('frozen public-map-1 hash changed')
 def apply(self,label:str,vendor:str='',native_label_2:str='')->dict[str,str]:
  if self.source=='toronto' and vendor:raise ValueError('sealed source permits labels only')
  e=self.data['entries'].get(label,dict(guide23='U',schedc='U',t2125='U',rule_id='unlisted')).copy()
  if self.source=='la':
   e=self.data.get('secondary_entries',{}).get(label+'||'+native_label_2,e).copy()
  if self.source in ('delaware','dc'):
   key=old_key(vendor)
   over=self.old['key_overrides'].get(key,{})
   if over.get('category','keep')!='keep':e['guide23']=over['category'];e['guide_rule_id']='public-map-1:key:'+key
   else:
    for i,r in enumerate(self.old['family_overrides']):
     if re.search(r['pattern'],vendor.upper()):e['guide23']=r['category'];e['guide_rule_id']=f'public-map-1:family:{i}';break
  return e
class VendorKeys:
 def __init__(self,index:dict[str,str]|None=None):self.index=index if index is not None else json.loads((HERE/'nsi-aliases-v1.json').read_text(encoding='utf-8'))
 def vendor_key(self,vendor_raw:str)->str:
  key=normalize_name(vendor_raw)
  return self.index.get(key,key)
@lru_cache(maxsize=1)
def _default_keys()->VendorKeys:
 return VendorKeys()
def vendor_key(vendor_raw:str)->str:
 """Convenience API; construct VendorKeys once for bulk processing."""
 return _default_keys().vendor_key(vendor_raw)

def run()->None:
 index=brand_index();keys=VendorKeys(index);rng=random.Random(20261116);pool={};seen=Counter();coverage={};rates={};label_counts={}
 for source in ('delaware','dc','ct','la'):
  mapper=Mapper(source);counts=Counter();matched=total=0;labels=Counter();cache={}
  with (DATA/'norm'/(source+'.jsonl')).open(encoding='utf-8') as f:
   for line in f:
    row=json.loads(line);vendor=row['vendor_raw'];label=row['native_label'];labels[label]+=1;total+=1
    if vendor not in cache:cache[vendor]=keys.vendor_key(vendor)
    matched+=normalize_name(vendor) in index
    e=mapper.apply(label,vendor,row.get("native_label_2", ""))
    for target in ('guide23','schedc','t2125'):
     counts[target]+=e[target]!='U'
     stratum=(source,target,label,e[target]=='U');seen[stratum]+=1
     # At most one reservoir row per source/taxonomy/label/U state.
     if rng.randrange(seen[stratum])==0:pool[stratum]={k:row.get(k,'') for k in ('source','vendor_raw','amount','native_label','native_label_2')}|{k:e[k] for k in ('guide23','schedc','t2125')}|{'rule_id':e['rule_id']+';'+e.get('guide_rule_id','exact-label')}
  coverage[source]={k:100*counts[k]/total for k in ('guide23','schedc','t2125')};rates[source]=100*matched/total;label_counts[source]=labels
  print(source,coverage[source],'NSI',rates[source],flush=True)
 mapper=Mapper('toronto');labels=json.loads((TAX/'toronto-counts.json').read_text(encoding='utf-8'));den=sum(labels.values())
 coverage['toronto']={t:100*sum(n for l,n in labels.items() if mapper.apply(l)[t]!='U')/den for t in ('guide23','schedc','t2125')};rates['toronto']=None
 # Draw 260 mapped target strata and 40 U target strata; sqrt weighting tempers high-volume domination.
 picked=[];used=set()
 for unmappable,n in ((False,260),(True,40)):
  candidates=[k for k in pool if k[3]==unmappable]
  ranked=sorted(candidates,key=lambda k:-math.log(max(rng.random(),1e-12))/math.sqrt(seen[k]))
  # Round robin source x target groups for coverage, then weighted fill.
  groups=defaultdict(list)
  for k in ranked:groups[k[:2]].append(k)
  while len([x for x in picked if x[0][3]==unmappable])<n:
   progress=False
   for group in sorted(groups):
    while groups[group]:
     k=groups[group].pop(0);r=pool[k];identity=(r['source'],r['vendor_raw'],r['amount'],r['native_label'])
     if identity not in used:picked.append((k,r));used.add(identity);progress=True;break
    if len([x for x in picked if x[0][3]==unmappable])>=n:break
   if not progress:raise ValueError('insufficient unique audit rows')
 report=ROOT/'reports/opencat';report.mkdir(parents=True,exist_ok=True)
 fields=['source','vendor_raw','amount','native_label','native_label_2','guide23','schedc','t2125','rule_id']
 with (report/'s2b-audit-sample.csv').open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
  for k,r in picked:w.writerow(r|{'rule_id':r['rule_id']+';audit_target='+k[1]})
 receipt=dict(coverage=coverage,nsi_match_rates=rates,audit_rows=len(picked),audit_U_target_rows=40,seed=20261116,alias_count=len(index),input_sha256={s:(DATA/'norm'/(s+'.sha256')).read_text().split()[0] for s in ('delaware','dc','ct','la')})
 (report/'s2b-receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
 lines=['# S2b draft taxonomies, maps and vendor keys','','Drafts await Opus audit; nothing frozen and no episodes built. Coverage measures rule assignment, not accuracy or tax deductibility. Percentages are row-weighted over S2a normalized rows.','','## Taxonomy sizes','']
 for p in sorted(TAX.glob('*-v1.yaml')):
  d=yaml.safe_load(p.read_text(encoding='utf-8'));lines.append(f"- {d['version']}: {len(d['categories'])} categories (U is separate).")
 lines+=['','## Coverage and NSI matches','','| Source | guide23 % | schedc % | t2125 % | NSI row match % |','|---|---:|---:|---:|---:|']
 for s,c in coverage.items():lines.append(f"| {s} | {c['guide23']:.3f} | {c['schedc']:.3f} | {c['t2125']:.3f} | "+(f'{rates[s]:.3f}' if rates[s] is not None else 'not computed: sealed vendors')+' |')
 lines+=['','Toronto coverage uses only distinct label counts; no row/vendor inspection. Its NSI rate requires a separately authorized counts-only vendor pass. No Toronto labels or counts appear in this report.','','## Provenance and licensing','','See taxonomy/evidence/manifest.json for URLs, retrieval date, pinned NSI commit and downloaded SHA-256 hashes. NSI brand files and BSD-3 licence are retained in the pinned archive; no OSM place database is used. Alias index includes only explicit US/CA/worldwide location sets; subnational exclusions may cause conservative omission. Conflicting aliases with different Wikidata brands are excluded; equivalent IDs select the lexicographically first ID. Geometry/custom location sets are omitted, so match rates are lower bounds for this matcher, not full NSI coverage.','','IRS Schedule C is a US government work. CRA category facts are represented with independently written descriptions, not copied form prose. CRA page fetch timed out; form-line review remains open. Delaware and CT: public domain. DC and LA: CC BY 4.0, attributed to DC Office of Contracting and Procurement and City of Los Angeles Controller. Toronto: Contains information licensed under the Open Government Licence – Toronto (https://open.toronto.ca/open-data-licence/). Source attribution details remain in S2a. Optional Wikidata P452 retrieval skipped.','','## Audit design','','300 unique public rows: 260 mapped target strata and 40 U target strata. Deterministic one-row reservoirs by source × target taxonomy × native label × U status, then source/target round-robin selection with square-root volume weights. All three assignments accompany each row; audit_target in rule_id identifies the sampled stratum. Other assignments in a mapped stratum may be U. This is a review sample, not gold and not an unbiased noise estimator without stratum weights. No row is used as a training label.','','## Ambiguity decisions','','Top 20 highest-volume native labels with at least one U assignment (operational definition of ambiguous); includes inherited public-map-1 decisions. Unknown purpose stays U.']
 for s,counts in label_counts.items():
  mapper=Mapper(s);lines+=['',f'### {s}','','| Native label | Rows | guide23 | schedc | t2125 | Decision |','|---|---:|---|---|---|---|']
  amb=[(l,n) for l,n in counts.most_common() if 'U' in [mapper.apply(l)[t] for t in ('guide23','schedc','t2125')]][:20]
  for l,n in amb:
   e=mapper.apply(l);lines.append(f"| {l.replace('|','/')} | {n} | {e['guide23']} | {e['schedc']} | {e['t2125']} | {e['rule_id']}; insufficient specific purpose for U fields |")
 lines+=['','## Open decisions','','- Opus must audit map noise, broad expense labels, and tax-line semantics before freezing.','- CRA line list awaits publisher-source verification after timeout.','- Toronto NSI aggregate requires explicit permission to process vendor strings without exposing them.','- No business purpose or tax eligibility is inferred from merchant industry alone; broad MCC retail labels usually remain U in tax maps.']
 (report/'s2b-maps.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
if __name__=='__main__':run()
