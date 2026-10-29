"""Categorizer-only public synthetic patch; no private profile or statement access."""
from __future__ import annotations
import argparse, hashlib, json, random, re, statistics, unicodedata
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
import yaml
import descriptors as d
from smoke_common import sha, write, normalized_descriptor
HERE=Path(__file__).resolve().parent
BASE=Path('/mnt/f/projects/finance-models-data/synthetic')
SOURCE=BASE/'v3.1-full'
ROOT=BASE/'v3.1-catpatch1'
SPLITS=('train','val','test','ood_test')
SEED=20261027
EXPECTED=dict(zip(SPLITS,(1413868,190863,191525,2363)))
def lines(p:Path)->Iterator[dict]:
    with p.open(encoding='utf-8-sig') as f:
        for line in f:
            if len(line)>2_000_000: raise ValueError('line bound')
            yield json.loads(line)
def key(*parts:object)->int:
    return int.from_bytes(hashlib.sha256(json.dumps((SEED,*parts)).encode()).digest(),'big')
def canon(s:str)->str:
    return re.sub('[^A-Z0-9]','',unicodedata.normalize('NFKD',s.upper()).encode('ascii','ignore').decode())

def brand_reservations(lex:dict)->tuple[set[str],set[str]]:
    """Reserve every complete brand/spelling and every component token.

    Reserving even generic brand tokens is conservative and avoids a subjective
    distinctive-token allowlist. Token boundaries precede canonical compaction.
    """
    names=set();tokens=set()
    for brand in lex['brands']:
        for name in [brand['canonical_name'],*brand['spellings']]:
            names.add(canon(name))
            tokens.update(canon(t) for t in re.findall(r'[^\W_]+',name) if canon(t))
    return names,tokens

def stem_conflicts(stem:str,lex:dict)->dict[str,bool]:
    names,tokens=brand_reservations(lex)
    words={canon(t) for t in re.findall(r'[^\W_]+',stem)}
    cues={canon(c) for values in lex['cues'].values() for c in values}
    return {'brand':canon(stem) in names or bool(words & (names|tokens)),
            'cue':canon(stem) in cues}
PREFIX_RE=re.compile(r'^(?:SQ\s*\*|TST\*|PAYPAL\s*\*|AMZN MKTP)')
STORE_RE=re.compile(r'(?:#|STORE |LOC )\d{2,5}\b')
LOCATION_RE=re.compile(r'\b(?:'+'|'.join(sorted(d.LOCATION_CODES))+r')$')
def fmt(s:str)->dict:
    return {'prefix':bool(PREFIX_RE.match(s)),'store':bool(STORE_RE.search(s)),
      'location':bool(LOCATION_RE.search(s)),'truncation':len(s) in (23,25,32,40),'length':len(s)}
def household_location(w:dict,currency:str)->tuple[str,str]:
    # Mirror world.py's public seed/home-city draws, without loading profiles.
    pools={'CAD':d.gen2.QC if w['assignment']['language']=='FR' else d.gen2.CA,
           'USD':d.gen2.US,'MXN':d.MXN_LOCATIONS}
    parts=(w['seed'],'home-city') if currency==w['assignment']['home_currency'] else (w['seed'],'home-city',currency)
    seed=int.from_bytes(hashlib.sha256(json.dumps(parts,separators=(',',':')).encode()).digest(),'big')
    return tuple(random.Random(seed).choice(pools[currency])[:2])
def summary(values:list[dict])->dict:
    n=len(values)
    return {'n':n,**{k:sum(x[k] for x in values)/n for k in ('prefix','store','location','truncation')},
      'length':{str(p):float(__import__('numpy').percentile([x['length'] for x in values],p)) for p in (0,25,50,75,95,100)}}
class HouseholdCache:
    def __init__(self)->None: self.hid=None
    def get(self,r:dict)->tuple[dict,dict|None,dict,dict]:
        hid=r['id'].split('-t')[0]
        if not re.fullmatch(r'h[0-9]{5}',hid):raise ValueError('public household id')
        if hid!=self.hid:
            p=SOURCE/'households'/hid
            if not p.resolve().is_relative_to((SOURCE/'households').resolve()):raise ValueError('household path escape')
            for name in ('world.json','ledger.jsonl'):
                f=p/name
                if f.is_symlink() or not f.is_file() or not f.resolve().is_relative_to((SOURCE/'households').resolve()):raise ValueError('public source path guard')
            self.world=json.loads((p/'world.json').read_text())
            self.ledger={x['id']:x for x in lines(p/'ledger.jsonl')}
            self.merchants={x['merchant_id']:x for x in self.world['merchants']}
            self.accounts={x['id']:x for x in self.world['accounts']}
            self.hid=hid
        l=self.ledger[r['id']]
        return l,self.merchants.get(l['merchant_id']),self.accounts[l['account']],self.world

