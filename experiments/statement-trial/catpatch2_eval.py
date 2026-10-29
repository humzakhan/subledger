"""Single evaluator for validation calibration and frozen catpatch2 F1-F6 reports."""
from __future__ import annotations
import argparse,csv,json,time
from pathlib import Path
from collections import Counter
from itertools import zip_longest
import joblib,numpy as np
from sklearn.metrics import f1_score
from catpatch2_build import ROOT,FULL,BASE,HERE,SPLITS,lines
from catpatch2_train import infer
from normalize import normalize,MOJIBAKE
from lookup import Lookup
from smoke_common import sha,write

PROBE=BASE/'v3.1-catpatch1-probe/probe.jsonl'
PROBE_SHA='14a95c814bea3899ab040da1cefd48174eb7e822f22374b0234718511c396760'

def lookup() -> Lookup:
    return Lookup(json.loads((ROOT/'lookup_brands.json').read_text()),json.loads((ROOT/'ambiguous_brands.json').read_text()))

def predict(bundle:dict,data:list[dict],merchant_lookup:Lookup|None) -> dict:
    pred=[];conf=[];hit=[];method=[];mp=[];mc=[]
    for offset in range(0,len(data),4096):
        batch=data[offset:offset+4096];p,c=infer(bundle,batch);mp.extend(p);mc.extend(c)
        for r,pp,cc in zip(batch,p,c):
            h=merchant_lookup.match(r['descriptor']) if merchant_lookup else None
            matched=h is not None and h.category is not None
            pred.append(h.category if matched else pp);conf.append(2. if matched else -1. if h and h.method=='ambiguous' else float(cc));hit.append(matched);method.append(h.method if h else 'model-only')
    return {'pred':np.array(pred),'conf':np.array(conf),'hit':np.array(hit,dtype=bool),'method':np.array(method),'model_pred':np.array(mp),'model_conf':np.array(mc)}

def score(data:list[dict],p:dict,threshold:float,mask:np.ndarray|None=None,model_only:bool=False) -> dict:
    if mask is None:mask=np.ones(len(data),bool)
    y=np.array([r['label'] for r in data])[mask]
    pred=p['model_pred' if model_only else 'pred'][mask];conf=p['model_conf' if model_only else 'conf'][mask];answered=conf>=threshold;n=len(y)
    if not n:return {'n':0,'coverage':None,'precision':None,'accuracy':None,'raw_accuracy':None,'macro_f1':None,'abstention':None}
    pp=np.where(answered,pred,'__ABSTAIN__');correct=pred==y
    return {'n':n,'covered':int(answered.sum()),'correct_covered':int((correct&answered).sum()),'coverage':float(answered.mean()),'precision':float(correct[answered].mean()) if answered.any() else None,'accuracy':float((correct&answered).mean()),'raw_accuracy':float(correct.mean()),'macro_f1':float(f1_score(y,pp,labels=sorted(set(y)),average='macro',zero_division=0)),'raw_macro_f1':float(f1_score(y,pred,average='macro',zero_division=0)),'abstention':float((~answered).mean())}

def error_rows(data:list[dict],p:dict,t:float,mask:np.ndarray|None=None,model_only:bool=False) -> list[dict]:
    pred=p['model_pred' if model_only else 'pred'];conf=p['model_conf' if model_only else 'conf'];out=[]
    for i,r in enumerate(data):
        if mask is not None and not mask[i]:continue
        if pred[i]!=r['label'] or conf[i]<t:
            out.append({'id':r.get('id'),'descriptor':r['descriptor'],'label':r['label'],'prediction':str(pred[i]),'selection_score':float(conf[i]),'model_confidence':float(p['model_conf'][i]),'abstained':bool(conf[i]<t),'lookup':str(p['method'][i])})
        if len(out)==20:break
    return out

