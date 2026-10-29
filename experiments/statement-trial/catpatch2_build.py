"""Categorizer-only patch2 export. Frozen source fields and nonmerchant bytes survive."""
from __future__ import annotations
import hashlib,json,random,string,time
from pathlib import Path
from collections import defaultdict,Counter
from itertools import zip_longest
import yaml
from normalize import normalize,MOJIBAKE,repair
from smoke_common import sha,write
HERE=Path(__file__).resolve().parent
BASE=Path('/mnt/f/projects/finance-models-data/synthetic')
ROOT=BASE/'v3.1-catpatch2'; OLD=BASE/'v3.1-catpatch1'; FULL=BASE/'v3.1-full'
SEED=20261027
SPLITS=('train','val','test','ood_test')

def seed(*parts:object) -> int:
    return int.from_bytes(hashlib.sha256(json.dumps((SEED,*parts)).encode()).digest()[:8],'big')

def lines(path:Path):
    with path.open(encoding='utf-8-sig') as f:
        for line in f:
            if len(line)>2_000_000:raise ValueError('line bound')
            yield json.loads(line)

EXTRA={
'groceries':['ÉPICERIE','SUPERMARCHÉ','MARCHÉ','GROCER','GROCERS','FOOD MARKET','FRUIT MARKET','MERCADO','ALIMENTS','FRESH FOODS'],
'dining_coffee':['CAFÉ','CAFFE','COFFEEHOUSE','PIZZERIA','PIZZA KITCHEN','SANDWICH','RESTAURANT','RESTO','BURGER','NOODLES','SUSHI BAR','PUB','EATERY','PATISSERIE','PÂTISSERIE','BAGELS','BBQ','CHICKEN','BAKEHOUSE','BREWERY'],
'fuel':['GAS BAR','GAS STATION','STATION ESSENCE','FUEL STOP','SERVICE STATION','CARBURANTS'],
'shopping_retail':['BOOKSHOP','BOOKS','HOME GOODS','HOME GOOD','CLOTHES','VÊTEMENTS','LIBRAIRIE','QUINCAILLERIE','GENERAL STORE','DEPARTMENT STORE','SHOES','SPORTING GOODS','MEUBLES','FURNITURE','TOYS'],
'health_pharmacy':['DRUGS','PHARM','PHARMACIES','PHARMACEUTICAL','DENTISTRY','MEDICINE','SANTÉ','HOSPITAL','VETERINARY','OPTICAL','OPTOMETRIST','DOCTOR'],
' transportation':[],
 'transportation':['SHUTTLE','CAB','CABS','BUS','AUTO SERVICE','AUTO SERVICES','CAR REPAIR','GARAGE','AUTOMOTIVE','MÉCANIQUE','PARK','TRANSPORT','TIRE','TYRES'],
'housing':['PROPERTY MANAGEMENT','PROPERTIES','RENTAL HOUSING','RENT PMT','APARTMENT','RÉSIDENCE','GESTION IMMOBILIÈRE','HYPOTHÈQUE'],
'utilities_telecom':['HYDROÉLECTRICITÉ','ELECTRICITY','WATER UTILITY','GAZ NATUREL','NATURAL GAS','WIRELESS','BROADBAND','CABLE','INTERNET SERVICE','TÉLÉCOM'],
'subscriptions_software':['SOFTWARE APP','BOOKKEEPING APP','WEB HOST','WEB HOSTING','DIGITAL SUBSCRIPTION','CLOUD SERVICE','LOGICIELS','ABONNEMENTS','STREAM','APP'],
'entertainment':['MOVIES','MOVIE','THEATER','THÉÂTRE','FESTIVAL','TICKETS','GAMING','CINÉMA','MUSÉE','LIVE MUSIC','ESCAPE ROOM','FITNESS','GYM'],
 'travel':['CAR RENTAL','LOCATION AUTO','AIRLINE','AIRWAYS','HOTELS','HOTEL RESORT','INN','LODGE','SUITES','VACANCES','MOTELS'],
'personal_care':['BARBERSHOP','BARBER SHOP','HAIRCUT','HAIR SALON','NAIL SALON','BEAUTY SALON','COIFFURE','ESTHÉTIQUE','MASSOTHERAPIE'],
'education':['COLLEGE','COLLÈGE','ÉCOLE','UNIVERSITÉ','LESSONS','LEARNING','FORMATION','COURS EN LIGNE'],
'insurance':['INSURANCES','ASSURANCES','AUTO INSURANCE','LIFE INSURANCE','ASSURANCE VIE','INSURANCE PREMIUM'],
'gifts_donations':['ANIMAL RESCUE','DONATIONS','RELIEF FUND','FUNDRAISING','CHARITÉ','FOODBANK','DON DE CHARITÉ'],
'professional_services':['ACCOUNTANT','BOOKKEEPING','TAX SERVICES','LAW OFFICE','LAWYER','NOTARY','COMPTABLE','SERVICES COMPTABLES','CONSEILS'],
'other':['SELF STORAGE','STORAGE RENTAL','MOVERS','MOVING SERVICE','ENTREPOSAGE','LAUNDRY','DRY CLEANING','DÉMÉNAGEMENT','SHREDDING SERVICE']}

