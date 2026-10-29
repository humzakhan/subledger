"""Frozen bucket/abstention and independent-probe evaluation; no model tuning."""
from __future__ import annotations
import argparse,json,random
from collections import Counter
from pathlib import Path
import joblib,numpy as np,yaml
from scipy.sparse import hstack
from sklearn.metrics import accuracy_score,f1_score,classification_report
from categorizer_patch import ROOT,SOURCE,BASE,HERE,lines,SPLITS,SEED
from smoke_common import sha,write

def infer(bundle:dict,data:list[dict])->tuple[np.ndarray,np.ndarray]:
    pred=[];confidence=[]
    for start in range(0,len(data),2048):
        chunk=data[start:start+2048]
        x=hstack([bundle['text_vectorizer'].transform([r['descriptor'] for r in chunk]),bundle['context_vectorizer'].transform([{k:r[k] for k in ('amount_sign','amount_bucket','account_type')} for r in chunk])]).tocsr()
        p=bundle['model'].predict_proba(x);i=p.argmax(axis=1)
        pred.extend(bundle['model'].classes_[i]);confidence.extend(p[np.arange(len(i)),i])
    return np.array(pred),np.array(confidence)
def metrics(data:list[dict],pred:np.ndarray,mask:np.ndarray|None=None)->dict:
    y=np.array([r['label'] for r in data]);mask=np.ones(len(y),dtype=bool) if mask is None else mask
    return {'n':int(mask.sum()),'accuracy':float(accuracy_score(y[mask],pred[mask])) if mask.any() else None,'macro_f1':float(f1_score(y[mask],pred[mask],average='macro',zero_division=0)) if mask.any() else None}
def bucket(r:dict)->str:
    tier=r.get('name_tier','none');seen=r.get('merchant_seen_in_train',False)
    if tier=='none':return 'nonmerchant'
    if seen:return 'seen_brand' if tier=='brand' else 'seen_fictional'
    return 'unseen_'+tier

def evaluate(headline_only:bool=False)->dict:
    model=joblib.load(ROOT/'models/categorizer-v1.joblib')
    val=list(lines(ROOT/'tasks/categorizer/val.jsonl'));vp,vc=infer(model,val)
    vy=np.array([r['label'] for r in val]);order=np.argsort(-vc,kind='stable');correct=(vp==vy)[order].cumsum();scores=vc[order]
    ends=np.r_[np.flatnonzero(scores[:-1]!=scores[1:]),len(scores)-1]
    eligible=ends[correct[ends]/(ends+1)>=.97]
    threshold=float(scores[eligible[-1]]) if len(eligible) else 1.0000001
    va=vc>=threshold
    result={'threshold':{'source':'val only; maximum coverage among tied-score thresholds with accuracy >=0.97','value':threshold,'precision':float((vp[va]==vy[va]).mean()) if va.any() else None,'coverage':float(va.mean())},'model_sha256':sha(ROOT/'models/categorizer-v1.joblib'),'lexicon_sha256_before_probe':sha(HERE/'merchant_lexicon.yaml'),'buckets':{}}
    del val,vp,vc
    test=list(lines(ROOT/'tasks/categorizer/test.jsonl'));pred,conf=infer(model,test)
    y=np.array([r['label'] for r in test]);b=np.array([bucket(r) for r in test]);answered=conf>=threshold
    for name in ('nonmerchant','seen_brand','seen_fictional','unseen_cued','unseen_opaque','unseen_brand'):
        mask=b==name;result['buckets'][name]=metrics(test,pred,mask)
        result['buckets'][name]['abstain_rate']=float((~answered[mask]).mean()) if mask.any() else None
    result['overall']=metrics(test,pred)
    result['headline_merchant']=metrics(test,pred,b!='nonmerchant')
    result['answered']={'precision':float((pred[answered]==y[answered]).mean()) if answered.any() else None,'coverage':float(answered.mean()),'n':int(answered.sum())}
    result['per_class']=classification_report(y,pred,output_dict=True,zero_division=0)
    result['top_confusions']=[{'label':a,'predicted':p,'n':n} for (a,p),n in Counter(zip(y[y!=pred],pred[y!=pred])).most_common(10)]
    # Record diagnostic samples once, without changing lexicon/threshold/model settings.
    errors={}
    for name in sorted(set(b)):
        indices=np.flatnonzero((b==name)&(y!=pred)).tolist();random.Random(SEED).shuffle(indices)
        errors[name]=[{**test[i],'predicted':str(pred[i]),'confidence':float(conf[i])} for i in indices[:30]]
    write(ROOT/'reports/error_samples.json',errors)
    result['falsifiers']=[name for name,limit in (('seen_brand',.90),('unseen_cued',.70)) if result['buckets'][name]['accuracy'] is None or result['buckets'][name]['accuracy']<limit]
    if headline_only or result['falsifiers']:
        write(ROOT/'reports/categorizer_patch_eval.json',result)
        render_report(result)
        return result
    old=joblib.load(SOURCE/'models/categorizer-v1.joblib');op,_=infer(old,test)
    result['cross_old_on_patch']=metrics(test,op)
    ctl=BASE/'v3.1-catpatch1-shufctl';control=joblib.load(ctl/'models/categorizer-v1.joblib');cp,_=infer(control,test)
    result['shuffle_control']=metrics(test,cp,b!='nonmerchant')
    result['shuffle_accuracy_drop']=result['headline_merchant']['accuracy']-result['shuffle_control']['accuracy']
    if result['shuffle_control']['accuracy']>.50:result['falsifiers'].append('shuffle_control')
    ci=np.flatnonzero((b!='nonmerchant') & (cp!=y)).tolist();random.Random(SEED).shuffle(ci)
    write(ROOT/'reports/shuffle_control_errors.json',[{**test[i],'predicted':str(cp[i])} for i in ci[:30]])
    ai=np.flatnonzero(answered & (pred!=y)).tolist();random.Random(SEED).shuffle(ai)
    write(ROOT/'reports/answered_errors.json',[{**test[i],'predicted':str(pred[i]),'confidence':float(conf[i])} for i in ai[:30]])
    result['shuffle_control_model_sha256']=sha(ctl/'models/categorizer-v1.joblib')
    result['shuffle_control_manifest']=json.loads((ctl/'control_manifest.json').read_text())
    write(ROOT/'reports/shuffle_control_training.json',json.loads((ctl/'reports/smoke_cat.json').read_text()))
    if result['falsifiers']:
        write(ROOT/'reports/categorizer_patch_eval.json',result)
        render_report(result)
        return result
    del test,pred,conf,cp,op
    original=list(lines(SOURCE/'tasks/categorizer/test.jsonl'));pp,_=infer(model,original)
    result['cross_patch_on_old']=metrics(original,pp)
    oldpred,_=infer(old,original)
    # IDs in the patched file identify exactly the immutable nonmerchant slice.
    nonids={r['id'] for r in lines(ROOT/'tasks/categorizer/test.jsonl') if not r.get('merchant_id')}
    result['baseline_nonmerchant']=metrics(original,oldpred,np.array([r['id'] in nonids for r in original]))
    write(ROOT/'reports/categorizer_patch_eval.json',result)
    render_report(result)
    return result