def calibrate() -> None:
    start=time.monotonic();bundle=joblib.load(ROOT/'models/categorizer-v2.joblib');lk=lookup()
    data=list(lines(ROOT/'tasks/categorizer/val.jsonl'))+list(lines(ROOT/'heldout_val.jsonl'))
    p=predict(bundle,data,lk);y=np.array([r['label'] for r in data]);opaque=np.array([r.get('name_tier')=='opaque' for r in data]);non=np.array([not r.get('name_tier') for r in data]);brand=np.array([r.get('name_tier')=='brand' for r in data]);correct=p['pred']==y
    if not opaque.any() or not brand.any():raise ValueError('calibration requires opaque and heldout brands')
    # Search prespecified .001 grid, only on validation. Lookup acceptance is independent.
    candidates=[]
    for t in np.linspace(0,1,1001):
        covered=p['conf']>=t
        precision=float(correct[covered].mean()) if covered.any() else 0.
        reject=float((~covered[opaque]).mean())
        if precision>=.96 and reject>=.60:
            candidates.append((float(covered.mean()),float(t),precision,reject))
    chosen=max(candidates,key=lambda z:(z[0],-z[1])) if candidates else (0.,1.000001,0.,1.)
    t=chosen[1]
    result={'threshold':t,'selection':'max validation coverage on .001 grid subject to precision >=.96 AND unseen-opaque abstention >=.60; fallback reject-all-model threshold if infeasible','feasible':bool(candidates),'n':len(data),'validation_only':True,'no_test_probe_external_read':True,'buckets':{},'wall_seconds':time.monotonic()-start,'input_hashes':{s:sha(ROOT/s) for s in ('tasks/categorizer/val.jsonl','heldout_val.jsonl')},'model_sha256':sha(ROOT/'models/categorizer-v2.joblib')}
    for name,mask in [('all',None),('opaque',opaque),('heldout_brand',brand),('nonmerchant',non),('cued',np.array([r.get('name_tier')=='cued' for r in data]))]:
        result['buckets'][name]=score(data,p,t,mask)
    write(ROOT/'reports/validation.json',result)
    write(ROOT/'reports/validation_errors.json',{name:error_rows(data,p,t,mask) for name,mask in [('opaque',opaque),('heldout_brand',brand),('nonmerchant',non),('cued',np.array([r.get('name_tier')=='cued' for r in data]))]})
    print(json.dumps(result,indent=2),flush=True)

def integrity() -> dict:
    diffs=0;nonbytes=0;non=0;moji=Counter();mids={};names={};descs={};brands={};counts={};inputs={};outputs={}
    for split in SPLITS:
        mids[split]=set();names[split]=set();descs[split]=set();brands[split]=set();n=0
        with (FULL/'tasks/categorizer'/f'{split}.jsonl').open('rb') as src,(ROOT/'tasks/categorizer'/f'{split}.jsonl').open('rb') as dst:
            for a,b in zip_longest(src,dst):
                if a is None or b is None:raise ValueError('audit length mismatch')
                x=json.loads(a);r=json.loads(b);n+=1
                diffs+=sum(k not in r or r[k]!=v for k,v in x.items() if k not in ('descriptor','descriptor_variants'))
                if not r.get('merchant_id'):non+=1;nonbytes+=a!=b
                else:
                    mids[split].add(r['merchant_id']);names[split].add(normalize(r['canonical_merchant']));descs[split].add(normalize(r['descriptor']))
                    if r.get('brand_id'):brands[split].add(r['brand_id'])
                moji[split]+=bool(MOJIBAKE.search(b.decode('utf-8')))
        counts[split]=n;inputs[split]=sha(FULL/'tasks/categorizer'/f'{split}.jsonl');outputs[split]=sha(ROOT/'tasks/categorizer'/f'{split}.jsonl')
        print('audit',split,n,flush=True)
    cat=json.loads((ROOT/'brands.json').read_text());held={b['brand_id'] for b in cat['brands'] if b['split']!='train'};lk={b['brand_id'] for b in json.loads((ROOT/'lookup_brands.json').read_text())}
    heldkeys={normalize(a) for b in cat['brands'] if b['split']!='train' for a in b['aliases']}
    lookupkeys={normalize(a) for b in json.loads((ROOT/'lookup_brands.json').read_text()) for a in b['aliases']}
    return {'heldout_alias_keys_in_train_descriptors':len(heldkeys & descs['train']),'heldout_alias_keys_in_lookup':len(heldkeys & lookupkeys),'label_feature_differences':diffs,'nonmerchant_byte_differences':nonbytes,'nonmerchant_rows':non,'mojibake_rows':dict(moji),'train_test_merchant_id_overlap':len(mids['train']&mids['test']),'train_test_canonical_name_overlap':len(names['train']&names['test']),'train_test_normalized_descriptor_overlap':len(descs['train']&descs['test']),'heldout_brand_ids_in_train':len(held&brands['train']),'heldout_brand_ids_in_lookup':len(held&lk),'split_counts':counts,'source_hashes':inputs,'output_hashes':outputs}

