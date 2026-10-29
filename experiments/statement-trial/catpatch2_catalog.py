"""NSI tag mapping and group-frozen brand splits; executed before model training."""
from __future__ import annotations
import json, random, math
from collections import Counter,defaultdict
from pathlib import Path
from normalize import normalize,repair,MOJIBAKE
ROOT=Path('/mnt/f/projects/finance-models-data/synthetic/v3.1-catpatch2')
SEED=20261027
# Reviewed by implementation agent from tag semantics, before any model diagnostics.
MAP={}
def add(category: str, key: str, values: str) -> None:
    for value in values.split():MAP[f'{key}/{value}']=category
add('dining_coffee','amenity','cafe restaurant fast_food food_court ice_cream bar pub')
add('dining_coffee','shop','bakery pastry coffee tea')
add('groceries','shop','supermarket greengrocer butcher dairy frozen_food health_food deli spices')
add('fuel','amenity','fuel charging_station')
add('shopping_retail','shop','alcohol appliance art baby_goods bag bathroom_furnishing bed beverages bicycle books camera candles cannabis carpet clothes computer confectionery cosmetics craft department_store doityourself electrical electronics fabric fashion_accessories flooring frame furniture games garden_centre gift hardware hifi household_linen houseware interior_decoration jewelry kitchen leather lighting mall music musical_instrument newsagent outdoor paint party perfumery pet photo printer_ink second_hand shoes sports stationery swimming_pool toys variety_store video video_games watches wholesale window_blind wine')
add('health_pharmacy','amenity','pharmacy clinic dentist doctors hospital veterinary')
add('health_pharmacy','healthcare','laboratory counselling physiotherapist sample_collection alternative')
add('health_pharmacy','shop','chemist hearing_aids medical_supply optician')
add('transportation','amenity','bicycle_rental parking motorcycle_rental car_wash')
add('transportation','shop','car_parts car_repair motorcycle_repair truck_repair tyres')
add('travel','tourism','hotel motel hostel caravan_site')
add('travel','amenity','car_rental')
add('travel','shop','travel_agency')
add('personal_care','shop','hairdresser beauty massage')
add('education','amenity','school university college kindergarten childcare language_school music_school prep_school driving_school training')
add('entertainment','amenity','cinema casino')
add('entertainment','leisure','amusement_arcade bowling_alley escape_game fitness_centre sports_centre trampoline_park miniature_golf high_ropes_course indoor_play dance')
add('entertainment','tourism','theme_park')
add('insurance','office','insurance')
add('utilities_telecom','office','telecommunication')
add('utilities_telecom','shop','telecommunication')
add('professional_services','office','consulting engineer lawyer tax_advisor')
add('other','shop','storage_rental laundry dry_cleaning')
add('other','office','moving_company')
# Housing agents sell property; charity shops sell goods. Neither implies rent/donation.
EXTERNAL={'Restaurants':'dining_coffee','Groceries':'groceries','Shopping':'shopping_retail','Entertainment':'entertainment','Utilities':'utilities_telecom','Subscription':'subscriptions_software','Healthcare':'health_pharmacy','Insurance':'insurance','Travel':'travel','Fees':'fees_interest'}
EXCLUDE={'Transportation':'mixed fuel and transportation','Housing':'mixed rent/mortgage and hardware retail','Education':'mixed tuition and book retail','Personal Care':'mixed salon/fitness/cosmetics retail','Transfer':'mixed transfers and credit card payments','Income':'mixed payroll/transfers/interest'}

