"""Complete remote-billing parents before any renderer/index/baseline reads v4.1."""
from catv41_common import *
from catv41_prepare import digital_parents
from collections import Counter,defaultdict

def main():
    if (OUT/'data').exists():raise RuntimeError('cannot amend rendered data')
    frozen=json.loads((OUT/'frozen_splits.json').read_text())
    p=OUT/'nonmerchant_parents.jsonl';rows=[json.loads(line) for line in p.open()]
    if not (OUT/'reports/event_allocation.json').exists():
        weights={r['l3']:float(r['frequency_weight']) for r in csv.DictReader((OUT/'contracts/l3_weights.csv').open())}
        amount_contract=json.loads((OUT/'contracts/amount_ranges.json').read_text())
        for r in csv.DictReader((OUT/'contracts/l3_weights.csv').open()):
            if r['eligible_merchant']!='True':continue
            ca=Decimal(r['ca_ticket_assumption']);us=Decimal(r['us_ticket_assumption'])
            low=(min(ca,us)*Decimal('0.3')).quantize(Decimal('.01'))
            high=(max(ca,us)*Decimal('1.7')).quantize(Decimal('.01'))
            if r['l3']=='ev_charging_station':low,high=Decimal('5.00'),Decimal('45.00')
            amount_contract[r['l3']].update(min=str(low),max=str(high),
              distribution='uniform_integer_cents_authored_around_ticket_proxy',
              rationale='0.3x lower regional ticket to 1.7x higher ticket; EV override; fictional, not an observed price distribution')
        write(OUT/'contracts/amount_ranges.json',amount_contract)
        write(OUT/'contracts/context_priors.json',{'merchant_account_weights':{'credit_card':70,'chequing':29,'savings':1},
          'merchant_client_weights':{'personal':85,'self_employed':12,'rental':3},
          'origin':'authored fictional context priors; not survey estimates; ordinary merchant events do not use LOC accounts'})
        pc=processors()
        direct=['superstore','warehouse_club_store','department_store','gas_station','fueling_station']
        for l2,rule in pc.items():
            rule['chain_allowed']=['','Uber Eats *','DOORDASH*'] if l2 in ('food_and_drink.restaurants','food_and_drink.coffee_and_beverages') else ['']
            rule['direct_only_l3']=direct
            rule['chain_rationale']='Recognized chains use direct descriptors; food chains may use delivery aggregators. Large stores/fuel use direct descriptors regardless of chain evidence.'
        write(OUT/'contracts/processor_plausibility.json',pc)
        write_csv(OUT/'contracts/processor_plausibility.csv',[{'l2':k,'allowed':'|'.join(v['allowed']),
          'chain_allowed':'|'.join(v['chain_allowed']),'direct_only_l3':'|'.join(v['direct_only_l3']),
          'l3_allowed':json.dumps(v.get('l3_allowed',{}),sort_keys=True),
          'rationale':v['reason']+'; '+v['chain_rationale']} for k,v in pc.items()])
        mp=OUT/'merchant_parents.jsonl';places=[json.loads(line) for line in mp.open()]
        before_merchants=sha(mp);before_non=sha(p);chains=Counter();by=defaultdict(list)
        targets={'train':100000,'val':15000,'test_unseen_city':15000,'test_unseen_chain':5000,'not_in_db_control':10000,'test_fr_qc':5000}
        for place in places:
            place['event_count']=10
            if place['chain_id']:chains[place['chain_id']]+=10
            geo='QC' if place['country']=='CA' and place['region']=='QC' else 'CA' if place['country']=='CA' else 'US'
            by[place['split'],geo,place['l3']].append(place)
        shortages={};allocated={}
        for key,pool in sorted(by.items()):
            split,geo,leaf=key
            n=targets[split] if split=='test_fr_qc' else targets[split]*{'QC':.2,'CA':.3,'US':.5}[geo]
            desired=max(200 if split=='train' else 20,round(n*10*weights[leaf]))
            remaining=max(0,desired-len(pool)*10)
            while remaining:
                progressed=False
                for place in pool:
                    cid=place['chain_id']
                    if place['event_count']>=1000 or cid and chains[cid]>=2000:continue
                    place['event_count']+=1;remaining-=1;progressed=True
                    if cid:chains[cid]+=1
                    if not remaining:break
                if not progressed:break
            actual=sum(x['event_count'] for x in pool)
            allocated['|'.join(key)]={'target':desired,'actual':actual,'source_places':len(pool)}
            if remaining:shortages['|'.join(key)]=remaining
        with mp.open('wb') as f:
            for place in places:f.write(encode(place))
        physical_events=sum(x['event_count'] for x in places)
        rows=[r for r in rows if not r.get('digital_service') and not r.get('transit_service')]
        if (OUT/'contracts/val_fix_applied.json').exists():
            from catv41_transit import transit_parents
            direct_share=sum(weights.get(k,0) for k in ('streaming_subscription','software_subscription','cloud_hosting','digital_content'))
            transit_share=weights['public_transit_facility_or_service']
            physical_transit=sum(x['event_count'] for x in places if x['l3']=='public_transit_facility_or_service')
            total_events=max(physical_events/(1-direct_share),(physical_events-physical_transit)/(1-direct_share-transit_share))
            rows+=digital_parents(physical_events//10,weights,round(total_events))
            rows+=transit_parents(max(0,round(total_events*transit_share)-physical_transit))
        else:rows+=digital_parents(physical_events//10,weights)
        rows.sort(key=lambda r:(SPLITS.index(r['split']),r['source']['id']))
        with p.open('wb') as f:
            for r in rows:f.write(encode(r))
        write(OUT/'reports/pre_render_parent_completion.json',{'initial_nonmerchant_sha256':before_non,
          'initial_merchant_sha256':before_merchants,'final_merchant_sha256':sha(mp),
          'final_nonmerchant_sha256':sha(p),'reason':'explicit remote-billing parents completed before any render or model score',
          'initial_frozen_manifest_sha256':sha(OUT/'frozen_splits.json')})
        write(OUT/'reports/event_allocation.json',{'policy':'Source-availability-only frequency resampling before first descriptor generation; ten visible descriptor profiles, <=1000 events/place and <=2000 events/chain. Repeated descriptors are not independent merchant examples.',
          'physical_events':physical_events,'unique_source_places':len(places),'max_events_per_place':max(x['event_count'] for x in places),
          'max_events_per_chain':max(chains.values(),default=0),'strata':allocated,'remaining_shortfall_rows':shortages})
        impacts=list(csv.DictReader((OUT/'reports/floor_effect.csv').open()))
        train=Counter()
        for place in places:
            if place['split']=='train':train[place['l3']]+=place['event_count']
        for item in impacts:item['actual_train_rows']=train[item['l3']]
        write_csv(OUT/'reports/floor_effect.csv',impacts)
        frozen['parents']['merchant_parents']=sha(mp)
        frozen['parents']['nonmerchant_parents']=sha(p)
        frozen['nonmerchant_parent_counts']=dict(Counter(r['split'] for r in rows))
        frozen['contracts_sha256']={p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()}
        write(OUT/'frozen_splits.json',frozen)
    print('FINAL PARENTS',frozen['merchant_parent_counts'],frozen['nonmerchant_parent_counts'],flush=True)

if __name__=='__main__':main()
