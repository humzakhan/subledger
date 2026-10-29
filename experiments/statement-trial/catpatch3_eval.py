"""Validation-only calibration then one frozen aggregate patch3 evaluation."""
from __future__ import annotations
import argparse,json,csv,time,resource
from collections import Counter
import joblib,numpy as np
from catpatch3_setup import ROOT,OLD,HERE,write,sha
from catpatch3_normalize import alias_keys,normalize
from catpatch3_lookup import Lookup
from catpatch3_model import Encoder,infer
from catpatch2_frozen_lookup import Lookup as BaselineLookup
from catpatch2_build import lines
import catpatch2_eval as prior

PROBE=prior.PROBE
def lookup() -> Lookup:
    ex=json.loads((ROOT/'holdout_exclusions.json').read_text())
    return Lookup(json.loads((ROOT/'lookup_brands.json').read_text()),json.loads((ROOT/'ambiguous_brands.json').read_text()),set(ex['alias_keys'])|set(ex['ambiguity_keys']))

def predict(bundle: dict,data: list[dict],lk: Lookup|None,encoder: Encoder) -> dict:
    pred=[];conf=[];mp=[];mc=[];hits=[];methods=[]
    encoder.ensure([normalize(r['descriptor']) for r in data])
    for offset in range(0,len(data),4096):
        batch=data[offset:offset+4096];probs,classes=infer(bundle,batch,encoder);idx=probs.argmax(1)
        for r,i,pr in zip(batch,idx,probs):
            h=lk.match(r['descriptor']) if lk else None;hit=h is not None and h.category is not None
            p=classes[i];c=float(pr[i]);mp.append(p);mc.append(c)
            pred.append(h.category if hit else p);conf.append(2. if hit else c);hits.append(hit);methods.append(h.method if h else 'model-only')
    return {k:np.array(v) for k,v in {'pred':pred,'conf':conf,'model_pred':mp,'model_conf':mc,'hit':hits,'method':methods}.items()}

def threshold(p: dict,y: np.ndarray) -> tuple[float,dict]:
    # Exact order statistics, not a confidence grid; max coverage satisfying .92.
    order=np.argsort(-p['conf'],kind='stable');scores=p['conf'][order]
    cumulative=np.cumsum(p['pred'][order]==y[order]);n=np.arange(1,len(order)+1)
    ends=np.r_[scores[:-1]!=scores[1:],True];eligible=np.flatnonzero(ends & (cumulative/n>=.92))
    if not len(eligible):return 2.000001,{'feasible':False,'coverage':0.,'precision':None}
    i=eligible[-1];return float(scores[i]),{'feasible':True,'coverage':float(n[i]/len(y)),'precision':float(cumulative[i]/n[i])}

def calibrate(model_name: str='categorizer-v3',report_name: str='validation') -> None:
    start=time.monotonic();bundle=joblib.load(ROOT/'models'/f'{model_name}.joblib');enc=Encoder();lk=lookup()
    data=list(lines(ROOT/'tasks/categorizer/val.jsonl'))+list(lines(ROOT/'heldout_val.jsonl'))
    heldids={b['brand_id'] for b in json.loads((ROOT/'brands.json').read_text())['brands'] if b['split']=='val'}
    opaque=np.array([r.get('name_tier')=='opaque' for r in data]);held=np.array([r.get('brand_id') in heldids for r in data])
    if not opaque.any() or not held.any():raise ValueError('VAL lacks opaque/heldout brand rows')
    p=predict(bundle,data,lk,enc);y=np.array([r['label'] for r in data]);t,selection=threshold(p,y)
    result={'threshold':t,'selection':selection,'rule':'exact max VAL coverage at precision >=.92, accepting lookup independently via score 2; no extra test constraints','model_sha256':sha(ROOT/'models'/f'{model_name}.joblib'),'lookup_sha256':sha(ROOT/'lookup_brands.json'),'validation_only':True,'n':len(data),'buckets':{},'wall_seconds':time.monotonic()-start}
    for name,mask in [('all',None),('opaque',opaque),('heldout_brand',held),('nonmerchant',np.array([not r.get('name_tier') for r in data])),('cued',np.array([r.get('name_tier')=='cued' for r in data]))]:
        result['buckets'][name]=prior.score(data,p,t,mask)
    write(ROOT/'reports'/f'{report_name}.json',result)
    # This is the only diagnostic file permitted for a possible fix round.
    write(ROOT/'reports'/f'{report_name}_errors.json',{name:prior.error_rows(data,p,t,mask) for name,mask in [('opaque',opaque),('heldout_brand',held),('nonmerchant',np.array([not r.get('name_tier') for r in data])),('cued',np.array([r.get('name_tier')=='cued' for r in data]))]})
    print(json.dumps(result,indent=2),flush=True)

