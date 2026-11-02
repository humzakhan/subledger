"""Public-name Canadian descriptor generator. See README.md for assumptions.

Run from repository root with uv run --quiet --extra lab-train --with duckdb
python experiments/v6/gen.py --n 5000 --out <directory>.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import math
import random
import time
import unicodedata
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from fingerprint import fingerprint

ROOT=Path(__file__).resolve().parents[2]
DATA=Path('F:/projects/finance-models-data')
VERSION='v6-gen-2'
# Design prior, NOT measured transaction frequency. StatCan SHS 2023 anchors
# shelter/food/transport importance (R5/SYNTHESIS); CRA T2125 expense lines add
# advertising/software, professional fees, insurance, interest and office costs.
# Equal household/business emphasis; income and ledger movements are explicit
# assumed row shares. SHS dollar shares cannot be used as row shares directly.
PRIOR=dict(zip(['Income','Internal transfer','Credit card payment','Groceries','Dining & coffee','Transportation','Fuel','Shopping & retail','Housing','Utilities & telecom','Subscriptions & software','Entertainment','Travel','Health & pharmacy','Personal care','Education','Insurance','Fees & interest','Government & taxes','Gifts & donations','Professional services','Cash & ATM'],
               [.06,.035,.035,.12,.12,.065,.055,.10,.05,.045,.04,.035,.025,.035,.02,.015,.025,.025,.025,.015,.02,.035]))
POP=dict(zip('ON QC BC AB MB SK NS NB NL PE NT YT NU'.split(),[40,24*1.5,14,12,3.6,3.1,2.6,2.1,1.3,.45,.11,.11,.10]))
TEMPLATES={
 'Income':['PAYROLL DEPOSIT','DIRECT DEP PAYROLL','DEPOT SALAIRE','PAYROLL / PAIE','DIRECT DEPOSIT','PAY','MOBILE CHEQUE DEPOSIT','E-TRANSFER RECEIVED','GST CANADA','CANADA CHILD BENEFIT','INTEREST PAID','FED PAYMENT'],
 'Internal transfer':['TRANSFER OWN ACCOUNTS','VIREMENT ENTRE COMPTES','ONLINE TRANSFER TO SAVINGS','TRANSFER FROM OWN SAVINGS','TFR-TO','TFR-FR','INTERNET TRANSFER','ONLINE BANKING TRANSFER','TRANSFER TO TFSA','TRANSFER FROM CHEQUING'],
 'Credit card payment':['CREDIT CARD PAYMENT','PAIEMENT CARTE CREDIT','BILL PAYMENT CREDIT CARD','CARD BALANCE PAYMENT','PAYMENT RECEIVED - THANK YOU','PAYMENT - THANK YOU','ONLINE PAYMENT','PAYMENT FROM CHEQUING','PREAUTHORIZED PAYMENT'],
 'Fees & interest':['MONTHLY ACCOUNT FEE','FRAIS MENSUELS','PURCHASE INTEREST','DEBIT INTEREST','ANNUAL FEE','OVERDRAFT INTEREST','SERVICE CHARGE','NSF FEE','FOREIGN TRANSACTION FEE','INTERAC E-TRANSFER FEE','CASH ADVANCE INTEREST'],
 'Cash & ATM':['ATM CASH WITHDRAWAL','RETRAIT GUICHET','ABM WITHDRAWAL','ATM CASH DEPOSIT','CASH WITHDRAWAL','ABM DEPOSIT','NETWORK ATM WITHDRAWAL'],
 'Government & taxes':['CRA TXD','CANADA TXD','CRA TXD/DIM','MUNICIPAL TAX PAYMENT','PAIEMENT TAXES MUNICIPALES','CRA GST/HST PAYMENT','PROPERTY TAX','CITY TAX PAD','SERVICE ONTARIO','SAAQ'],
 'Housing':['INTERAC E-TRANSFER RENT','VIREMENT INTERAC LOYER','MORTGAGE PAD','PRELEVEMENT HYPOTHEQUE','MORTGAGE PAYMENT','RENT PAYMENT','CONDO FEES PAD','PROPERTY MGMT PAD'],
 'Insurance':['INSURANCE PREMIUM PAD','PRELEVEMENT ASSURANCE','PAD INSURANCE','LIFE INSURANCE PAD','AUTO INSURANCE PREMIUM','HOME INSURANCE PAD'],
 'Utilities & telecom':['HYDRO BILL PAYMENT','TELECOM PAD','PAIEMENT FACTURE ELECTRICITE','WATER UTILITY PAD','GAS UTILITY PAD','INTERNET BILL PAYMENT','MOBILE PHONE PAD']}
FRENCH_TEMPLATE=__import__('re').compile(r'(VIREMENT|PAIEMENT|PRELEVEMENT|DEPOT|FRAIS|RETRAIT)')

def normalise(d: dict) -> dict:
    total=sum(max(0,float(v)) for v in d.values())
    if not total: raise ValueError('distribution must have positive mass')
    return {k:max(0,float(v))/total for k,v in d.items()}

def choose(rng: random.Random, d: dict):
    return rng.choices(list(d),weights=list(d.values()),k=1)[0]

def defaults() -> dict:
    q=dict(zip(('p5','p25','p50','p75','p95'),[5,18,45,110,450]))
    shape=dict(digit=.40,star=.14,hash=.04,province_code=.20,url_like=.03,all_caps_word=.98,accented=.005,french_marker=.03)
    return dict(version='v6-fictional-default-1',category_mix=normalise(PRIOR),
        account_type_by_category={c:{'credit_card':0 if c in TEMPLATES else .85,'chequing':1 if c in TEMPLATES else .15} for c in PRIOR},
        account_type_mix={'credit_card':.8,'chequing':.2},length_chars_q=dict(zip(q,[16,23,29,35,48])),tokens_q=dict(zip(q,[2,3,4,5,8])),
        shape_flags=shape,prefix_shapes={'XXXXXX':.6,'XXXX X':.25,'XXX XX':.15},
        tail=dict(store_number_share=.12,city_tail_share=.65,province_tail_share=.2,phone_in_city_share=.02),
        processor_prefix_share=dict(SQ=.04,TST=.025,PAYPAL=.02,GOOGLE=.01,APPLE=.01,AMZN=.01,UBER=.005,DD=.005,SP=.01,OTHER_STAR=.005),
        amount_q_by_category={c:{**{k:v*(25 if c in ('Housing','Income') else 1) for k,v in q.items()},'n':0} for c in PRIOR},round_amount_share=.2,
        merchant_repeat_rows_share={'1':.18,'2-3':.2,'4-10':.22,'>10':.4},txn_per_statement_month_q=dict(zip(q,[3,9,20,40,75])),
        by_account_type={a:{'length_chars_q':dict(zip(q,[16,23,29,35,48])),'shape_flags':shape.copy()} for a in ('credit_card','chequing')})

def merge(base: dict, supplied: dict) -> dict:
    out=base.copy()
    for k,v in supplied.items(): out[k]=merge(out[k],v) if isinstance(v,dict) and isinstance(out.get(k),dict) else v
    return out

def folded(s: str) -> str:
    return unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().upper()

def group_split(seed: int, group: str) -> str:
    v=int(hashlib.sha256(f'{seed}:{group}'.encode()).hexdigest()[:12],16)/16**12
    return 'breadth_merchant' if v<.05 else 'breadth_profile' if v<.10 else 'train'

def places(args, mapping: dict, rng: random.Random) -> tuple[dict,dict,set]:
    import duckdb
    pools=defaultdict(list); seen=Counter(); chains=Counter()
    # Reservoir cap per class, projected columns, one thread, 512 MiB engine cap.
    # Two passes avoid retaining all places and obtain chain location weights.
    con=duckdb.connect(config={'memory_limit':'512MB','threads':'1','preserve_insertion_order':'true'})
    query='''SELECT id,names.primary,taxonomy.primary,addresses[1].locality,
        addresses[1].region,brand.names.primary,websites[1] FROM read_parquet(?)
        WHERE addresses[1].country='CA' AND names.primary IS NOT NULL'''
    try:
        cur=con.execute(query,[str(args.overture)])
        while batch:=cur.fetchmany(4096):
            for oid,name,tax,city,region,brand,website in batch:
                cat=mapping.get(tax)
                # Street-address 'names' carry no merchant evidence.
                if __import__('re').match(r'^\d+[A-Z]?\s',name.strip()): continue
                # Street-suffix names (e.g. a road) and food names under a fuel category are map noise.
                if __import__('re').search(r'(DR|ST|AVE|RD|BLVD|CRES|CRT|CT|LANE|WAY|HWY)\.?$',folded(name).strip()): continue
                if cat=='Fuel' and __import__('re').search(r'CAFE|RESTAURANT|PIZZA|BISTRO|BAR|GRILL',folded(name)): continue
                if cat not in PRIOR: continue
                province=(region or '').upper().removeprefix('CA-')
                aliases={'QUEBEC':'QC','QUÉBEC':'QC','ONTARIO':'ON','BRITISH COLUMBIA':'BC','ALBERTA':'AB','NOVA SCOTIA':'NS','NEW BRUNSWICK':'NB','MANITOBA':'MB','SASKATCHEWAN':'SK','NEWFOUNDLAND AND LABRADOR':'NL','PRINCE EDWARD ISLAND':'PE','YUKON':'YT','NORTHWEST TERRITORIES':'NT','NUNAVUT':'NU'}
                province=aliases.get(province,province)
                if province not in POP: continue
                # Group chain locations together to prevent regional/brand leakage.
                group='brand:'+folded(brand or name)
                seen[cat]+=1; chains[group]+=1
                p=dict(group=group,id=oid,name=name,category=cat,city=city or '',province=province,tax=tax,source='overture',website=website)
                if len(pools[cat])<12000: pools[cat].append(p)
                else:
                    j=rng.randrange(seen[cat])
                    if j<12000: pools[cat][j]=p
        # Mark ANY chain with NB/NS locations as regional, including locations
        # removed by the reservoir; query projected identity fields only.
        regional=set()
        cur=con.execute('''SELECT names.primary,brand.names.primary FROM read_parquet(?) WHERE addresses[1].country='CA' AND upper(addresses[1].region) IN ('NB','NS','CA-NB','CA-NS','NEW BRUNSWICK','NOVA SCOTIA')''',[str(args.overture)])
        while batch:=cur.fetchmany(4096):
            regional.update('brand:'+folded(b or n) for n,b in batch if n)
    finally: con.close()
    for pool in pools.values():
        pool.sort(key=lambda p:p['id'])
        for rank,p in enumerate(pool):
            p['weight']=POP[p['province']] * math.sqrt(chains[p['group']])/(rank+1)**.35
            p['split']='breadth_region' if p['group'] in regional else group_split(args.seed,p['group'])
    return pools,dict(seen),regional

def render(p: dict, account: str, profile: str, t: dict, rng: random.Random) -> tuple[str,dict]:
    tail=t['tail']; shape=merge(t['shape_flags'],t['by_account_type'].get(account,{}).get('shape_flags',{}))
    seller=folded(rng.choice(p['aliases']) if p.get('aliases') and rng.random()<.6 else p['name']); city=folded(p['city'])[:13]
    if rng.random()<shape['accented']: seller=p['name'].upper()
    pref=t['processor_prefix_share']; family=choose(rng,pref) if rng.random()<min(1,sum(pref.values())) else None
    if p['source']=='template': family=None
    # Processor aliases must not falsely suggest that a grocery is an Uber ride.
    allowed={'GOOGLE':'Subscriptions & software','APPLE':'Subscriptions & software','AMZN':'Shopping & retail','UBER':'Transportation','DD':'Dining & coffee','TST':'Dining & coffee'}
    if family in allowed and p['category']!=allowed[family]: family=None
    if family:
        prefix=('PF' if family=='OTHER_STAR' else family)+' *'
        seller=prefix+seller[:20 if family=='SQ' else max(1,25-len(prefix))]
    else: seller=seller[:25]
    store=rng.random()<tail['store_number_share'] and p['source']!='template'
    number=('#' if rng.random()<min(1,shape['hash']/max(.0001,tail['store_number_share'])) else '')+str(rng.randint(*choose(rng,{(100,999):.6,(1000,9999):.25,(10,99):.1,(10000,99999):.05}))) if store else ''
    if not city and p['source']=='lexicon' and rng.random()<.5: city='800555'+str(rng.randrange(10000)).zfill(4)
    has_city=bool(city) and rng.random()<tail['city_tail_share'] and profile!='cardB'
    phone=has_city and rng.random()<tail['phone_in_city_share']
    if phone: city='800555'+str(rng.randrange(10000)).zfill(4)
    elif has_city and p.get('website') and rng.random()<shape['url_like']: city=folded(p['website'].removeprefix('https://').removeprefix('http://'))[:13]
    prov=p['source']!='template' and rng.random()<tail['province_tail_share']
    fields=[seller,number,city if has_city else '',p['province'] if prov else '']
    if profile=='cardB': fields=[number,seller,p['province'] if prov else '']
    if profile=='chqA' and p['source']!='template': fields.insert(0,choose(rng,{'POS PURCHASE':.65,'DEBIT PURCHASE':.3,'ACHAT DEBIT':.05}))
    if profile!='chqA' and (p['source']=='lexicon' or p['category']=='Travel') and p['category'] in ('Travel','Shopping & retail','Subscriptions & software','Dining & coffee') and rng.random()<tail.get('fx_tail_share',0):
        fields.append(f"USD{{usd}} @ 1.{rng.randint(3000,4200)}")  # usd filled from the row amount
    if p['source']=='template' and rng.random()<tail.get('template_ref_share',0):
        fields.append('- '+'*'*11+str(rng.randrange(10000)).zfill(4) if p['category']=='Credit card payment' else str(rng.randrange(10**5,10**9)))
    return ('  ' if profile=='cardB' else ' ').join(f for f in fields if f),dict(store_number_share=store,city_tail_share=has_city,province_tail_share=prov,phone_in_city_share=phone)

def amount(cat: str, account: str, t: dict, rng: random.Random, name: str = '') -> str:
    q=t['amount_q_by_category'][cat]; vals=[max(.01,float(q[k])) for k in ('p5','p25','p50','p75','p95')]
    if vals!=sorted(vals): raise ValueError(f'nonmonotone amount quantiles: {cat}')
    u=rng.random(); knots=[0,.05,.25,.5,.75,.95,1]; v=[vals[0]/2,*vals,vals[-1]*2]
    i=next(i for i in range(6) if u<=knots[i+1]); f=(u-knots[i])/(knots[i+1]-knots[i])
    value=Decimal(str(math.exp(math.log(v[i])*(1-f)+math.log(v[i+1])*f)))
    value=value.quantize(Decimal('1') if rng.random()<t['round_amount_share'] else Decimal('.01'),rounding=ROUND_HALF_UP)
    value=max(Decimal('.01'),value).quantize(Decimal('.01'))
    incoming=(cat=='Cash & ATM' and 'DEPOSIT' in name) or cat=='Income' or (cat=='Credit card payment' and account=='credit_card') or (cat=='Internal transfer' and ('FROM' in name or ('TO ' not in name and rng.random()<.5)))
    return str(value if incoming else -value)

def metadata(path: Path, hashed: bool) -> dict:
    s=path.stat(); out=dict(path=str(path),size_bytes=s.st_size,mtime_ns=s.st_mtime_ns)
    if hashed:
        h=hashlib.sha256()
        with path.open('rb') as f:
            while chunk:=f.read(1024*1024): h.update(chunk)
        out['sha256']=h.hexdigest()
    return out

def peak_memory() -> int | None:
    if __import__('os').name!='nt': return None
    class Counters(ctypes.Structure):
        _fields_=[('cb',ctypes.c_ulong),('faults',ctypes.c_ulong)]+[(k,ctypes.c_size_t) for k in ('peak','working','pp','p','pnp','np','page','peakpage')]
    c=Counters(); c.cb=ctypes.sizeof(c)
    handle=ctypes.windll.kernel32.GetCurrentProcess
    handle.restype=ctypes.c_void_p
    if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(handle()),ctypes.byref(c),c.cb): return c.peak
    return None

def main() -> None:
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--n',type=int,default=200000); ap.add_argument('--seed',type=int,default=612)
    ap.add_argument('--targets',type=Path,default=Path(__file__).with_name('targets.default.json'))
    ap.add_argument('--lexicon',type=Path,default=ROOT/'data/lexicon/merchants-na-v5.A.jsonl')
    ap.add_argument('--map',type=Path,default=DATA/'v6/map/overture_map.json')
    ap.add_argument('--overture',type=Path,default=DATA/'reference/places/raw/overture/2026-10-21.0/ca_us.parquet')
    ap.add_argument('--out',type=Path,required=True); args=ap.parse_args()
    if args.n< len(PRIOR) or args.n>2000000: ap.error('--n must be between 22 and 2000000')
    started=time.perf_counter(); rng=random.Random(args.seed)
    t=merge(defaults(),json.loads(args.targets.read_text(encoding='utf-8')))
    prior=normalise(PRIOR); target=normalise({c:t['category_mix'].get(c,prior[c]) for c in PRIOR})
    blended={c:(prior[c]+target[c])/2 for c in PRIOR}
    floor=max(50,round(2000*args.n/200000))
    # Allocate floored classes first, then proportionally distribute remaining mass.
    mins={c:max(1,min(floor,round(3*blended[c]*args.n))) for c in PRIOR}
    if sum(mins.values())>args.n: mins={c:1 for c in PRIOR}
    counts=mins.copy(); remaining=args.n-sum(counts.values())
    residual=normalise({c:max(0,blended[c]*args.n-counts[c]) for c in PRIOR})
    quotas={c:remaining*residual[c] for c in PRIOR}
    for c in counts: counts[c]+=int(quotas[c])
    for c in sorted(PRIOR,key=lambda c:quotas[c]%1,reverse=True)[:args.n-sum(counts.values())]: counts[c]+=1
    pools,seen,regional=places(args,json.loads(args.map.read_text(encoding='utf-8'))['map'],rng)
    with args.lexicon.open(encoding='utf-8') as f:
        for line in f:
            p=json.loads(line); cat=p['category']
            if cat not in PRIOR or p.get('country') not in ('CA','US','NA',None): continue
            group='brand:'+folded(p['brand'])
            # Apply Overture group split, including regional chain exclusion.
            known=next((x for x in pools.get(cat,[]) if x['group']==group),None)
            pools[cat].append(dict(group=group,name=p['brand'],aliases=[x.rstrip(' #') for x in p.get('tokens',[]) if x.rstrip(' #')],category=cat,city='',province='',tax=None,source='lexicon',weight=15,split='breadth_region' if group in regional else known['split'] if known else group_split(args.seed,group)))
    for c,names in TEMPLATES.items():
        if c not in ('Insurance','Utilities & telecom'): pools[c]=[]
        for i,name in enumerate(names):
            group=f'template:{c}:{i}'
            pools[c].append(dict(group=group,name=name,category=c,city='',province='',tax=None,source='template',weight=15 if FRENCH_TEMPLATE.search(name) else 100,split=group_split(args.seed,group)))
    # A canonical split per identity takes precedence over category/source aliases.
    splits={}
    for pool in pools.values():
        for p in pool:
            old=splits.get(p['group']); splits[p['group']]='breadth_region' if old=='breadth_region' or p['split']=='breadth_region' else p['split']
    args.out.mkdir(parents=True,exist_ok=True)
    train=[]; samples=[]; counters={k:Counter() for k in ('split','category','source','profile')}; ident=0
    with (args.out/'rows.jsonl').open('w',encoding='utf-8',newline='\n') as out:
        for cat,count in counts.items():
            pool=pools[cat]
            if not pool: raise ValueError(f'no permitted merchant source for {cat}')
            # Select disjoint merchant blocks; row-share histogram is approximate,
            # especially where few unique templates/brands exist.
            available=pool.copy(); left=count
            while left:
                if not available: available=pool.copy()
                p=rng.choices(available,weights=[x['weight'] for x in available],k=1)[0]
                available=[x for x in available if x['group']!=p['group']]
                bucket=choose(rng,{k:v/({'1':1,'2-3':2.5,'4-10':7,'>10':24}[k]) for k,v in t['merchant_repeat_rows_share'].items()})
                repeat=min(left,{'1':1,'2-3':rng.randint(2,3),'4-10':rng.randint(4,10),'>10':rng.randint(11,37)}[bucket])
                split=splits[p['group']]
                for _ in range(repeat):
                    account=choose(rng,t['account_type_by_category'].get(cat,t['account_type_mix']))
                    if split=='breadth_profile': account='credit_card'
                    profile='cardB' if split=='breadth_profile' else 'cardA' if account=='credit_card' else 'chqA'
                    entity=p.copy()
                    if not entity['province']: entity['province']=choose(rng,POP)
                    desc,fields=render(entity,account,profile,t,rng); ident+=1
                    row=dict(id=f'v6-{args.seed}-{ident:09}',raw_description=desc,category=cat,amount=(amt:=amount(cat,account,t,rng,p['name'])),account_type=account,profile=profile,source=p['source'],merchant_group=p['group'],overture_category=p['tax'],overture_id=p.get('id'),province=entity['province'],name_truth=p['name'],split=split,generator_version=VERSION,seed=args.seed,render_fields=fields)
                    if '{usd}' in desc:
                        rate=Decimal(desc.rsplit('@ ',1)[1]); row['raw_description']=desc.replace('{usd}',str((abs(Decimal(amt))/rate).quantize(Decimal('.01'))))
                    out.write(json.dumps(row,ensure_ascii=False)+'\n')
                    for k,counter in counters.items(): counter[row[k]]+=1
                    if split=='train':
                        train.append(row)
                        if len(samples)<15: samples.append(row)
                        else:
                            j=rng.randrange(len(train))
                            if j<15: samples[j]=row
                left-=repeat
    fp=fingerprint(train)
    receipt=dict(generator_version=VERSION,seed=args.seed,n=args.n,inputs={k:metadata(getattr(args,k),k!='overture') for k in ('map','lexicon','targets','overture')},counts=counters,broad_prior=prior,blended_prior=blended,realised_mix={c:counts[c]/args.n for c in PRIOR},class_weights={c:blended[c]/(counts[c]/args.n) for c in PRIOR},floor=mins,overture_eligible_counts=seen,shape_comparison={k:{'actual':fp['shape_flags'][k],'target':v} for k,v in t['shape_flags'].items()},runtime_seconds=time.perf_counter()-started,peak_working_set_bytes=peak_memory())
    for name,value in [('receipt',receipt),('fingerprint',fp)]: (args.out/f'{name}.json').write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'counts':counters,'runtime_seconds':receipt['runtime_seconds'],'peak_working_set_bytes':receipt['peak_working_set_bytes']}))
    for r in samples: print(r['raw_description']+' | '+r['category'])

if __name__=='__main__': main()
