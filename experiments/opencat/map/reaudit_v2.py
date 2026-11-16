import sys,csv,json,random,math,yaml,hashlib
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import Mapper,VendorKeys,normalize_name,HERE,ROOT,DATA,TAX
TARGETS=('guide23','schedc','t2125');REPORT=ROOT/'reports/opencat'
def identity(r):return tuple(str(r.get(k,'')) for k in ('source','vendor_raw','amount','native_label'))
def run():
 rng=random.Random(20261117);first=list(csv.DictReader((REPORT/'s2b-audit-sample.csv').open(encoding='utf-8')));excluded={identity(r) for r in first};keys=VendorKeys();coverage={};rates={};pool={};seen=Counter();pairs=Counter();changes={}
 for source in ('delaware','dc','ct','la'):
  maps=[Mapper(source,v) for v in ('v1','v2')];cnt=[Counter(),Counter()];total=matched=0;cache={}
  changes[source]={l for l,e in maps[1].data['entries'].items() if e!=maps[0].data['entries'][l]}
  with (DATA/'norm'/(source+'.jsonl')).open(encoding='utf-8') as f:
   for line in f:
    r=json.loads(line);label=r['native_label'];vendor=r['vendor_raw'];secondary=r.get('native_label_2','');total+=1
    if source=='la':pairs[(label,secondary)]+=1
    key=(label,vendor if source in ('delaware','dc') else '',secondary)
    if key not in cache:
     es=[m.apply(label,vendor,secondary) for m in maps];cache[key]=(es,normalize_name(vendor) in keys.index)
    es,match=cache[key]
    # NSI depends on vendor even where map cache does not.
    matched+=match if source in ('delaware','dc') else normalize_name(vendor) in keys.index
    for i,e in enumerate(es):
     for t in TARGETS:cnt[i][t]+=e[t]!='U'
    if identity(r) in excluded:continue
    e=es[1];changed=label in changes[source] or (source=='la' and label+'||'+secondary in maps[1].data.get('secondary_entries',{}))
    for target in TARGETS:
     k=(source,target,label,secondary if source=='la' else '',e[target]=='U',changed);seen[k]+=1
     if rng.randrange(seen[k])==0:pool[k]={x:r.get(x,'') for x in first[0]}|{x:e[x] for x in TARGETS}|{'rule_id':e['rule_id']+';'+e.get('guide_rule_id','exact-label')}
  coverage[source]={v:{t:100*cnt[i][t]/total for t in TARGETS} for i,v in enumerate(('v1','v2'))};rates[source]=100*matched/total;print(source,coverage[source],rates[source],flush=True)
 labels=json.loads((TAX/'toronto-counts.json').read_text(encoding='utf-8'));coverage['toronto']={}
 for v in ('v1','v2'):
  m=Mapper('toronto',v);coverage['toronto'][v]={t:100*sum(n for l,n in labels.items() if m.apply(l)[t]!='U')/sum(labels.values()) for t in TARGETS}
 rates['toronto']=None
 picked=[];used=set()
 for u,changed,n in ((False,True,156),(False,False,104),(True,True,24),(True,False,16)):
  groups=defaultdict(list)
  for k in sorted((k for k in pool if k[4]==u and k[5]==changed),key=lambda k:-math.log(max(rng.random(),1e-12))/math.sqrt(seen[k])):groups[k[:2]].append(k)
  count=0
  while count<n:
   progress=False
   for group in sorted(groups):
    while groups[group]:
     k=groups[group].pop(0);r=pool[k]
     if identity(r) not in used:used.add(identity(r));picked.append((k,r));count+=1;progress=True;break
    if count==n:break
   if not progress:raise ValueError(('insufficient strata',u,changed,count,n))
 with (REPORT/'s2b-reaudit-sample.csv').open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(first[0]));w.writeheader()
  for k,r in picked:w.writerow(r|{'rule_id':r['rule_id']+';audit_target='+k[1]})
 receipt={'coverage':coverage,'nsi_match_rates':rates,'audit_rows':len(picked),'audit_changed_rows':180,'audit_U_target_rows':40,'first_sample_overlap':len(used & excluded),'seed':20261117,'sampling':'source/target round-robin; sqrt-volume weighted one-row reservoirs; 180 changed and 120 unchanged target strata; 40 U target rows','map_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.glob('*-v[12].yaml')}}
 (REPORT/'s2b-v2-receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
 (REPORT/'s2b-la-pair-counts.json').write_text(json.dumps([{'native_label':a,'native_label_2':b,'rows':n} for (a,b),n in pairs.most_common(100)],indent=2),encoding='utf-8')
if __name__=='__main__':run()