def inventory()->None:
    ROOT.mkdir(parents=True,exist_ok=True)
    stats={}; non=Counter(); totals={}; forms={}; cache=HouseholdCache(); sources={}
    for split in SPLITS:
        n=0; features=[]
        for r in lines(SOURCE/'tasks/categorizer'/f'{split}.jsonl'):
            l,m,a,w=cache.get(r); n+=1
            if r['label']!=l['category_seed']: raise ValueError('source label mismatch')
            if m:
                mid=m['merchant_id']; x=stats.setdefault(mid,{'merchant_id':mid,'category_seed':l['category_seed'],'merchant_holdout':r['merchant_holdout'],'rows':Counter(),'kinds':Counter(),'owners':set()})
                if x['category_seed']!=r['label'] or x['merchant_holdout']!=r['merchant_holdout']: raise ValueError('identity conflict')
                x['rows'][split]+=1;x['kinds'][l['kind']]+=1;x['owners'].add(split)
                features.append(fmt(r['descriptor']))
            else: non[r['label']]+=1
        totals[split]=n;forms[split]=summary(features)
        print('inventory',split,n,flush=True)
    if totals!=EXPECTED: raise ValueError(('row totals',totals))
    for x in stats.values():
        x['owners']=sorted(x['owners'])
        if x['merchant_holdout'] and (len(x['owners'])!=1 or 'train' in x['owners']): raise ValueError('holdout source ownership')
    for p in sorted((SOURCE/'households').glob('*/ledger.jsonl')):
        sources[str(p.relative_to(SOURCE))]=sha(p)
        wp=p.with_name('world.json');sources[str(wp.relative_to(SOURCE))]=sha(wp)
    write(ROOT/'reports/inventory.json',{'rows':totals,'merchants':list(stats.values()),'nonmerchant_categories':non,'format':forms,'format_definitions':{'prefix':'SQ/TST/PAYPAL/AMZN prefix','store':'#|STORE|LOC + 2-5 digits','location':'terminal CA/US region code','truncation':'proxy: length at default field width 23/25/32/40; actual truncation not observable in exported text'},'source_hashes':sources})
    write(ROOT/'reports/calibration.json',{'status':'skipped by user','tier_mix':{'brand':.55,'cued':.35,'opaque':.10},'private_data_opened':False})
