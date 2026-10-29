"""Read emitted rows for R11-R18; audit coverage includes all pre-render identities."""
from catv46_common import *
from catv46_rules import nonconsumer,artifact,valid_leaves
from catv46_regions import allowed
from catv46_llm import valid,subsequence
from collections import Counter,defaultdict

def main() -> None:
    tax=taxonomy();leaves=valid_leaves(tax);parents={p['id']:p for p in map(json.loads,(OUT/'merchant_parents.jsonl').open(buffering=1048576))}
    regions=json.loads((OUT/'contracts/brand_regions.json').read_text())['entries']
    fares=json.loads((OUT/'contracts/fare_products_v45.json').read_text())
    identities=json.loads((OUT/'audit/identities.json').read_text());model=json.loads((OUT/'audit/model.json').read_text());audit_n=0;invalid=Counter();verdicts=Counter();records={}
    for key,d in identities.items():
        p=OUT/'audit/cache'/(key+'.json')
        if not p.exists():p=DATA/'synthetic/categorizer-v4.5/audit/cache'/(key+'.json')
        if not p.exists():invalid['missing']+=1;continue
        r=json.loads(p.read_text());v=r['verdict']
        if r['identity']!=key or r['input']!=d or not valid(v,d) or r['model_sha256']!=model['sha256'] or r['prompt_version']!=model['prompt_version']:invalid['schema_or_provenance']+=1;continue
        records[key]=r;audit_n+=1;verdicts['l3:'+v['l3']]+=1;verdicts['consumer_payable:'+str(v['consumer_payable'])]+=1;verdicts['typical_ticket:'+v['typical_ticket']]+=1
        outcome='drop' if not v['consumer_payable'] or v['l3']=='DROP' else 'sibling_relabel' if v['l3']!=d['proposed_l3'] else 'keep_proposal'
        verdicts['decision:'+outcome]+=1
        if v['clean_name'] is None:verdicts['name:null']+=1
        elif '|' in v['clean_name']:verdicts['name:unsafe_delimiter_rejected']+=1
        elif subsequence(v['clean_name'],d['original_name']):verdicts['name:valid_token_subsequence']+=1
        else:verdicts['name:rejected_invention']+=1
    bad=Counter();total=Counter();place=defaultdict(Counter);chain=defaultdict(Counter);repeat=defaultdict(Counter);physical_chains=set();ticket=Counter();floor=Counter()
    for path in sorted((OUT/'data').glob('*/*.jsonl')):
        for line in path.open(buffering=1048576):
            r=json.loads(line);s=r['split'];total[s]+=1
            if r['l3'] not in leaves:bad['nonleaf']+=1
            if r.get('chain_id'):chain[s][r['chain_id']]+=1
            repeat_key=r.get('repetition_group') or ('chain:'+r['chain_id'] if r.get('chain_id') else None)
            if repeat_key:repeat[s][repeat_key]+=1
            if r.get('fare_product'):
                token=r.get('fare_operator');point=fares['entries'].get(token);geo=fares['regions'].get(token)
                if (not point or not geo or r['amount']!=point[0] or r['fare_product']!=point[1] or r.get('fare_source_url')!=point[2]
                    or r['country']!=geo[0] or r['region']!=geo[1] or r['currency']!=('CAD' if geo[0]=='CA' else 'USD') or r['date']!='2026-10-28'):
                    bad['fare_product_or_region']+=1
            merchant=r['place_id'] is not None or r.get('biller') or r.get('digital_service') or r.get('transit_service')
            if merchant:
                if nonconsumer(r.get('merchant_name') or ''):bad['nonconsumer']+=1
                if artifact(r.get('merchant_name') or '') or artifact(r['descriptor']):bad['listing']+=1
                rec=records.get(r.get('audit_identity'))
                if rec is None:bad['emitted_missing_audit']+=1
                else:
                    d=rec['input'];v=rec['verdict']
                    if r['l3'] not in d['allowed_siblings'] or tax['l3'][r['l3']]['l2']!=d['l2']:bad['sibling_contract']+=1
                    if not v['consumer_payable'] or v['l3']!=r['l3']:bad['verdict_not_applied']+=1
            if r['place_id'] is None:continue
            place[s][r['place_id']]+=1;p=parents[r['place_id']]
            if s=='test_unseen_chain' and r.get('chain_id'):physical_chains.add(r['chain_id'])
            if p.get('chain_id'):
                spec=regions.get(p.get('brand_region_id'))
                if not spec or not allowed(spec,p):bad['brand_region']+=1
            if not Decimal(r['ticket_min'])<=Decimal(r['amount'])<=Decimal(r['ticket_max']):bad['ticket_range']+=1
            if Decimal(r['ticket_min'])==Decimal(r['ticket_max']):floor['collapsed_interval_rows']+=1
            if r.get('delivery_minimum') and Decimal(r['amount'])==Decimal(r['delivery_minimum']):floor['delivery_at_floor_rows']+=1
            ticket[r['ticket_tier']]+=1
    repetition={s:{'rows':total[s],'max_place_rows':max(place[s].values(),default=0),'max_place_share':max(place[s].values(),default=0)/total[s],
      'max_chain_rows':max(chain[s].values(),default=0),'max_chain_share':max(chain[s].values(),default=0)/total[s],
      'max_payee_group_rows':max(repeat[s].values(),default=0),'max_payee_group_share':max(repeat[s].values(),default=0)/total[s]} for s in SPLITS[1:]}
    n=total['test_unseen_chain'];held={'chains':len(physical_chains),'max_chain_share':max(chain['test_unseen_chain'].values(),default=0)/n,'rows':n}
    def gate(ok,value):return {'pass':bool(ok),'status':'PASS' if ok else 'FAIL','value':value}
    gates={'R11':gate(not bad['nonconsumer'],bad['nonconsumer']),
      'R12':gate(not bad['listing'],bad['listing']),'R13':gate(not bad['brand_region'] and not bad['fare_product_or_region'],{'brand_region_errors':bad['brand_region'],'fare_product_or_region_errors':bad['fare_product_or_region']}),
      'R14':gate(not bad['sibling_contract'] and not bad['verdict_not_applied'],{'sibling_errors':bad['sibling_contract'],'verdict_errors':bad['verdict_not_applied']}),
      'R15':gate(held['chains']>=40 and held['max_chain_share']<=.05,held),
      'R16':gate(audit_n==len(identities) and not invalid and not bad['emitted_missing_audit'],{'expected':len(identities),'valid_audited':audit_n,'invalid':dict(invalid),'emitted_missing_audit':bad['emitted_missing_audit'],'exemptions':[]}),
      'R17':gate(not bad['nonleaf'],bad['nonleaf']),
      'R18':gate(all(v['max_place_share']<=.01 and v['max_chain_share']<=.03 and v['max_payee_group_share']<=.03 for v in repetition.values()),repetition)}
    write(OUT/'reports/v45_new_gates.json',{'gates':gates,'violations':dict(bad),'audit_verdict_counts':dict(verdicts),'ticket_tier_rows':dict(ticket),'ticket_floor_effects':dict(floor)})
    print('NEW GATES',{k:v['status'] for k,v in gates.items()},'violations',dict(bad),flush=True)

if __name__=='__main__':main()
