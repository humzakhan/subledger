from catpatch2_build import ROOT,lines
from normalize import normalize,MOJIBAKE
from smoke_common import write
import json
train={}
for r in lines(ROOT/'tasks/categorizer/train.jsonl'):
    if r.get('merchant_id'):train.setdefault(normalize(r['descriptor']),{k:r[k] for k in ('descriptor','canonical_merchant','label','merchant_id')})
collisions=[];damage=[]
for r in lines(ROOT/'tasks/categorizer/val.jsonl'):
    if r.get('merchant_id'):
        k=normalize(r['descriptor'])
        if k in train and len(collisions)<20:collisions.append({'val':r,'train':train[k],'key':k})
        if MOJIBAKE.search(json.dumps(r,ensure_ascii=False)) and len(damage)<20:damage.append(r)
write(ROOT/'reports/correction_val_diagnostics.json',{'collisions':collisions,'encoding_pattern_rows':damage,'only_train_and_val_inspected':True})
print(json.dumps({'collisions':collisions},ensure_ascii=False,indent=2))