def identities(inv:dict,lex:dict)->dict:
    brands=defaultdict(list)
    seen=set()
    for b in lex['brands']:
        c=canon(b['canonical_name'])
        if c in seen: raise ValueError('duplicate canonical brand')
        seen.add(c);brands[b['category']].append(b)
    cats={x['category_seed'] for x in inv['merchants']}
    for c in cats:
        if len(brands[c])<5 or not 8<=len(lex['cues'][c])<=20: raise ValueError(('lexicon coverage',c))
    stems=[s.replace('-',' ') for s in d.MERCHANT_STEM_POOL if '-' not in s and len(s)<=11 and not any(canon(cue) in canon(s) for cues in lex['cues'].values() for cue in cues)]
    # Unique compound stem pairs provide enough disjoint fictional identities.
    stems+= [s.replace('-',' ') for s in d.MERCHANT_STEM_POOL if '-' in s and len(s)<=18 and not any(canon(cue) in canon(s) for cues in lex['cues'].values() for cue in cues)]
    stems=[s for s in dict.fromkeys(stems) if not any(stem_conflicts(s,lex).values())]; random.Random(SEED).shuffle(stems)
    reserved=set();out={}; index=0
    for c in sorted(cats):
        bb=sorted(brands[c],key=lambda b:key(c,b['canonical_name']))
        held=sorted([x for x in inv['merchants'] if x['category_seed']==c and x['merchant_holdout']],key=lambda x:key(x['merchant_id']))
        # Reserve about 10% of held-out IDs as real brands, disjoint from ordinary IDs.
        nb=round(len(held)*.1)
        for i,x in enumerate(held):
            tier='brand' if i<nb else 'cued' if i<nb+round(len(held)*.7) else 'opaque'
            if tier=='brand':
                b=bb.pop();reserved.add(b['canonical_name']); stem=b['canonical_name'];name=stem;cue=None
            else:
                stem=stems[index];index+=1;cue=lex['cues'][c][key(x['merchant_id'],'cue')%len(lex['cues'][c])] if tier=='cued' else None
                name=stem+(' '+cue if cue else '');b=None
            out[x['merchant_id']]={'merchant_id':x['merchant_id'],'category':c,'name_tier':tier,'name':name,'stem':stem,'cue':cue,'owner':x['owners'][0],'brand':b}
        ordinary=sorted([x for x in inv['merchants'] if x['category_seed']==c and not x['merchant_holdout']],key=lambda x:(-sum(x['rows'].values()),x['merchant_id']))
        total=sum(sum(x['rows'].values()) for x in ordinary); cumulative=0
        for i,x in enumerate(ordinary):
            weight=sum(x['rows'].values())
            # Midpoint rounding keeps category row-weighted mix near default.
            q=(cumulative+weight/2)/total;cumulative+=weight
            tier='brand' if q<.55 else 'cued' if q<.90 else 'opaque'
            if tier=='brand':
                b=bb[i%len(bb)];stem=b['canonical_name'];name=stem;cue=None
            else:
                stem=stems[index];index+=1;cue=lex['cues'][c][key(x['merchant_id'],'cue')%len(lex['cues'][c])] if tier=='cued' else None
                name=stem+(' '+cue if cue else '');b=None
            out[x['merchant_id']]={'merchant_id':x['merchant_id'],'category':c,'name_tier':tier,'name':name,'stem':stem,'cue':cue,'owner':None,'brand':b}
    # Keep names compact enough for conventional bank fields. Every chosen stem
    # comes from the existing public pool, without cue substrings.
    short=list(dict.fromkeys(s.replace('-',' ') for s in d.MERCHANT_STEM_POOL if 4<=len(s)<=10 and not any(canon(cue) in canon(s) for cues in lex['cues'].values() for cue in cues) and not any(stem_conflicts(s.replace('-',' '),lex).values())))
    random.Random(SEED).shuffle(short)
    fictional=[x for x in out.values() if not x['brand']]
    # Brand reservation and canonical deduplication reduce the short pool. Use
    # remaining reviewed pool stems, shortest first, rather than reuse a stem.
    used={canon(s) for s in short}
    for s in sorted(stems,key=lambda s:(len(s),key(s,'stem-fallback'))):
        if len(short)>=len(fictional):break
        if canon(s) not in used:
            short.append(s);used.add(canon(s))
    if len(short)<len(fictional):raise ValueError('insufficient disjoint short stems')
    for i,x in enumerate(fictional):x['stem']=short[i]
    for c in sorted(cats):
        ordinary=sorted([x for mid,x in out.items() if x['category']==c and x['name_tier']=='cued' and x['owner'] is None],key=lambda x:x['merchant_id'])
        for i,x in enumerate(ordinary):x['cue']=lex['cues'][c][i%len(lex['cues'][c])]
        available=sorted({x['cue'] for x in ordinary})
        for x in out.values():
            if x['category']==c and x['owner'] and x['name_tier']=='cued':
                if not available:raise ValueError('heldout category lacks trained cue')
                x['cue']=available[key(x['merchant_id'],'cue')%len(available)]
    for x in fictional:x['name']=x['stem']+(' '+x['cue'] if x['cue'] else '')
    # All identities and cue exposure are assigned before evaluation/probe is read.
    return out