def render(name:str,rng:random.Random) -> str:
    """Public processor/location patterns, independent of model and evaluation rows."""
    city=rng.choice(('MONTRÉAL QC','QUÉBEC QC','TORONTO ON','OTTAWA ON','VANCOUVER BC','SEATTLE WA','BOSTON MA','CALGARY AB'))
    store=rng.randint(10,99999); ref=''.join(rng.choices(string.ascii_uppercase+string.digits,k=8))
    mode=rng.randrange(15)
    if mode==0:s=name
    elif mode==1:s=f'SQ *{name}'
    elif mode==2:s=f'TST*{name}'
    elif mode==3:s=f'PAYPAL *{name}'
    elif mode==4:s=f'SP {name}'
    elif mode==5:s=f'{name} #{store}'
    elif mode==6:s=f'{name} STORE {store} {city}'
    elif mode==7:s=f'{name} {city}'
    elif mode==8:s=f'{name} REF {ref}'
    elif mode==9:s=f'PAYPAL INST XFER {name} WEB ID: {ref}'
    elif mode==10:s=f'{name} {store} {city}'
    elif mode==11:s=f'{name}*{ref}'
    elif mode==12:s=f'INTERAC E-TRANSFER TO {name}'
    elif mode==13:s=f'DOORDASH*{name}'
    else:
        nk=normalize(name)
        s=f'AMZN Mktp {ref}' if nk=='amazon' else f'UBER *TRIP {ref}' if nk=='uber' else f'{name} {city}'
    if rng.random()<.25:
        truncated=s[:rng.randint(22,25)]
        if len(normalize(truncated))>=5:s=truncated
    return s

def fictional(mid:str,split:str) -> str:
    rng=random.Random(seed(mid,split,'stem'))
    return ''.join(rng.choice('BCDFGLMNRSTV')+rng.choice('AEIOU') for _ in range(5))

