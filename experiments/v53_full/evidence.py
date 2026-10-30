"""Fetch inert metrics and optional intermediate adapter for the existing job."""
from pathlib import Path
from finlab.train import together as t

RUN=Path('F:/projects/finance-models-data/training/v53-full-20261029')

def main():
    job=[e['remote_id'] for e in t.history(RUN) if e['action']=='job-created' and e['job']=='full-4b'][-1]
    with t.client() as sdk:
        result=sdk.fine_tuning.retrieve(job).model_dump(mode='json')
        public={k:v for k,v in result.items() if k in ('id','status','total_price','train_price','eval_price','token_count','eval_token_count','steps_completed','total_steps','created_at','updated_at')}
        t.write(RUN/'final-status.json',public)
        t.write(RUN/'metrics.json',sdk.fine_tuning.list_metrics(job).model_dump(mode='json'))
        if str(result['status']).lower()!='completed':
            # Keep only event messages, never signed artifact or dashboard URLs.
            events=sdk.fine_tuning.list_events(job).model_dump(mode='json')
            t.write(RUN/'failure-events.json',{'data':[{k:e.get(k) for k in ('type','message','created_at','step')} for e in events['data']]})
            return
        checkpoints=sdk.fine_tuning.list_checkpoints(job).model_dump(mode='json')['data']
        safe=[{k:e.get(k) for k in ('step','checkpoint','checkpoint_type','created_at')} for e in checkpoints]
        t.write(RUN/'checkpoints.json',safe)
        steps=sorted({e['step'] for e in checkpoints})
        if len(steps)<2: return
        step=steps[-2]
        t.require(any(e['step']==step and e.get('checkpoint')=='adapter' for e in checkpoints),'Intermediate adapter selector unavailable')
        path=RUN/f'epoch1-step{step}-adapter.tar.zst'
        t.require(not path.exists(),'Intermediate checkpoint already downloaded')
        with sdk.fine_tuning.with_streaming_response.content(ft_id=job,checkpoint='adapter',checkpoint_step=step) as response, path.open('xb') as out:
            size=0
            for chunk in response.iter_bytes():
                size+=len(chunk)
                t.require(size<=40*1024**3,'Checkpoint exceeds bound')
                out.write(chunk)
        t.write(RUN/'epoch1-receipt.json',dict(step=step,sha256=t.digest(path),bytes=size,evaluated=False))

if __name__=='__main__': main()