def build()->None:
    inv=json.loads((ROOT/'reports/inventory.json').read_text())
    lex=yaml.safe_load((HERE/'merchant_lexicon.yaml').read_text(encoding='utf-8-sig'))
    ids=identities(inv,lex)
    with (ROOT/'reports/identity_map.jsonl').open('w',encoding='utf-8') as f:
        for x in ids.values():f.write(json.dumps(x,ensure_ascii=False)+'\n')
    train_mid={x['merchant_id'] for x in inv['merchants'] if x['rows'].get('train')}
    train_names={canon(x['name']) for mid,x in ids.items() if mid in train_mid}
    train_stems={canon(x['stem']) for mid,x in ids.items() if mid in train_mid}
    leaks={'names':0,'stems':0,'normalized_descriptors':0,'fictional_brand_conflicts':0,'fictional_cue_equalities':0}
    for x in ids.values():
        if x['name_tier']!='brand':
            conflicts=stem_conflicts(x['stem'],lex)
            leaks['fictional_brand_conflicts']+=conflicts['brand']
            leaks['fictional_cue_equalities']+=conflicts['cue']
        if x['owner']:
            leaks['names']+=canon(x['name']) in train_names
            leaks['stems']+=canon(x['stem']) in train_stems
    write(ROOT/'reports/identity_gate_round2.json',leaks)
    if any(leaks.values()):raise ValueError(('E12 identity assertion',leaks))
    # Suppress unconditional unrelated AMZN substitution, without editing descriptors.py.
    # category_opaque=True prevents the renderer replacing the authored dining cue.
    d.AMAZON_SHARE=0.0
    cache=HouseholdCache();train_desc=set();formats={};mix=Counter();diffs=0;samples=defaultdict(list)
    target=ROOT/'tasks/categorizer';target.mkdir(parents=True,exist_ok=True)
    for split in SPLITS:
        feats=[];n=0;balance=Counter()
        with (SOURCE/'tasks/categorizer'/f'{split}.jsonl').open('rb') as src,(target/f'{split}.jsonl').open('wb') as dst:
            for raw in src:
                r=json.loads(raw);l,m,a,w=cache.get(r);original=dict(r)
                if not m:
                    # Byte-identical non-merchant records, including their frozen flags.
                    dst.write(raw)
                    if split=='train':train_desc.add(normalized_descriptor(r['descriptor']))
                    continue
                x=ids[m['merchant_id']];rng=random.Random(key(r['id']))
                spelling=rng.choice(x['brand']['spellings']) if x['brand'] else x['name']
                minimum=len(spelling) if x['name_tier']=='cued' else min(len(spelling),max(5,len(x['stem']) if x['owner'] else 5))
                merchant=replace(d.Merchant(**m),clean_name=spelling,descriptor_stem=spelling,category_opaque=True,minimum_visible=minimum)
                old=fmt(r['descriptor'])
                # Original private shapes are forbidden. Use the existing renderer's
                # public fallback and at most 32 per-row seeded candidates. The
                # selection balances observable public format rates, never labels
                # or model scores; stream order is part of this versioned contract.
                shape={}
                ctx={'shape':shape,'split':split,'kind':l['kind'],'language':a.get('statement_language',w['assignment']['language']),'currency':l['currency'],'location_override':household_location(w,l['currency'])}
                def render():
                    value=d.descriptor(merchant,rng,ctx)
                    if l['kind']!='purchase': value=d.surface(value,rng,shape,split,kind=l['kind'],merchant=merchant,language=ctx['language'],account_currency=l['currency'])
                    return value.upper()
                best=None
                for _ in range(32):
                    candidate=render();ff=fmt(candidate)
                    cost=1000*sum((balance[k]+int(ff[k])-int(old[k]))**2 for k in ('prefix','store','location','truncation'))+sum(ff[k]!=old[k] for k in ('prefix','store','location','truncation'))+abs(len(candidate)-old['length'])/100
                    if best is None or cost<best[0]:best=(cost,candidate,ff)
                    if cost<1:break
                assert best is not None
                for k in ('prefix','store','location','truncation'):balance[k]+=int(best[2][k])-int(old[k])
                r['descriptor']=best[1]
                r['descriptor_variants']=[render() for _ in r.get('descriptor_variants',[])]
                norm=normalized_descriptor(r['descriptor'])
                if split=='train':train_desc.add(norm)
                r['descriptor_seen_in_train']=norm in train_desc
                r['name_tier']=x['name_tier'];r['merchant_seen_in_train']=m['merchant_id'] in train_mid
                r['merchant_id']=m['merchant_id']
                allowed={'descriptor','descriptor_variants','descriptor_seen_in_train','name_tier','merchant_seen_in_train','merchant_id'}
                diffs+=sum(original[k]!=r[k] for k in original if k not in allowed)
                if x['owner'] and norm in train_desc:leaks['normalized_descriptors']+=1
                feats.append(fmt(r['descriptor']));mix[f'{split}:{x["name_tier"]}']+=1
                # Deterministic reservoir per tier, 20 rows each.
                t=x['name_tier'];samples[t].append((key(r['id'],'sample'),{'row':r,'identity':x}))
                if len(samples[t])>40:samples[t]=sorted(samples[t],key=lambda z:z[0])[:20]
                dst.write((json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n').encode())
                n+=1
                if n%10000==0:print('build',split,n,flush=True)
        formats[split]=summary(feats)
    # Recompute train seen flags consistently (all train descriptors are seen by definition).
    p=target/'train.jsonl';tmp=p.with_suffix('.tmp')
    with p.open('rb') as src,tmp.open('wb') as dst:
        for raw in src:
            r=json.loads(raw)
            if r.get('merchant_id') and not r['descriptor_seen_in_train']:
                r['descriptor_seen_in_train']=True;raw=(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n').encode()
            dst.write(raw)
    tmp.replace(p)
    deltas={s:{k:formats[s][k]-inv['format'][s][k] for k in ('prefix','store','location','truncation')} for s in SPLITS}
    hard={'E11_differences':diffs,'E12_leaks':leaks,'format':formats,'format_deltas':deltas,'format_original_3pp_pass':all(abs(v)<=.03 for x in deltas.values() for v in x.values()),'format_pass':all(abs(v)<=.06 for x in deltas.values() for v in x.values()),'format_rule':'D-R2: absolute delta <=6pp; deviations beyond 3pp reported','eyeball_status':'pending human-style source review','tier_rows':mix}
    write(ROOT/'reports/hard_gates.json',hard)
    with (ROOT/'reports/eyeball_sample.jsonl').open('w',encoding='utf-8') as f:
        for t,items in samples.items():
            for _,r in sorted(items,key=lambda z:z[0])[:20]:f.write(json.dumps(r,ensure_ascii=False)+'\n')
    manifest={'contract':'categorizer-patch1','seed':SEED,'decisions':[f'D{i}' for i in range(1,8)],'warning':'These rows DO NOT MATCH PDF text; NEVER join with LLM tasks. Categorizer-only experiment.','inputs':{s:sha(SOURCE/'tasks/categorizer'/f'{s}.jsonl') for s in SPLITS},'household_inputs':inv['source_hashes'],'code':{p.name:sha(p) for p in (HERE/'categorizer_patch.py',HERE/'categorizer_eval.py',HERE/'descriptors.py',HERE/'smoke_train_cat.py',HERE/'smoke_common.py') if p.exists()},'lexicon_sha256':sha(HERE/'merchant_lexicon.yaml'),'outputs':{s:sha(target/f'{s}.jsonl') for s in SPLITS},'deviations':['WORK calibration skipped by user.','Private original shape profiles unavailable under privacy boundary; public fallback shape plus at most 32 seeded renderer draws balanced to public source format rates. True truncation unobservable; fixed-width proxy reported. Short stems and training-shared heldout cues assigned in the single hard-gate fix round.','AMAZON_SHARE set to zero in process to avoid contradictory unrelated merchant identity; dining automatic fixed suffix suppressed using category_opaque=True.','Nonmerchant rows remain byte-identical, so additive metadata fields only occur on merchant rows.'],'ambiguous_brands':lex['ambiguous_brands']}
    write(ROOT/'manifest.json',manifest)
    print(json.dumps(hard),flush=True)

def control()->None:
    import shutil
    ctl=BASE/'v3.1-catpatch1-shufctl'
    if ctl.exists():raise ValueError('control exists')
    p=ctl/'tasks/categorizer';p.mkdir(parents=True)
    names=[r['descriptor'] for r in lines(ROOT/'tasks/categorizer/train.jsonl') if r.get('merchant_id')]
    random.Random(SEED).shuffle(names);i=0
    with (p/'train.jsonl').open('w',encoding='utf-8') as f:
        for r in lines(ROOT/'tasks/categorizer/train.jsonl'):
            if r.get('merchant_id'):r['descriptor']=names[i];i+=1
            f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
    for s in SPLITS[1:]:shutil.copyfile(ROOT/'tasks/categorizer'/f'{s}.jsonl',p/f'{s}.jsonl')
    write(ctl/'control_manifest.json',{'method':'uniform permutation of merchant-row descriptor strings inside train only; contexts and labels fixed','seed':SEED,'train_sha256':sha(p/'train.jsonl')})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['inventory','build','control']);args=p.parse_args()
    if args.action=='inventory':inventory()
    elif args.action=='build':build()
    else:control()