def main() -> None:
    start=time.monotonic();catalog=json.loads((ROOT/'brands.json').read_text());brands=catalog['brands']
    by=defaultdict(list)
    for b in brands:by[(b['split'],b['category'])].append(b)
    lex=yaml.safe_load((HERE/'merchant_lexicon.yaml').read_text(encoding='utf-8-sig'))
    # Literal F6 guard also matches valid uppercase French circumflex A.
    # Preserve the accent as lowercase â rather than erase it or move the guard.
    cues={c:list(dict.fromkeys(repair(s).replace('Â','â') for s in cc+EXTRA.get(c,[]))) for c,cc in lex['cues'].items()}
    held_keys={normalize(a) for b in brands if b['split']!='train' for a in b['aliases']}
    write(ROOT/'cues.json',cues)
    write(ROOT/'lookup_brands.json',[b for b in brands if b['split']=='train'])
    identities={x['merchant_id']:x for x in lines(OLD/'reports/identity_map.jsonl')}
    counts=Counter();audit=Counter();seen=set();mids={};names={};norms={};samples=defaultdict(list);used_brands=defaultdict(set)
    target=ROOT/'tasks/categorizer';target.mkdir(parents=True,exist_ok=True)
    for split in SPLITS:
        mids[split]=set();names[split]=set();norms[split]=set()
        bs='train' if split=='train' else 'val' if split=='val' else 'f3_test'
        with (OLD/'tasks/categorizer'/f'{split}.jsonl').open('rb') as old,(FULL/'tasks/categorizer'/f'{split}.jsonl').open('rb') as full,(target/f'{split}.jsonl').open('wb') as dst:
            for raw,original in zip_longest(old,full):
                if raw is None or original is None:raise ValueError('source length mismatch')
                r=json.loads(raw);source=json.loads(original)
                if r['id']!=source['id']:raise ValueError('source order mismatch')
                if not r.get('merchant_id'):
                    dst.write(original);audit['nonmerchant_rows_byte_identical']+=1
                    audit['mojibake_'+split]+=bool(MOJIBAKE.search(original.decode('utf-8')))
                    counts[split+':none']+=1;continue
                srcmid=r['merchant_id'];identity=identities[srcmid];tier=identity['name_tier'];cat=r['label']
                rng=random.Random(seed(split,r['id']))
                pool=by[(bs,cat)]
                if tier=='brand' and not pool:tier='cued'
                if tier=='brand':
                    b=pool[rng.randrange(len(pool))];name=rng.choice(b['aliases']);mid=b['brand_id'];base=b['name'];used_brands[split].add(mid)
                else:
                    base=fictional(srcmid,split);mid=f'{split}:{srcmid}'
                    name=base if tier=='opaque' else (rng.choice(cues[cat])+' '+base if rng.random()<.30 else base+' '+rng.choice(cues[cat]))
                # All source keys other than descriptor fields are frozen, including seen flags.
                out=dict(source);out['descriptor']=render(name,rng)
                out['descriptor_variants']=[render(name,rng) for _ in source.get('descriptor_variants',[])]
                if split=='train':
                    if normalize(out['descriptor']) in held_keys:
                        out['descriptor']=base;audit['train_heldout_alias_collisions_prevented']+=1
                    out['descriptor_variants']=[base if normalize(v) in held_keys else v for v in out['descriptor_variants']]
                if split!='train':
                    if normalize(out['descriptor']) in norms['train']:
                        out['descriptor']=base if tier=='brand' else name;audit['nontrain_truncation_collisions_prevented']+=1
                    out['descriptor_variants']=[name if normalize(v) in norms['train'] else v for v in out['descriptor_variants']]
                out.update(name_tier=tier,merchant_id=mid,source_merchant_id=srcmid,canonical_merchant=base,brand_id=mid if tier=='brand' else None,merchant_seen_in_train=False)
                immutable={k:v for k,v in source.items() if k not in ('descriptor','descriptor_variants')}
                audit['label_feature_diffs']+=sum(out[k]!=v for k,v in immutable.items())
                names[split].add(normalize(base));mids[split].add(mid);norms[split].add(normalize(out['descriptor']))
                audit['mojibake_'+split]+=bool(MOJIBAKE.search(json.dumps(out,ensure_ascii=False)))
                encoded=(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n').encode()
                dst.write(encoded);counts[split+':'+tier]+=1
                if len(samples[split+':'+tier])<20:samples[split+':'+tier].append(out)
                if sum(counts[k] for k in counts if k.startswith(split+':'))%200000==0:print('build',split,dict(counts),flush=True)
        print('done',split,flush=True)
    # Separate uniform per-brand heldout rows; F3 test is not read during calibration.
    for bs,filename in (('val','heldout_val.jsonl'),('f3_test','f3_test.jsonl')):
        with (ROOT/filename).open('w',encoding='utf-8') as f:
            for b in brands:
                if b['split']!=bs:continue
                for i in range(12):
                    rng=random.Random(seed(b['brand_id'],i,'holdout-render'))
                    row={'id':f'{bs}:{b["brand_id"]}:{i}','descriptor':render(rng.choice(b['aliases']),rng),'label':b['category'],'amount_sign':'negative','amount_bucket':rng.choice(('10_50','50_200','200_1000')),'account_type':'credit_card','name_tier':'brand','brand_id':b['brand_id']}
                    f.write(json.dumps(row,ensure_ascii=False)+'\n')
    train_ids={b['brand_id'] for b in brands if b['split']=='train'}; heldids={b['brand_id'] for b in brands if b['split']!='train'}
    audit['train_test_merchant_id_overlap']=len(mids['train']&mids['test'])
    audit['train_test_canonical_name_overlap']=len(names['train']&names['test'])
    audit['train_test_normalized_descriptor_overlap']=len(norms['train']&norms['test'])
    audit['heldout_brand_ids_in_train']=len(used_brands['train']&heldids)
    audit['heldout_brand_ids_in_lookup']=len(train_ids&heldids)
    audit['training_brands_exposed']=len(used_brands['train'])
    audit['training_brands_unexposed']=len(train_ids-used_brands['train'])
    write(ROOT/'reports/build_audit.json',{'counts':counts,'integrity':audit,'wall_seconds':time.monotonic()-start,'identity_policy':'brand identity sampled per merchant row for broader public brand exposure (achieved coverage counted); fictional identities split-owned. Original world merchant ids retained separately. Frozen rows are categorizer-only and DO NOT MATCH PDFs. Source flags including descriptor_seen_in_train are unchanged and are not model inputs.'})
    write(ROOT/'reports/author_samples.json',samples)
    write(ROOT/'manifest.json',{'contract':'categorizer-patch2-1','seed':SEED,'input_hashes':{s:sha(FULL/'tasks/categorizer'/f'{s}.jsonl') for s in SPLITS},'catpatch1_hashes':{s:sha(OLD/'tasks/categorizer'/f'{s}.jsonl') for s in SPLITS},'output_hashes':{s:sha(target/f'{s}.jsonl') for s in SPLITS},'brand_split_sha256':sha(ROOT/'brands.json'),'source_manifest_sha256':sha(ROOT/'sources.json'),'code_hashes':{p.name:sha(p) for p in (HERE/'normalize.py',HERE/'lookup.py',HERE/'catpatch2_build.py',HERE/'catpatch2_catalog.py')},'warning':'Categorizer-only: descriptors do not match PDFs; never join with LLM tasks.'})
    print(json.dumps(dict(audit)),flush=True)
    fatal=[k for k,v in audit.items() if v and (k.startswith('mojibake_') and k!='mojibake_ood_test' or k in ('label_feature_diffs','train_test_merchant_id_overlap','train_test_canonical_name_overlap','train_test_normalized_descriptor_overlap','heldout_brand_ids_in_train','heldout_brand_ids_in_lookup'))]
    if fatal:raise ValueError(('integrity failure',fatal))
if __name__=='__main__':main()

