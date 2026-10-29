"""Public fare products frozen before first render; no fictitious per-ride $20."""
from catv44_common import *
from catv44_rules import source_veto
from collections import Counter

FARES={
 'STM':('3.75','SINGLE RIDE ALL MODES A','https://www.artm.quebec/en/fare-schedule/'),
 'TTC':('3.30','SINGLE RIDE ADULT','https://www.ttc.ca/en/Fares-and-passes'),
 'PRESTO':('10.00','WEEKEND DAY PASS PURCHASE','https://www.gotransit.com/en/plan-your-trip/buy-e-tickets-and-passes'),
 'GO':('10.00','WEEKEND DAY PASS PURCHASE','https://www.gotransit.com/en/plan-your-trip/buy-e-tickets-and-passes'),
 'COMPASS':('3.50','SINGLE RIDE ONE ZONE CONTACTLESS','https://www.translink.ca/faresavers'),
 'TRANSLINK':('3.50','SINGLE RIDE ONE ZONE CONTACTLESS','https://www.translink.ca/faresavers'),
 'RTC':('3.85','SINGLE RIDE TICKET','https://www.rtcquebec.ca/en/rates-and-purchase/rates-and-passes/fare-schedule'),
 'CTA':('20.00','SEVEN DAY PASS PURCHASE','https://www.transitchicago.com/fares/'),
 'VENTRA':('20.00','SEVEN DAY PASS PURCHASE','https://www.transitchicago.com/fares/'),
 'MTA':('20.00','OMNY STORED VALUE LOAD','https://omny.info/omny-card'),
 'CLIPPER':('20.00','STORED VALUE LOAD','https://www.clippercard.com/adding-value.html'),
 'BART':('20.00','CLIPPER STORED VALUE LOAD','https://www.clippercard.com/adding-value.html'),
 'WMATA':('2.25','SINGLE RIDE LOCAL BUS','https://www.wmata.com/pay/smart-trip.html'),
}

def main() -> None:
    if (OUT/'reports/build.json').exists() or (OUT/'data').exists():raise ValueError('fare policies must precede rendering')
    initial=json.loads((OUT/'frozen_splits.json').read_text());write(OUT/'reports/initial_source_freeze.json',initial)
    tax=taxonomy();chainmap=json.loads((OUT/'contracts/chain_map.json').read_text());drops=Counter();parents=[]
    for p in map(json.loads,(OUT/'merchant_parents.jsonl').open()):
        reason=source_veto(p,tax,chainmap['alias_groups'])
        if reason:drops[reason]+=1
        else:parents.append(p)
    non=[];fare_counts=Counter()
    for p in map(json.loads,(OUT/'nonmerchant_parents.jsonl').open()):
        if p.get('transit_service') and p['l3']=='public_transit_facility_or_service':
            text=p.get('transport_name',p['source']['descriptor']).upper()
            # Exact complete operator tokens; no substring RTC inside other words.
            token=next((k for k in FARES if re.search(r'\b'+k+r'\b',text)),None)
            if not token:drops['unverified_fare_product']+=1;continue
            amount,product,url=FARES[token]
            base=re.sub(r'\s+(?:PASS PURCHASE|ACHAT PASSE)$','',p['source']['descriptor'])
            base=re.sub(r'\s+REF\s+\d+$','',base)
            p.update(original_fare_v43=p['fare_amount'],fare_amount=amount,fare_product=product,
              fare_source_v44=url,transport_amounts=[amount] if p.get('transport_provider') else p.get('transport_amounts',[]))
            # A legacy MTA NYCT paygo recipe is now explicitly an OMNY reload.
            if token=='MTA':base=base.replace('NYCT PAYGO','OMNY')
            p['source']['descriptor']=base+' '+product+' REF '+str(10000000+number(p['source']['id'])%90000000)
            if p.get('transport_provider'):p['transport_source']=url
            fare_counts[token+'|'+product]+=1
        non.append(p)
    for name,rows in [('merchant',parents),('nonmerchant',non)]:
        with (OUT/(name+'_parents.jsonl')).open('wb') as f:
            for p in rows:f.write(encode(p))
    selection=json.loads((OUT/'reports/selection.json').read_text())
    for k,n in drops.items():
        selection['dropped'][k]=selection['dropped'].get(k,0)+n
        selection['veto_rules'].setdefault(k,{'dropped_parents':0,'relabelled_parents':0,'cleaned_parents':0})['dropped_parents']+=n
    accepted=Counter(p['l3'] for p in parents);accepted.update(p['l3'] for p in non if p.get('biller') or p.get('digital_service') or p.get('transit_service'))
    selection['accepted_source_l3']=dict(accepted);write(OUT/'reports/selection.json',selection)
    write(OUT/'contracts/fare_products_v44.json',{'version':'catv44-fare-1','retrieved':'2026-10-28','entries':FARES,
      'snapshot_date':'2026-10-28','policy':'single fare, explicitly named pass purchase, or explicitly named stored-value reload. $20 reload is authored credit amount, not a fare or pass price. No unsupported county/facility ticket. Unverified operator products omitted.',
      'lrta_exclusion':{'url':'https://lrta.com/category/news/','reason':'fare-free through July 1 2027; no paid ticket generated'},'row_counts':dict(fare_counts)})
    sources=json.loads((OUT/'sources.json').read_text());sources['v44_public_urls']=sorted(set([x[2] for x in FARES.values()]+sources['v44_public_urls']));sources['v44_public_urls'].remove('https://lrta.com/fares/')
    write(OUT/'sources.json',sources)
    initial.pop('reuse_rendered_shards',None);initial.update(parents={n:sha(OUT/(n+'.jsonl')) for n in ('merchant_parents','nonmerchant_parents')},source_l3_place_counts=dict(accepted),contracts_sha256={p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()},code_sha256={p.name:sha(p) for p in HERE.glob('catv44*.py')})
    write(OUT/'frozen_splits.json',initial)
    print('FARE FREEZE',dict(fare_counts),'excluded',dict(drops),flush=True)

if __name__=='__main__':main()
