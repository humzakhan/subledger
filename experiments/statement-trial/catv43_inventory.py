"""Read only permitted frozen synthetic source metadata."""
import json
from collections import Counter
from catv42_common import *

t=taxonomy()
print('specific leaves',[k for k in t['l3'] if any(x in k for x in ('jewel','liquor','billiard','arts_and_crafts','planet','stadium','transit','parking','toll'))])
ps=[json.loads(l) for l in (V41/'merchant_parents.jsonl').open()]
print('candidate count',len(ps));print('example',ps[0])
for key in ('popeyes','a w','caesars','planetarium','centre bell','scotiabank arena','arts and crafts'):
    matches=[{k:p[k] for k in ('id','name','l3','chain_id','split','source_category_labels')} for p in ps if key in norm_key(p['name'])]
    print(key,len(matches),matches[:3])
ns=[json.loads(l) for l in (DATA/'synthetic/categorizer-v4.2/nonmerchant_parents.jsonl').open()]
for typ in ('digital_service','transit_service','biller'):
    a=[p for p in ns if p.get(typ)];print(typ,len(a),a[:1])
    print(Counter((p['source']['descriptor'].split(' REF ')[0],p.get('country')) for p in a).most_common(25))
