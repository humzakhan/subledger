"""Sourced bounded cloud provider, preserving inherited evaluation identities."""
from collections import Counter
from catv43_common import norm_key

def supplement(parents: list[dict],non: list[dict],chainmap: dict) -> dict:
    if any(p.get('digital_service') and p['l3']=='cloud_hosting' and p['split']=='train' for p in non):
        return {'added':0,'reason':'existing train cloud provider retained'}
    aliases=['Linode','Akamai','Akamai Linode']
    groups={chainmap['alias_groups'].get(norm_key(a),norm_key(a)) for a in aliases}
    observed=set()
    for p in parents:
        if p.get('chain_id') in groups or p['norm_key'] in groups or p['business_group'] in groups:observed.add(p['split'])
    for p in non:
        if p.get('direct_group') in groups or p.get('direct_normalized_provider') in groups:observed.add(p['split'])
    if observed:raise ValueError('cloud supplement is not a free identity; do not move inherited owners')
    group='linode';url='https://www.akamai.com/cloud/pricing/cpu'
    for i in range(2000):
        hh=f'digital43-linode-{i:05d}'
        source={'id':hh+'-t0','descriptor':'RECURRING PAYMENT AKAMAI LINODE','amount_sign':'negative',
          'amount_bucket':'1_10','account_type':'credit_card','label':'digital_services','flags':{}}
        non.append({'source':source,'l3':'cloud_hosting','household':hh,'split':'train','country':'US','region':'OR','language':'en',
          'source_file':'authored_sourced_subscription_provider_v43','digital_service':True,'price_currency':'USD',
          'direct_group':group,'direct_normalized_provider':'linode'})
    return {'added':2000,'provider':'Akamai Linode','group':group,'split':'train','currency':'USD',
      'url':url,'retrieved':'2026-10-28','plan':'Nanode 1GB full month, no extras','base':'5.00','cap':2000,
      'assignment':'free-provider train-coverage stratification before augmentation; original DigitalOcean evaluation owner and all physical owners unchanged',
      'reason':'one-L3 Amazon policy omits AWS; inherited DigitalOcean only has evaluation rows'}