def probe_evaluate(path:Path)->dict:
    report=json.loads((ROOT/'reports/categorizer_patch_eval.json').read_text())
    if report.get('falsifiers'):raise ValueError('model falsifier: probe must remain unopened')
    # This check precedes reading any probe bytes, and the lexicon remains frozen afterwards.
    frozen=report['lexicon_sha256_before_probe']; current=sha(HERE/'merchant_lexicon.yaml')
    if frozen!=current:raise ValueError('lexicon changed before probe inspection')
    lex=yaml.safe_load((HERE/'merchant_lexicon.yaml').read_text(encoding='utf-8-sig'))
    names={name.casefold() for x in lex['brands'] for name in [x['canonical_name'],*x['spellings']]}
    signature=(path.stat().st_size,path.stat().st_mtime_ns)
    data=list(lines(path))
    if signature!=(path.stat().st_size,path.stat().st_mtime_ns):raise ValueError('probe changed during reading')
    if len(data)>10000:raise ValueError('probe row bound')
    if Counter(r['probe_kind'] for r in data)!=Counter({'brand':300,'cued':100}):raise ValueError('expected 300 brand and 100 cued probe rows')
    model=joblib.load(ROOT/'models/categorizer-v1.joblib');pred,_=infer(model,data)
    inlex=np.array([r['probe_kind']=='brand' and r['canonical_brand'].casefold() in names for r in data])
    outlex=np.array([r['probe_kind']=='brand' and r['canonical_brand'].casefold() not in names for r in data])
    cued=np.array([r['probe_kind']=='cued' for r in data])
    trained={name.casefold() for x in lines(ROOT/'reports/identity_map.jsonl') if x['brand'] and x['owner'] is None for name in [x['brand']['canonical_name'],*x['brand']['spellings']]}
    trulyseen=np.array([r['probe_kind']=='brand' and r['canonical_brand'].casefold() in trained for r in data])
    if sha(HERE/'merchant_lexicon.yaml')!=frozen:raise ValueError('lexicon changed during probe evaluation')
    report['probe']={'path':str(path),'sha256':sha(path),'lexicon_sha256_after_probe':sha(HERE/'merchant_lexicon.yaml'),'lexicon_changed_after_probe':False,'brand_in_lexicon_E10':metrics(data,pred,inlex),'brand_outside_lexicon':metrics(data,pred,outlex),'cued':metrics(data,pred,cued),'brand_actually_assigned_ordinary':metrics(data,pred,trulyseen),'note':'E10 membership follows user instruction (case-insensitive canonical name or listed spelling), including lexicon brands not assigned to training merchants.'}
    report['probe']['brand_in_lexicon_not_assigned']=metrics(data,pred,inlex & ~trulyseen)
    mapping={name.casefold():x['category'] for x in lex['brands'] for name in [x['canonical_name'],*x['spellings']]}
    report['probe']['kind_counts']=dict(Counter(r['probe_kind'] for r in data))
    report['probe']['labels_absent_model']=dict(Counter(r['label'] for r in data if r['label'] not in set(model['model'].classes_)))
    report['probe']['canonical_label_conflicts']=[{'canonical_brand':r['canonical_brand'],'probe_label':r['label'],'lexicon_label':mapping[r['canonical_brand'].casefold()]} for r in data if r['probe_kind']=='brand' and r['canonical_brand'].casefold() in mapping and mapping[r['canonical_brand'].casefold()]!=r['label']]
    inds=np.flatnonzero(inlex & (pred!=np.array([r['label'] for r in data]))).tolist();random.Random(SEED).shuffle(inds)
    write(ROOT/'reports/probe_errors.json',[{**data[i],'predicted':str(pred[i])} for i in inds[:30]])
    if report['probe']['brand_in_lexicon_E10']['accuracy'] is None or report['probe']['brand_in_lexicon_E10']['accuracy']<.90:report['falsifiers'].append('probe_E10')
    write(ROOT/'reports/categorizer_patch_eval.json',report);render_report(report)
    return report

