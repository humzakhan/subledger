"""Explicit stage driver; never retries a launch. Secrets stay in existing client."""
from __future__ import annotations
import json
import sys
from decimal import Decimal
from pilot import RUN
from finlab.train import together as t


def main(stage: str) -> None:
    manifest = t.frozen(RUN)
    if stage == 'upload':
        print(t.network('upload', RUN, 'pilot-4b', True, True, '4', None, 'adapter', False))
        return
    with t.client() as sdk:
        cfg = t.config(manifest, 'pilot-4b', None)
        for split, key in (('train', 'training_file'), ('val', 'validation_file')):
            matches = [e for e in t.history(RUN) if e['action']=='file-verified' and e['name']==f'{split}.pilot.jsonl']
            cfg[key] = matches[-1]['remote_id']
        if stage == 'preview':
            limits = sdk.fine_tuning.model_limits(model_name=cfg['model'])
            t.write(RUN/'model-limits.json', limits.model_dump(mode='json'))
            t.require(limits.max_seq_length_sft >= cfg['max_seq_length'], 'Model context insufficient')
            from together.lib.resources.fine_tuning import create_finetune_request
            create_finetune_request(model_limits=limits, **cfg)
            for split, key in (('train','training_file'),('val','validation_file')):
                preview = sdk.fine_tuning.preview(model=cfg['model'], training_file=cfg[key], top_k=3, train_on_inputs=False, training_method='sft')
                t.write(RUN/f'preview-{split}.json', preview.model_dump(mode='json'))
            quote = sdk.fine_tuning.estimate_price(model=cfg['model'], training_file=cfg['training_file'], validation_file=cfg['validation_file'], n_epochs=1,n_evals=1,training_method={'method':'sft','train_on_inputs':'auto'},training_type={'type':'Lora','lora_r':32,'lora_alpha':64,'lora_dropout':.05,'lora_trainable_modules':'all-linear'})
            t.write(RUN/'estimate.json', quote.model_dump(mode='json'))
            print(quote.model_dump_json())
        elif stage == 'launch':
            quote = t.read(RUN/'estimate.json')
            price = Decimal(str(quote.get('estimated_total_price')))
            t.require(quote.get('estimation_available') is True and quote.get('allowed_to_proceed') is True and price <= 4, 'Quote exceeds approved $4 or unavailable')
            parity = t.read(RUN/'preview-parity.json')
            t.require(parity['verified'] is True, 'Preview parity missing')
            review = t.read(RUN/'launch-review.json')
            ch = t.hashlib.sha256(t.packed(cfg)).hexdigest()
            t.require(review['manifest_sha256']==t.digest(RUN/'manifest.json') and review['config_sha256']==ch and review['remote_mask_preview_reviewed'] and review['source_leakage_reviewed'], 'Review does not bind launch')
            with t.lock(RUN):
                t.require(not t.live_intents(t.history(RUN)), 'An approved job was already attempted; reconcile without relaunch')
                t.event(RUN,'launch-intent',job='pilot-4b',reserved_usd='4.00',config_sha256=ch,manifest=t.digest(RUN/'manifest.json'))
                cfg['suffix'] = ch[:24]
                result = t.create_job(sdk,cfg)
                t.event(RUN,'job-created',job='pilot-4b',remote_id=result.id,manifest=t.digest(RUN/'manifest.json'))
                print(json.dumps({'job_id':result.id}))
        elif stage == 'status':
            job = [e for e in t.history(RUN) if e['action']=='job-created'][-1]['remote_id']
            result = sdk.fine_tuning.retrieve(job).model_dump(mode='json')
            # Do not persist arbitrary signed URLs or response bodies.
            result = {k:v for k,v in result.items() if any(x in k for x in ('status','cost','price','token','time','step')) or k in ('id','model')}
            t.write(RUN/'status.json',result)
            print(json.dumps(result))


if __name__ == '__main__':
    main(sys.argv[1])