def audit() -> dict:
    # Frozen original aliases/IDs for source invariance and original split audit.
    oldroot=prior.ROOT;prior.ROOT=ROOT
    # integrity() also checks new aliases; report those raw-export overlaps
    # separately from the effective fitted training population below.
    result=prior.integrity();prior.ROOT=oldroot
    ex=json.loads((ROOT/'holdout_exclusions.json').read_text());blocked=set(ex['alias_keys']);ids=set(ex['brand_ids']);qids=set(ex['qids'])
    lookupbrands=json.loads((ROOT/'lookup_brands.json').read_text())
    result['lookup_holdout_qid_overlap']=len({q for b in lookupbrands for q in b['qids']}&qids)
    result['lookup_holdout_extended_alias_overlap']=len({k for b in lookupbrands for a in b['aliases'] for k in alias_keys(a)}&blocked)
    records=json.loads((ROOT/'cache/train-records.json').read_text())
    selection=json.loads((ROOT/'cache/training-selection.json').read_text())
    if selection['input_sha256']!=sha(ROOT/'cache/train-records.json') or selection['exclusions_sha256']!=sha(ROOT/'holdout_exclusions.json'):raise ValueError('training selection inputs changed')
    bundle=joblib.load(ROOT/'models/categorizer-v3.joblib')
    if bundle['selection_sha256']!=sha(ROOT/'cache/training-selection.json'):raise ValueError('fitted selection changed')
    selected=[records['rows'][i] for i in selection['record_indices']]
    result['effective_train_heldout_brand_overlap']=sum(r[6] in ids for r in selected)
    result['effective_train_heldout_alias_overlap']=sum(bool(alias_keys(r[0])&blocked) for r in selected)
    result['effective_train_records']=len(selected)
    result['raw_export_heldout_alias_overlap']=result.pop('heldout_alias_keys_in_train_descriptors')
    result['training_selection_policy']='All copied rows are preserved for invariance. Transitive QID/alias-connected holdout rows are excluded from the effective fit by catpatch3_model.train.'
    result['audit_artifact_hashes']={n:sha(ROOT/n) for n in ('brands.json','lookup_brands.json','holdout_exclusions.json','cache/train-records.json','cache/training-selection.json','models/categorizer-v3.joblib')}
    return result

def cost(enc: Encoder,bundle: dict,lk: Lookup) -> dict:
    # Public VAL descriptors only, encoder cache bypassed; no network calls.
    rows=list(lines(ROOT/'tasks/categorizer/val.jsonl'))[:512]
    texts=[normalize(r['descriptor']) for r in rows]
    enc.model.to('cpu');enc.device='cpu';enc.encode_raw(texts[:8],batch_size=8)
    start=time.monotonic();vec=enc.encode_raw(texts,batch_size=32);batch_ms=(time.monotonic()-start)*1000/len(texts)
    start=time.monotonic()
    for s in texts[:32]:enc.encode_raw([s],batch_size=1)
    single_ms=(time.monotonic()-start)*1000/32
    from catpatch3_model import context,THREADS
    from threadpoolctl import threadpool_limits
    start=time.monotonic()
    for _ in range(10):
        c=bundle['context_vectorizer'].transform([context(r) for r in rows]);x=np.concatenate([vec*10.,c],axis=1)
        with threadpool_limits(THREADS):bundle['model'].predict_proba(x)
        for r in rows:lk.match(r['descriptor'])
    head_ms=(time.monotonic()-start)*1000/(10*len(rows))
    modeldir=ROOT/'models/multilingual-e5-small'
    return {'cpu_threads':THREADS,'rows':512,'encoder_batch32_ms_per_row':batch_ms,'encoder_single_row_ms':single_ms,'head_context_lookup_ms_per_row':head_ms,'batch_pipeline_ms_per_row':batch_ms+head_ms,'single_pipeline_estimated_ms_per_row':single_ms+head_ms,'timing_policy':'warm CPU, no descriptor cache, encoder includes tokenization; head+lookup averaged over 10 passes','encoder_weights_bytes':(modeldir/'model.safetensors').stat().st_size,'encoder_snapshot_bytes':sum(p.stat().st_size for p in modeldir.iterdir()),'logistic_model_bytes':(ROOT/'models/categorizer-v3.joblib').stat().st_size,'offline':True}

