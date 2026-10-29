"""Paired population reweighting of fixed v4.6 predictions; no refitting.

Applies v4.3 row-frequency shapes on common source identities and L3 support.
Missing support is disclosed, with class-shape bounds rather than invented hits.
"""
from catv46_common import *
from collections import Counter,defaultdict
V43=DATA/'synthetic/categorizer-v4.3'
def main() -> None:
    predictions=defaultdict(list)
    for r in map(json.loads,(OUT/'reports/baseline_predictions.jsonl').open(buffering=1048576)):
        if r['split'] in ('test_unseen_chain','test_fr_qc'):predictions[r['split']].append(r)
    targets={'test_unseen_chain':.538011,'test_fr_qc':.8626};result={}
    for split,rows in predictions.items():
        old_places=Counter();old_labels=Counter();old_n=0
        for path in sorted((V43/'data'/split).glob('*.jsonl')):
            for line in path.open(buffering=1048576):
                r=json.loads(line);old_n+=1;old_labels[r['l3']]+=1
                if r['place_id'] is not None:old_places[r['place_id']]+=1
        by_place=defaultdict(Counter);by_label=defaultdict(Counter);current_correct=0
        for r in rows:
            hit=int(r['prediction']==r['truth']);current_correct+=hit
            by_label[r['truth']]['n']+=1;by_label[r['truth']]['correct']+=hit
            if r['id'].startswith('p'):
                pid=int(r['id'][1:].split('-')[0]);by_place[pid]['n']+=1;by_place[pid]['correct']+=hit
        shared=set(old_places)&set(by_place)
        shared_old_n=sum(old_places[p] for p in shared);shared_new_n=sum(by_place[p]['n'] for p in shared)
        weighted=sum(old_places[p]*by_place[p]['correct']/by_place[p]['n'] for p in shared)/shared_old_n if shared_old_n else None
        same_support_new=sum(by_place[p]['correct'] for p in shared)/shared_new_n if shared_new_n else None
        classes=set(old_labels)&set(by_label);mass=sum(old_labels[k] for k in classes)/old_n
        class_numerator=sum(old_labels[k]*by_label[k]['correct']/by_label[k]['n'] for k in classes)/old_n
        class_score=class_numerator/mass if mass else None
        actual=current_correct/len(rows);reference=targets[split]
        # The exact-identity pair isolates the mandated repetition/identity mix.
        # Class shape is an additional check, with unsupported mass explicit.
        closes=weighted is not None and shared_new_n>=500 and weighted>=reference
        result[split]={'fixed_model':'frozen v4.6 character baseline; identical predictions in every weighting',
            'v46_full_accuracy':actual,'v43_reference':reference,'v43_population_rows':old_n,'v46_rows':len(rows),
            'identity_pair':{'shared_places':len(shared),'v43_shared_rows':shared_old_n,'v43_coverage':shared_old_n/old_n,
                'v46_shared_rows':shared_new_n,'v46_coverage':shared_new_n/len(rows),
                'v46_weights_accuracy':same_support_new,'v43_weights_accuracy':weighted,
                'paired_weighting_delta':weighted-same_support_new if weighted is not None else None},
            'class_shape_pair':{'v43_supported_mass':mass,'unsupported_v43_labels':{k:n for k,n in old_labels.items() if k not in classes},
                'v43_weights_common_support_accuracy':class_score,'full_v43_shape_lower_bound':class_numerator,'full_v43_shape_upper_bound':class_numerator+1-mass},
            'gap_closes_on_identity_pair':closes,
            'status':'EXCEPTION (population correction)' if closes else 'OPEN FINDING (diagnostic only)',
            'limitation':'Identity result is paired common support, not a reconstructed full old population. Missing identities/classes are not assigned fabricated predictions. Current truth, texts and model settings remain unchanged.'}
    all_close=all(r['gap_closes_on_identity_pair'] for r in result.values())
    gate={'pass':False,'blocking':False,'status':'EXCEPTION (population correction)' if all_close else 'OPEN FINDING (diagnostic only)',
        'value':result,'acceptance_clarification':'User: baseline is diagnostic, not quality bar; population-correction exception allowed; open diagnostic finding does not block build. Section 5 remains unchanged.'}
    write(OUT/'reports/population_paired_measurement.json',{'method':'Reweight same v4.6 predictions to v4.3 empirical source-identity frequencies, alongside current weights on identical common support. Also apply v4.3 L3 frequency shape with explicit missing-mass bounds.','gate':gate})
    diagnosis=json.loads((OUT/'reports/regression_diagnosis.json').read_text());diagnosis['original_label_only_gate']=diagnosis['gate'];diagnosis['gate']=gate;diagnosis['population_pair_evidence']='reports/population_paired_measurement.json';write(OUT/'reports/regression_diagnosis.json',diagnosis)
    print('POPULATION PAIR',json.dumps(gate,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