def outcomes(r:dict)->dict:
    hard=json.loads((ROOT/'reports/hard_gates.json').read_text())
    return {'E1':r['buckets']['nonmerchant']['accuracy'],'E2':r['buckets']['seen_brand']['accuracy'],'E3':r['buckets']['seen_fictional']['accuracy'],'E4':r['buckets']['unseen_cued']['accuracy'],'E5':r['buckets']['unseen_opaque']['accuracy'],'E6':r['buckets']['unseen_opaque']['abstain_rate'],'E7':r['overall']['macro_f1'],'E8':r['answered'],'E9':r.get('shuffle_control',{}).get('accuracy'),'E10':r.get('probe',{}).get('brand_in_lexicon_E10',{}).get('accuracy'),'E11':hard['E11_differences'],'E12':sum(hard['E12_leaks'].values())}

def render_report(r:dict)->None:
    out=['# Categorizer patch 1 evaluation','', 'All inputs are public synthetic rows or independently authored public-knowledge probes. No real statements inspected.','', '```json',json.dumps(outcomes(r),indent=2),'```','', 'Threshold, complete per-class F1, top 10 confusions, cross-evaluation, probe strata and provenance are in categorizer_patch_eval.json.','', 'Unseen brand accuracy is report-only. E10 uses canonical lexicon membership as requested; actual ordinary-brand assignment is also reported. Error samples are diagnostic only; no tuning is authorized.']
    out+=['','## Buckets','','| Bucket | n | Accuracy | Macro-F1 | Abstain rate |','| --- | ---: | ---: | ---: | ---: |']
    for name,m in r['buckets'].items():out.append(f"| {name} | {m['n']} | {m['accuracy']} | {m['macro_f1']} | {m['abstain_rate']} |")
    out+=['','## Validation-selected threshold','','```json',json.dumps(r['threshold'],indent=2),'```','','## Cross-evaluation','','```json',json.dumps({k:r.get(k) for k in ('cross_old_on_patch','cross_patch_on_old','baseline_nonmerchant','shuffle_control')},indent=2),'```','','## Per-class F1','','| Class | Precision | Recall | F1 | Support |','| --- | ---: | ---: | ---: | ---: |']
    for name,m in r['per_class'].items():
        if isinstance(m,dict) and 'f1-score' in m:out.append(f"| {name} | {m['precision']:.6f} | {m['recall']:.6f} | {m['f1-score']:.6f} | {m['support']} |")
    out+=['','## Top ten confusions','','| Label | Prediction | n |','| --- | --- | ---: |']
    for m in r['top_confusions']:out.append(f"| {m['label']} | {m['predicted']} | {m['n']} |")
    if 'probe' in r:out+=['','## Independent probe strata','','```json',json.dumps(r['probe'],indent=2),'```']
    (ROOT/'reports/categorizer_patch_eval.md').write_text('\n'.join(out)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--probe',type=Path);p.add_argument('--headline-only',action='store_true');a=p.parse_args()
    result=probe_evaluate(a.probe) if a.probe else evaluate(a.headline_only)
    print(json.dumps(outcomes(result)),flush=True)