def main() -> None:
    pa=argparse.ArgumentParser();pa.add_argument('--calibrate',action='store_true');pa.add_argument('--audit',action='store_true');a=pa.parse_args()
    if a.calibrate:calibrate();return
    if a.audit:
        result=audit();write(ROOT/'reports/pretrain_integrity.json',result);print(json.dumps(result,indent=2));return
    if (ROOT/'reports/eval.json').exists():raise ValueError('final evaluation already performed; no repeat/tuning')
    start=time.monotonic();val=json.loads((ROOT/'reports/validation.json').read_text());t=val['threshold']
    if sha(ROOT/'models/categorizer-v3.joblib')!=val['model_sha256'] or sha(ROOT/'lookup_brands.json')!=val['lookup_sha256']:raise ValueError('calibration inputs changed')
    # Freeze final artifacts before any test/probe/F4 reads.
    codefiles=list(HERE.glob('catpatch3_*.py'))+[HERE/n for n in ('catpatch2_frozen_normalize.py','catpatch2_frozen_lookup.py','normalize.py','catpatch2_eval.py','catpatch2_build.py')]
    frozen={'threshold':t,'code':{p.name:sha(p) for p in codefiles},'encoder':json.loads((ROOT/'sources/embedding.json').read_text()),'models':{p.name:sha(p) for p in (ROOT/'models').glob('*.joblib')},'inputs':{n:sha(ROOT/n) for n in ('lookup_brands.json','brands.json','holdout_exclusions.json','f3_test.jsonl','heldout_val.jsonl','mapping.json','manifest.json','sources.json','sources/transactions-synthetic.csv','cache/training-selection.json')},'row_hashes':{s:sha(ROOT/'tasks/categorizer'/f'{s}.jsonl') for s in ('train','val','test','ood_test')}}
    write(ROOT/'reports/frozen_evaluation.json',frozen)
    if (ROOT/'reports/pretrain_integrity.json').exists():
        integrity=json.loads((ROOT/'reports/pretrain_integrity.json').read_text())
        if any(sha(ROOT/n)!=h for n,h in integrity['audit_artifact_hashes'].items()):raise ValueError('integrity audited artifacts changed')
        if integrity['output_hashes']!=frozen['row_hashes'] or any(sha(prior.FULL/'tasks/categorizer'/f'{s}.jsonl')!=h for s,h in integrity['source_hashes'].items()):raise ValueError('integrity audited row files changed')
    else:integrity=audit()
    integrity_keys=('label_feature_differences','nonmerchant_byte_differences','train_test_merchant_id_overlap','train_test_canonical_name_overlap','train_test_normalized_descriptor_overlap','heldout_brand_ids_in_train','heldout_brand_ids_in_lookup','heldout_alias_keys_in_lookup','lookup_holdout_qid_overlap','lookup_holdout_extended_alias_overlap','effective_train_heldout_brand_overlap','effective_train_heldout_alias_overlap')
    if any(integrity[k] for k in integrity_keys) or any(integrity['mojibake_rows'][s] for s in ('train','val','test')):raise ValueError('integrity gate failed before headline inference')
    bundle=joblib.load(ROOT/'models/categorizer-v3.joblib');enc=Encoder();lk=lookup();gates={}
    report={'contract':'catpatch3-eval-1','threshold':t,'validation':val,'frozen':frozen,'caveats':['Probe viewed twice; not untouched','No F4 errors inspected','F3 excluded from downstream train/lookup, pretrained encoder corpus unknown','External synthetic data is not real bank performance']}
    if sha(PROBE)!=prior.PROBE_SHA:raise ValueError('probe changed')
    probe=list(lines(PROBE));p=predict(bundle,probe,lk,enc)
    brand=np.array([r['probe_kind']=='brand' for r in probe]);cued=np.array([r['probe_kind']=='cued' for r in probe])
    oldlk=BaselineLookup(json.loads((OLD/'lookup_brands.json').read_text()),json.loads((OLD/'ambiguous_brands.json').read_text()))
    oldmiss=brand&np.array([oldlk.match(r['descriptor']).category is None for r in probe])
    report['F1']={name:prior.score(probe,p,t,mask) for name,mask in [('all',brand),('lookup_hits',brand&p['hit']),('lookup_misses',brand&~p['hit']),('fixed_catpatch2_miss_cohort',oldmiss)]}
    report['F1']['model_only_all']=prior.score(probe,p,t,brand,model_only=True)
    report['F2']=prior.score(probe,p,t,cued)
    f=report['F1']['all'];gates['F1']=f['coverage']>=.85 and (f['precision'] or 0)>=.92
    f=report['F2'];gates['F2']=f['accuracy']>=.75 and (f['precision'] or 0)>=.85
    data=list(lines(ROOT/'f3_test.jsonl'));p=predict(bundle,data,None,enc);report['F3']=prior.score(data,p,t,model_only=True)
    f=report['F3'];gates['F3']=f['raw_accuracy']>=.60 or ((f['precision'] or 0)>=.90 and f['coverage']>=.50)
    mapping=json.loads((ROOT/'mapping.json').read_text());external=[];excluded=Counter()
    with (ROOT/'sources/transactions-synthetic.csv').open(encoding='utf-8-sig',newline='') as stream:
        for i,r in enumerate(csv.DictReader(stream)):
            if r['category'] not in mapping['external']:excluded[r['category']]+=1;continue
            external.append({'id':f'external:{i}','descriptor':r['description'],'label':mapping['external'][r['category']],'amount_sign':'negative','amount_bucket':'10_50','account_type':'credit_card'})
    p=predict(bundle,external,lk,enc);report['F4']={'all':prior.score(external,p,t),'mapping':mapping,'excluded_counts':dict(excluded),'context':'fixed missing-context defaults: negative/10_50/credit_card, same as catpatch2','test_only':True}
    f=report['F4']['all'];gates['F4']=(f['precision'] or 0)>=.85 and f['coverage']>=.60
    data=list(lines(ROOT/'tasks/categorizer/test.jsonl'));p=predict(bundle,data,lk,enc)
    buckets={name:prior.score(data,p,t,np.array([r.get('name_tier','none')==name for r in data])) for name in ('none','brand','cued','opaque')}
    report['F5']={'all':prior.score(data,p,t),'buckets':buckets}
    f=report['F5'];gates['F5']=buckets['opaque']['abstention']>=.60 and (f['all']['precision'] or 0)>=.96 and buckets['none']['accuracy']>=.97
    control=joblib.load(ROOT/'models/shuffle.joblib');cp=predict(control,data,None,enc)
    merchant=np.array([bool(r.get('merchant_id')) for r in data]);ctl=prior.score(data,cp,0.,merchant,model_only=True)
    integrity['shuffle_control']=ctl;report['F6']=integrity
    keys=('label_feature_differences','nonmerchant_byte_differences','train_test_merchant_id_overlap','train_test_canonical_name_overlap','train_test_normalized_descriptor_overlap','heldout_brand_ids_in_train','heldout_brand_ids_in_lookup','heldout_alias_keys_in_lookup','lookup_holdout_qid_overlap','lookup_holdout_extended_alias_overlap','effective_train_heldout_brand_overlap','effective_train_heldout_alias_overlap')
    gates['F6']=not any(integrity[k] for k in keys) and not any(integrity['mojibake_rows'][s] for s in ('train','val','test')) and ctl['raw_accuracy']<=.50
    baseline=json.loads((OLD/'reports/eval.json').read_text()) # aggregates only
    bmiss=baseline['F1']['lookup_misses']['raw_accuracy']
    comparisons={}
    for name,value,old in [('fixed_lookup_miss',report['F1']['fixed_catpatch2_miss_cohort']['raw_accuracy'],bmiss),('new_lookup_miss',report['F1']['lookup_misses']['raw_accuracy'],bmiss),('F3',report['F3']['raw_accuracy'],baseline['F3']['raw_accuracy']),('F4',report['F4']['all']['raw_accuracy'],baseline['F4']['all']['raw_accuracy'])]:
        comparisons[name]={'before':old,'after':value,'gain_pp':100*(value-old),'pass':value-old>=.10}
    # 'Each tier improves' includes the previously reported cued and synthetic tiers.
    tiers={name:{'before':baseline['F5']['buckets'][name]['raw_accuracy'],'after':buckets[name]['raw_accuracy']} for name in buckets}
    tiers['probe_cued']={'before':baseline['F2']['raw_accuracy'],'after':report['F2']['raw_accuracy']}
    report['F7']={'comparisons':comparisons,'other_tiers':tiers}
    gates['F7']=all(v['pass'] for v in comparisons.values()) and all(v['after']>v['before'] for v in tiers.values())
    report['inference_cost']=cost(enc,bundle,lk);report['lookup_build']=json.loads((ROOT/'reports/lookup_build.json').read_text())
    report['gates']=gates;report['status']='PASS' if all(gates.values()) else 'FAIL';report['wall_seconds']=time.monotonic()-start;report['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    write(ROOT/'reports/eval.json',report)
    (ROOT/'reports/eval.md').write_text('# Categorizer patch 3 aggregate evaluation\n\nNo final error rows opened or emitted.\n\n```json\n'+json.dumps(report,indent=2,ensure_ascii=False)+'\n```\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('gates','F1','F2','F3','F4','F5','F6','F7','inference_cost')},indent=2),flush=True)

if __name__=='__main__':main()
