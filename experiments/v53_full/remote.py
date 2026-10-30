"""One authorized full job, exact preflight config; no automatic launch retries."""
import sys
from decimal import Decimal
from pathlib import Path
from finlab.train import together as t

RUN = Path('F:/projects/finance-models-data/training/v53-full-20261029')
SHA = '463d1582c2f22fda6dfd96a425ce51435cefe43cf7487c88c7f82754da061089'

def main(stage):
    t.require(stage in ('launch', 'reconcile', 'status'), 'Unknown stage')
    if stage == 'reconcile':
        print(t.network('reconcile', RUN, 'full-4b', False, True, '20', None, 'adapter', False))
        return
    if stage == 'status':
        job = [e for e in t.history(RUN) if e['action']=='job-created' and e['job']=='full-4b'][-1]['remote_id']
        with t.client() as sdk:
            result = sdk.fine_tuning.retrieve(job).model_dump(mode='json')
            public = {k:v for k,v in result.items() if k in ('id','status','total_price','train_price','eval_price','token_count','eval_token_count','steps_completed','total_steps')}
            t.write(RUN/'status.json', public)
            print(t.packed(public).decode())
        return
    t.frozen(RUN)
    t.require(t.digest(RUN/'launch-config.json') == SHA, 'Config changed')
    cfg = t.read(RUN/'launch-config.json')
    t.require(t.read(RUN/'preview-parity.json')['verified'], 'Missing parity')
    with t.lock(RUN), t.client() as sdk:
        events = t.history(RUN)
        t.require(not any(e['action'] in ('launch-intent','job-created') for e in events), 'Job already attempted; reconcile only')
        t.require(any(e['action']=='preflight-reservation' and e['config_sha256']==SHA and e['reserved_usd']=='20.00' for e in events), 'Missing reservation')
        for split, key in (('train','training_file'),('val','validation_file')):
            meta = sdk.files.retrieve(cfg[key]).model_dump(mode='json')
            old = t.read(RUN/f'remote-{split}.json')
            t.require(all(meta.get(k)==old.get(k) for k in ('id','bytes','processing_status','validation_report')), 'Remote file changed')
        quote = sdk.fine_tuning.estimate_price(model=cfg['model'], training_file=cfg['training_file'], validation_file=cfg['validation_file'], n_epochs=cfg['n_epochs'], n_evals=cfg['n_evals'], training_method={'method':'sft','train_on_inputs':False}, training_type={'type':'Lora','lora_r':32,'lora_alpha':64,'lora_dropout':.05,'lora_trainable_modules':'all-linear'}).model_dump(mode='json')
        t.write(RUN/'launch-estimate.json', quote)
        price = Decimal(str(quote['estimated_total_price']))
        t.require(quote['estimation_available'] and quote['allowed_to_proceed'] and price.is_finite() and 0 <= price <= 20, 'Quote exceeds cap or unavailable')
        t.event(RUN,'launch-intent',job='full-4b',reserved_usd='20.00',config_sha256=SHA,manifest=t.digest(RUN/'manifest.json'))
        cfg['suffix'] = SHA[:24]
        result = t.create_job(sdk,cfg)
        t.event(RUN,'job-created',job='full-4b',remote_id=result.id,manifest=t.digest(RUN/'manifest.json'))
        print(t.packed({'job_id':result.id,'estimate':str(price)}).decode())

if __name__ == '__main__':
    try:
        main(sys.argv[1])
    except Exception as exc:
        print('Stage failed: '+type(exc).__name__+'; reconcile before any further action if launch was attempted.')
        sys.exit(1)