def main() -> None:
    records=[];drops=Counter(); counts=Counter()
    for p in json.loads((ROOT/'nsi-raw.json').read_text()):
        path=p['path'].removeprefix('brands/').removesuffix('.json')
        for item in p['data']['items']:
            if 'templateSource' in item:drops['template_without_brand']+=1;continue
            loc=item.get('locationSet',{})
            inc=loc.get('include',[]);exc=loc.get('exclude',[])
            eligible=any(isinstance(i,str) and (i in ('001','ca','us') or i.startswith(('ca-','us-'))) for i in inc)
            if not eligible or ('ca' in exc and 'us' in exc):drops['outside_CA_US_global']+=1;continue
            if path not in MAP:drops['unmapped_or_ambiguous_tag:'+path]+=1;continue
            tags=item.get('tags',{});name=repair(tags.get('brand') or tags.get('name') or '')
            if not name or MOJIBAKE.search(name):drops['missing_or_damaged_name']+=1;continue
            aliases={name}
            for k in ('name','name:en','name:fr','brand:en','brand:fr','short_name','official_name','alt_name'):
                if tags.get(k):aliases.update(repair(a) for a in tags[k].split(';'))
            aliases={a for a in aliases if len(normalize(a))>=2 and not MOJIBAKE.search(a)}
            if not aliases:drops['no_usable_normalized_alias']+=1;continue
            records.append({'name':name,'category':MAP[path],'wikidata':tags.get('brand:wikidata'),'tags':tags,'locationSet':loc,'aliases':sorted(aliases),'nsi_id':item.get('id'),'tag_path':path})
    # Union brands connected by Wikidata OR exact normalized alias. Prevent alias leakage.
    parent=list(range(len(records)));owner={}
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,b in enumerate(records):
        keys=['n:'+normalize(a) for a in b['aliases']]+(['q:'+b['wikidata']] if b['wikidata'] else [])
        for k in keys:
            if k in owner:parent[find(i)]=find(owner[k])
            else:owner[k]=i
    groups=defaultdict(list)
    for i,b in enumerate(records):groups[find(i)].append(b)
    brands=[];ambiguous=[]
    for rr in groups.values():
        cats={b['category'] for b in rr}
        if len(cats)!=1:
            drops['multi_category_brand_records']+=len(rr)
            ambiguous.append({'aliases':sorted({a for b in rr for a in b['aliases']}),'categories':sorted(cats)})
            continue
        rr.sort(key=lambda b:(len(b['name']),b['name']))
        b=rr[0]
        brands.append({'name':b['name'],'category':b['category'],'aliases':sorted({a for x in rr for a in x['aliases']}),'records':rr})
    brands.sort(key=lambda b:normalize(b['name']))
    for i,b in enumerate(brands):b['brand_id']=f'nsi-{i:05d}'
    chosen=list(range(len(brands)));random.Random(SEED).shuffle(chosen)
    n=math.ceil(.20*len(brands));held=chosen[:n];val=set(held[:len(held)//2]);test=set(held[len(held)//2:])
    for i,b in enumerate(brands):
        b['split']='val' if i in val else 'f3_test' if i in test else 'train'
        counts[b['split']+':'+b['category']]+=1
    out={'seed':SEED,'holdout_fraction':.20,'brand_grouping':'union by Wikidata or exact normalized aliases; multi-category components dropped','brands':brands,'counts':dict(counts),'drops':dict(drops),'eligible_records':len(records),'total_brands':len(brands),'holdout_brands':len(held)}
    (ROOT/'brands.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'ambiguous_brands.json').write_text(json.dumps(ambiguous,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'mapping.json').write_text(json.dumps({'nsi_tags':MAP,'external':EXTERNAL,'external_excluded':EXCLUDE},indent=2),encoding='utf-8')
    md=['# Category mapping (frozen before training)','', 'Reviewed by implementation agent from OSM tag semantics and the external card, not model errors. NSI is merchant establishment classification, not item classification. Ambiguous connected brand groups abstain by exclusion. Every unlisted tag is dropped and counted in brands.json. No external descriptions used for mapping.','', '| OSM key/value | Taxonomy |','|---|---|']
    md += [f'| {k} | {v} |' for k,v in sorted(MAP.items())]
    md += ['', '| External category | Taxonomy or exclusion |','|---|---|']+[f'| {k} | {v} |' for k,v in (EXTERNAL|EXCLUDE).items()]
    (ROOT/'mapping.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in out.items() if k!='brands'},indent=2),flush=True)
if __name__=='__main__':main()