def main() -> None:
    parser=argparse.ArgumentParser();parser.add_argument('--calibrate',action='store_true');parser.add_argument('--integrity-only',action='store_true');a=parser.parse_args()
    if a.integrity_only:
        audit=integrity();write(ROOT/'reports/pretrain_integrity.json',audit)
        bad=any(audit[k] for k in ('label_feature_differences','nonmerchant_byte_differences','train_test_merchant_id_overlap','train_test_canonical_name_overlap','train_test_normalized_descriptor_overlap','heldout_brand_ids_in_train','heldout_brand_ids_in_lookup','heldout_alias_keys_in_train_descriptors','heldout_alias_keys_in_lookup')) or any(audit['mojibake_rows'][s] for s in ('train','val','test'))
        print(json.dumps(audit,indent=2),flush=True)
        if bad:raise ValueError('integrity still fails after sole correction; stop')
        return
    if a.calibrate:calibrate();return
    start=time.monotonic();val=json.loads((ROOT/'reports/validation.json').read_text());t=val['threshold'];bundle=joblib.load(ROOT/'models/categorizer-v2.joblib');lk=lookup()
    if sha(ROOT/'models/categorizer-v2.joblib')!=val['model_sha256']:raise ValueError('model changed after calibration')
    # Freeze before any final inference. No error contents are used to modify this run.
    frozen={'threshold':t,'code':{name:sha(HERE/name) for name in ('normalize.py','lookup.py','catpatch2_catalog.py','catpatch2_build.py','catpatch2_train.py','catpatch2_eval.py')},'model':sha(ROOT/'models/categorizer-v2.joblib'),'brands':sha(ROOT/'brands.json'),'lookup':sha(ROOT/'lookup_brands.json'),'mapping':sha(ROOT/'mapping.json')}
    frozen.update(control_model=sha(ROOT/'models/shuffle.joblib'),ambiguity_registry=sha(ROOT/'ambiguous_brands.json'),manifest=sha(ROOT/'manifest.json'),f3_test=sha(ROOT/'f3_test.jsonl'),correction_code=sha(HERE/'catpatch2_correct.py'))
    write(ROOT/'reports/frozen_evaluation.json',frozen)
    report={'contract':'catpatch2-eval-1','lookup_policy':'Lookup exact/alias/conservative-prefix matches are accepted independently of the model threshold. Multi-category matches force abstention. Internal selection scores: 2=accepted lookup, -1=forced ambiguous abstention, otherwise max model probability.','threshold':t,'validation':val,'caveat':'F1/F2 are a previously seen probe; NOT an untouched independent holdout. F4 is an external synthetic dataset, not real-bank accuracy.','frozen':frozen};errors={};gates={}
    if sha(PROBE)!=PROBE_SHA:raise ValueError('frozen probe changed')
    probe=list(lines(PROBE));p=predict(bundle,probe,lk);mask=np.array([r['probe_kind']=='brand' for r in probe]);cu=np.array([r['probe_kind']=='cued' for r in probe])
    report['F1']={'all':score(probe,p,t,mask),'lookup_hits':score(probe,p,t,mask&p['hit']),'lookup_misses':score(probe,p,t,mask&~p['hit']),'lookup_methods':dict(Counter(p['method'][mask])),'probe_sha256':sha(PROBE),'previously_seen_probe':True}
    report['F2']=score(probe,p,t,cu)
    gates['F1']=report['F1']['all']['coverage']>=.85 and (report['F1']['all']['precision'] or 0)>=.92
    gates['F2']=report['F2']['accuracy']>=.75 and (report['F2']['precision'] or 0)>=.85
    if not gates['F1']:errors['F1_brand']=error_rows(probe,p,t,mask)
    for name,submask in [('lookup_hits',mask&p['hit']),('lookup_misses',mask&~p['hit'])]:
        m=report['F1'][name]
        if m['n'] and ((m['precision'] or 0)<.92 or m['coverage']<.85):errors['F1_'+name]=error_rows(probe,p,t,submask)
    if not gates['F2']:errors['F2_cued']=error_rows(probe,p,t,cu)
    print('F1/F2 scored; errors saved only, no tuning',flush=True)
    data=list(lines(ROOT/'f3_test.jsonl'));p=predict(bundle,data,None);report['F3']=score(data,p,t,model_only=True)
    report['F3']['per_category']={c:score(data,p,t,np.array([r['label']==c for r in data]),model_only=True) for c in sorted({r['label'] for r in data})}
    f=report['F3'];gates['F3']=f['raw_accuracy']>=.60 or ((f['precision'] or 0)>=.90 and f['coverage']>=.50)
    if not gates['F3']:errors['F3_unseen_brand']=error_rows(data,p,t,model_only=True)
    mapping=json.loads((ROOT/'mapping.json').read_text());external=[];excluded=Counter();original=Counter()
    with (ROOT/'sources/transactions-synthetic.csv').open(encoding='utf-8-sig',newline='') as stream:
        for i,r in enumerate(csv.DictReader(stream)):
            c=r['category'];original[c]+=1
            if c not in mapping['external']:excluded[c]+=1;continue
            external.append({'id':f'external:{i}','descriptor':r['description'],'label':mapping['external'][c],'amount_sign':'negative','amount_bucket':'10_50','account_type':'credit_card'})
    p=predict(bundle,external,lk);report['F4']={'all':score(external,p,t),'source_category_counts':original,'excluded_counts':excluded,'mapping':mapping['external'],'exclusion_reasons':mapping['external_excluded'],'missing_context_policy':'source supplies descriptions/categories only; fixed negative, 10_50, credit_card defaults for all rows; no true context inferred','test_only':True,'per_category':{c:score(external,p,t,np.array([r['label']==c for r in external])) for c in sorted({r['label'] for r in external})}}
    f=report['F4']['all'];gates['F4']=(f['precision'] or 0)>=.85 and f['coverage']>=.60
    if not gates['F4']:
        errors['F4_external']=error_rows(external,p,t)
        for c,m in report['F4']['per_category'].items():
            if (m['precision'] or 0)<.85 or m['coverage']<.60:errors['F4_'+c]=error_rows(external,p,t,np.array([r['label']==c for r in external]))
    data=list(lines(ROOT/'tasks/categorizer/test.jsonl'));p=predict(bundle,data,lk)
    buckets={};masks={}
    for name in ('none','brand','cued','opaque'):
        masks[name]=np.array([r.get('name_tier','none')==name for r in data]);buckets[name]=score(data,p,t,masks[name])
    report['F5']={'all':score(data,p,t),'buckets':buckets}
    f=report['F5'];gates['F5']=f['buckets']['opaque']['abstention']>=.60 and (f['all']['precision'] or 0)>=.96 and f['buckets']['none']['accuracy']>=.97
    if not gates['F5']:errors['F5_overall']=error_rows(data,p,t)
    for name,m in buckets.items():
        if (name=='opaque' and m['abstention']<.60) or (name=='none' and m['accuracy']<.97) or (name in ('brand','cued') and (m['precision'] or 0)<.96):errors['F5_'+name]=error_rows(data,p,t,masks[name])
    ctl=joblib.load(ROOT/'models/shuffle.joblib');cp=predict(ctl,data,None);merchant=~masks['none'];control=score(data,cp,0.,merchant,model_only=True)
    audit=integrity();audit['shuffle_control']=control;report['F6']=audit
    gates['F6']=not any(audit[k] for k in ('label_feature_differences','nonmerchant_byte_differences','train_test_merchant_id_overlap','train_test_canonical_name_overlap','train_test_normalized_descriptor_overlap','heldout_brand_ids_in_train','heldout_brand_ids_in_lookup','heldout_alias_keys_in_train_descriptors','heldout_alias_keys_in_lookup')) and not any(audit['mojibake_rows'][s] for s in ('train','val','test')) and control['raw_accuracy']<=.50
    if control['raw_accuracy']>.50:errors['F6_shuffle']=error_rows(data,cp,0.,merchant,model_only=True)
    report['gates']=gates;report['status']='PASS' if all(gates.values()) else 'FAIL';report['wall_seconds']=time.monotonic()-start
    report['sources_summary']={k:v for k,v in json.loads((ROOT/'brands.json').read_text()).items() if k!='brands'}
    write(ROOT/'reports/eval.json',report);write(ROOT/'reports/errors.json',errors)
    md=['# Categorizer patch 2 evaluation','',report['caveat'],'', 'All metrics below are measured locally. Accuracy counts abstention as wrong; raw_accuracy is model/pipeline argmax before abstention. Macro-F1 includes abstentions as missed target labels; raw_macro_f1 omits abstention. Model-only F3 uses raw_accuracy for the first registered alternative.','',f'Threshold: {t} (validation only). Overall: **{report["status"]}**.','', '| Target | Result |','|---|---|']+[f'| {k} | {"PASS" if v else "FAIL"} |' for k,v in gates.items()]
    for k in ('F1','F2','F3','F4','F5','F6'):
        md+=['',f'## {k}','','```json',json.dumps(report[k],indent=2,ensure_ascii=False),'```']
    md+=['','## Provenance and limitations','','NSI BSD-3-Clause; external card MIT. Public synthetic inputs only. sources.json, mapping.md, brands.json and manifest.json carry provenance. Error rows (up to 20 per failing bucket) are in errors.json; no final error-driven tuning. The same source merchant slot can render different NSI brands for exposure, while generated merchant ids reflect those brands. Fictional identities and brands are split-disjoint. Original descriptor_seen_in_train flags are frozen source features, not recomputed and never used by this model. No real statement accuracy is established.']
    (ROOT/'reports/eval.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    print(json.dumps({'gates':gates,'F1':report['F1']['all'],'F2':report['F2'],'F3':report['F3'],'F4':report['F4']['all'],'F5':report['F5'],'F6':audit},indent=2),flush=True)
if __name__=='__main__':main()



