"""One bounded VAL-only regularization fix; no final inputs may be read here."""
import json,shutil,time,gc
from catpatch3_setup import ROOT,write,sha
from catpatch3_model import train
from catpatch3_eval import calibrate

start=time.monotonic()
if (ROOT/'reports/fix_round.json').exists():raise ValueError('sole fix round already consumed')
for rel in ['models/categorizer-v3.joblib','reports/train_categorizer-v3.json','reports/validation.json','reports/validation_errors.json']:
    path=ROOT/rel;shutil.copyfile(path,path.with_name('initial-'+path.name))
write(ROOT/'reports/fix_round.json',{'rounds_used':1,'status':'running','basis':'VAL raw .71359 vs .54427 coverage at .92 precision; .122 opaque coverage with .019 precision and solver cap reached','candidate_C':[.01,.001],'max_iter':1000,'selection':'max VAL coverage at precision >=.92; include initial model as a candidate; ties choose lower C','final_inputs_read':False})
candidates=[{'name':'initial-categorizer-v3','report':'initial-validation','C':4.}]
for C,name in [(.01,'candidate-C001'),(.001,'candidate-C0001')]:
    train(C=C,name_override=name);gc.collect()
    calibrate(name,'validation-'+name);gc.collect()
    candidates.append({'name':name,'report':'validation-'+name,'C':C})
for c in candidates:
    v=json.loads((ROOT/'reports'/f"{c['report']}.json").read_text());c['coverage']=v['selection']['coverage'];c['precision']=v['selection']['precision'];c['raw_accuracy']=v['buckets']['all']['raw_accuracy'];c['threshold']=v['threshold']
chosen=max(candidates,key=lambda c:(c['coverage'],-c['C']))
shutil.copyfile(ROOT/'models'/f"{chosen['name']}.joblib",ROOT/'models/categorizer-v3.joblib')
shutil.copyfile(ROOT/'reports'/f"{chosen['report']}.json",ROOT/'reports/validation.json')
if chosen['name'].startswith('initial'):
    shutil.copyfile(ROOT/'reports/initial-train_categorizer-v3.json',ROOT/'reports/train_categorizer-v3.json')
else:shutil.copyfile(ROOT/'reports'/f"train_{chosen['name']}.json",ROOT/'reports/train_categorizer-v3.json')
write(ROOT/'reports/fix_round.json',{'rounds_used':1,'status':'complete','basis':'only initial VAL diagnostics: confident opaque errors and low answered coverage; no probe/F3/F4 inference','candidates':candidates,'selected':chosen,'selection':'maximum VAL coverage subject to precision >=.92, ties lower C','max_iter':1000,'final_inputs_read':False,'wall_seconds':time.monotonic()-start,'model_sha256':sha(ROOT/'models/categorizer-v3.joblib')})
print('FIX ROUND COMPLETE',chosen,flush=True)
