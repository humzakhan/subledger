"""Reporting recovery: aggregate saved cohorts, repeat only lost probe scores."""
import json
import resource
import time
import torch
from catpatch3_setup import sha, write
from llm_fallback_run import ROOT, SRC, PROBE, HERE, Scorer, lookup, lines, record, metrics, save_rows

def main():
    if (ROOT/'eval.json').exists(): raise ValueError('results already exist')
    start=time.monotonic()
    frozen=json.loads((ROOT/'frozen.json').read_text())
    for n,h in frozen['code'].items():
        if sha(HERE/n)!=h: raise ValueError('original frozen code changed')
    for n,h in frozen['inputs'].items():
        if sha(SRC/n)!=h: raise ValueError('original frozen input changed')
    if sha(PROBE)!=frozen['probe_sha256']: raise ValueError('probe changed')
    if sha(ROOT/'prompt.json')!=frozen['prompt_sha256']:raise ValueError('prompt changed')
    write(ROOT/'recovery.json',{'reason':'original inference completed but record() requires id absent from probe; L1-L3 predictions saved, L4 cache lost on exit','original_frozen_sha256':sha(ROOT/'frozen.json'),'recovery_code_sha256':sha(HERE/'llm_fallback_recover.py'),'changes':'add deterministic probe:<original file row index> IDs only; original prompt/model/scoring code unchanged','rerun_scope':'187 probe lookup misses only; no VAL/L1/L2/L3 inference repeated','memory_scope':'recovery process peak only; original process peak was not saved','saved_predictions':{n:sha(ROOT/f'{n}_predictions.jsonl') for n in ('L1','L2','L3')}})
    result={n:metrics(lines(ROOT/f'{n}_predictions.jsonl')) for n in ('L1','L2','L3')}
    probe=[dict(r,id=f'probe:{i}') for i,r in enumerate(lines(PROBE)) if r['probe_kind']=='brand']
    scorer=Scorer();lk=lookup()
    scorer.ensure([r for r in probe if lk.match(r['descriptor']).category is None],'L4_RECOVERY')
    preds=[record(r,scorer,lk) for r in probe]
    save_rows('L4',preds);result['L4']=metrics(preds)
    result['L5']=frozen['cost']
    result['gates']={k:result[k]['accuracy']>=t for k,t in [('L1',.75),('L2',.75),('L3',.80),('L4',.85)]}
    result['gates']['L5']=result['L5']['warm_single_ms_mean']<=300
    result['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    result['peak_gpu_allocated_bytes']=torch.cuda.max_memory_allocated() if scorer.device=='cuda' else 0
    result['peak_gpu_reserved_bytes']=torch.cuda.max_memory_reserved() if scorer.device=='cuda' else 0
    result['wall_seconds']=time.monotonic()-start
    result['wall_scope']='recovery process; original end-to-end wall and peak memory not saved before reporting crash'
    result['original_logged_seconds']={'val':12.57,'L1':44.32,'L2_L3':285.96,'L4':13.57}
    # Original logged unique-key counts, including VAL; no prediction changes.
    result['unique_scored_contexts']=154+593+3688+166
    result['recovery_unique_contexts']=len(scorer.cache)
    result['caveats']=['Historically viewed probe; report-only','Pretraining overlap unknown','External synthetic mapped labels, not human-reviewed real statements','Conditional label softmax is not calibrated probability','No prompt changes, training or final-error inspection','Probe inference repeated solely after missing-id reporting crash; measured memory is recovery-only']
    write(ROOT/'eval.json',result)
    print('RESULT',json.dumps(result),flush=True)

if __name__=='__main__':main()
