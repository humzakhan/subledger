"""Paired training-label diagnostic; no data or baseline setting changes."""
from catv46_common import *
from catv46_regression import sample,V43
from collections import Counter
import time
def main() -> None:
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.multiclass import OneVsRestClassifier
    baseline=json.loads((OUT/'reports/baselines.json').read_text());cfg=baseline['config'];started=time.time()
    original={p['id']:p['l3'] for p in map(json.loads,(V43/'merchant_parents.jsonl').open(buffering=1048576))}
    def old_label(row: dict) -> str:return original.get(row['place_id'],row['l3'])
    rows=sample(OUT,'train',cfg['train_cap'],cfg['seed'])
    frozen_hash=hashlib.sha256(encode([r['id'] for r in rows])).hexdigest()
    if frozen_hash!=baseline['sample_id_sha256']['train']:raise ValueError('paired training IDs differ')
    vector=TfidfVectorizer(**{**cfg['tfidf'],'ngram_range':tuple(cfg['tfidf']['ngram_range'])},dtype=np.float32)
    X=vector.fit_transform([r['descriptor_norm'] for r in rows]);y=[old_label(r) for r in rows]
    model=OneVsRestClassifier(LogisticRegression(**cfg['logistic']),n_jobs=1);model.fit(X,y)
    results={};targets={'test_unseen_chain':.538011,'test_fr_qc':.8626}
    for split,target in targets.items():
        pool=sample(OUT,split,cfg['eval_cap_per_split'],cfg['seed']+SPLITS.index(split))
        if hashlib.sha256(encode([r['id'] for r in pool])).hexdigest()!=baseline['sample_id_sha256'][split]:raise ValueError('paired evaluation IDs differ')
        pred=model.predict(vector.transform([r['descriptor_norm'] for r in pool]));n=len(pool)
        old_accuracy=sum(int(h==old_label(r)) for r,h in zip(pool,pred))/n
        corrected_accuracy=sum(int(h==r['l3']) for r,h in zip(pool,pred))/n
        actual=baseline['char_logistic'][split]['accuracy_l3']
        results[split]={'n':n,'historical_label_training_and_truth_accuracy':old_accuracy,'historical_training_corrected_truth_accuracy':corrected_accuracy,
            'current_corrected_training_and_truth_accuracy':actual,'training_label_changed_rows':sum(old_label(r)!=r['l3'] for r in rows),
            'eval_label_changed_rows':sum(old_label(r)!=r['l3'] for r in pool),'historical_target':target,
            'label_effect_covers_shortfall':old_accuracy>=target,'same_texts_sample_ids_and_hyperparameters':True}
    write(OUT/'reports/training_label_counterfactual.json',{'results':results,'scope':'Diagnostic only; old labels are not restored or accepted. Current data, sampling and model settings unchanged.','wall_seconds':time.time()-started})
    print('TRAINING COUNTERFACTUAL',results,flush=True)
if __name__=='__main__':main()
