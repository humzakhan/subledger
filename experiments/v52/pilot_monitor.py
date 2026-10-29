"""Bounded monitoring: read one existing job; never launch or retry it."""
import time
from datetime import datetime, timezone
from pilot import RUN
from finlab.train import together as t

job=[e for e in t.history(RUN) if e['action']=='job-created'][-1]['remote_id']
started=datetime.fromisoformat(next(e['utc'] for e in t.history(RUN) if e['action']=='launch-intent'))
with t.client() as sdk:
    while True:
        result=sdk.fine_tuning.retrieve(job).model_dump(mode='json')
        public={k:v for k,v in result.items() if k in ('id','status','total_price','train_price','eval_price','token_count','eval_token_count','steps_completed','total_steps')}
        t.write(RUN/'status.json',public)
        t.event(RUN,'status',job='pilot-4b',**public)
        print(t.packed(public).decode(),flush=True)
        if str(result['status']).lower() in ('completed','error','failed','cancelled','canceled'): break
        # Leaves time for reporting before the user's overall 135-minute stop.
        if (datetime.now(timezone.utc)-started).total_seconds()>100*60:
            print('Monitoring deadline; remote job still exists. No replacement launched.',flush=True)
            break
        time.sleep(60)
