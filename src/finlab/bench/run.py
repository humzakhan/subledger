"""Bounded HTTP adapters, durable budget reservation, resumable runs."""
from __future__ import annotations

import asyncio
import ipaddress
import json
import math
import os
import platform
import re
import random
import time
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

from .output import extract
from .common import DEFAULT, SEED, dump, guard, read, rows, sha, verify, select_rows


def local_url(url: str) -> bool:
    host = urlparse(url).hostname or ''
    if host == 'localhost': return True
    try: return ipaddress.ip_address(host).is_loopback
    except ValueError: return False


def messages(pack: dict, row: dict) -> list[dict]:
    system = pack['cat_system'] if 'l2' in row['gold'] else pack['system'] + '\nOutput JSON schema: ' + json.dumps(pack['schema'])
    result = [{'role':'system','content':system}]
    for example in pack['cat_few_shot' if 'l2' in row['gold'] else 'few_shot']:
        result.extend([{'role':'user','content':example['input']},
                       {'role':'assistant','content':json.dumps(example['gold'])}])
    result.append({'role':'user','content':row['input']})
    return result


def _retry_delay(value: str, attempt: int, limited: bool = False) -> float:
    fallback = (10 if limited else 1) * 2**attempt
    try:
        delay = float(value)
        if not math.isfinite(delay): raise ValueError()
    except ValueError:
        try:
            from email.utils import parsedate_to_datetime
            reset = parsedate_to_datetime(value)
            if reset.tzinfo is None: raise ValueError()
            delay = max(0, reset.timestamp()-time.time())
        except (TypeError, ValueError, OverflowError): delay = fallback
    return min(3600, max(2**attempt, delay))


async def request(client: object, config: dict, msgs: list, schema: dict) -> dict:
    import httpx
    headers = {}
    router = config.get('openrouter', False)
    if router:
        from .openrouter import BASE_URL, credential
        if config['base_url'].rstrip('/') != BASE_URL: raise ValueError('invalid OpenRouter base URL')
        key = credential(config)
    else:
        key = os.environ.get(config.get('key_env',''), '')
    if not local_url(config['base_url']) and not key:
        raise ValueError('configured API key environment variable is missing')
    mode = config.get('output_mode','prompt')
    if config['adapter'] == 'anthropic':
        headers = {'x-api-key':key,'anthropic-version':'2023-06-01'}
        body = {'model':config['model'],'system':msgs[0]['content'],'messages':msgs[1:],
                'max_tokens':config['max_output_tokens'],'temperature':0}
        endpoint = '/messages'
        # Anthropic does not expose a sampling seed; record this limitation.
    else:
        if key: headers['Authorization'] = 'Bearer '+key
        body = {'model':config['model'],'messages':msgs,'temperature':0,'seed':SEED,
                'max_tokens':config['max_output_tokens']}
        if router:
            if not config.get('seed_supported', True): body.pop('seed', None)
            body['provider'] = config['provider']
            body['reasoning'] = config['reasoning']
            body['usage'] = {'include': True}
            body['session_id'] = 'finlab-bench-v1-'+config['model']
            if config.get('explicit_cache'):
                body['messages'] = [dict(m) for m in msgs]
                body['messages'][0]['content'] = [{'type':'text','text':msgs[0]['content'],'cache_control':{'type':'ephemeral'}}]
                if config.get('cache_shared_fewshot') and len(msgs)>2:
                    boundary=len(msgs)-2
                    body['messages'][boundary]['content'] = [{'type':'text','text':msgs[boundary]['content'],'cache_control':{'type':'ephemeral'}}]
        if local_url(config['base_url']):
            # Explicit local template policy is included in the stable run identity.
            if 'chat_template_kwargs' in config:
                body['chat_template_kwargs'] = config['chat_template_kwargs']
            if 'reasoning_effort' in config:
                body['reasoning_effort'] = config['reasoning_effort']
        if mode == 'json_schema':
            body['response_format'] = {'type':'json_schema','json_schema':{'name':'statement','schema':schema,'strict':True}}
        endpoint = '/chat/completions'
    response = await client.post(config['base_url'].rstrip('/')+endpoint, json=body, headers=headers)
    response.raise_for_status()
    data = response.json(parse_float=Decimal)
    billing = {}
    if router:
        from .openrouter import accounting
        billing = await accounting(client, config, data)
    if config['adapter'] == 'anthropic':
        content = ''.join(c.get('text','') for c in data['content'])
        ti, to = data['usage']['input_tokens'], data['usage']['output_tokens']
    else:
        content = (data.get('choices') or [{}])[0].get('message', {}).get('content')
        ti, to = data.get('usage', {}).get('prompt_tokens'), data.get('usage', {}).get('completion_tokens')
    finish = data.get('stop_reason') if config['adapter']=='anthropic' else (data.get('choices') or [{}])[0].get('finish_reason')
    invalid_content = content is not None and not isinstance(content, str)
    if invalid_content: content = None
    return {**extract(content or ''), 'finish_reason':finish,'raw_output':content,'tokens_in':ti,'tokens_out':to,
            'mode':mode,'ttft_s':None,'seed_supported':config.get('seed_supported', config['adapter']!='anthropic'), **billing,
            'transport_error': bool(router and (not data.get('choices') or invalid_content))}


def _identity_config(config: dict, name: str) -> dict:
    # Adding another set must not invalidate an already completed run.
    result = {k:v for k,v in config.items() if k not in ('server_pid','model_file','key_env','base_url','stop_before_epoch','_key_file','subsets')}
    selected = config.get('subsets', {}).get(name)
    if selected is not None: result['subsets'] = {name:selected}
    return result


async def execute(model: str, name: str, root: Path, registry: Path, cap: str,
                  concurrency: int | None, limit: int | None, stub: bool, retry_errors: bool = False, key_file: Path | None = None, min_interval_s: float = 0) -> dict:
    import httpx
    import yaml
    verify(root)
    from .score import sanity
    endpoints = sanity(root)
    if not endpoints['accuracy_endpoints_pass']: raise ValueError('sanity endpoints failed')
    if name not in ('core300','full','cat'): raise ValueError('unknown set')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,100}', model): raise ValueError('unsafe model id')
    config = {'adapter':'stub','base_url':'http://127.0.0.1','input_price':0,'output_price':0,
              'max_output_tokens':8192,'max_input_tokens':32768} if stub else yaml.safe_load(registry.read_text(encoding='utf-8-sig'))['models'][model]
    if key_file is not None: config['_key_file'] = str(key_file)
    if not stub and not config.get('verified'): raise ValueError('model registry entry is unverified')
    if not stub and config.get('lora_file'):
        if not local_url(config['base_url']) or not config.get('lora_sha256') or sha(Path(config['lora_file'])) != config['lora_sha256']:
            raise ValueError('local LoRA artifact hash required')
    if not stub and config['adapter'] not in ('openai','anthropic'): raise ValueError('unknown adapter')
    if config.get('output_mode','prompt') not in ('prompt','json_schema'): raise ValueError('unknown output mode')
    if config.get('adapter')=='anthropic' and config.get('output_mode','prompt')!='prompt': raise ValueError('Anthropic requires prompt mode')
    if limit is not None and limit < 1: raise ValueError('limit must be positive')
    if not isinstance(min_interval_s, (int,float)) or not math.isfinite(min_interval_s) or not 0 <= min_interval_s <= 60:
        raise ValueError('request spacing must be finite and in 0..60 seconds')
    selected_data, _ = select_rows(root, name, config)
    stop_before = config.get('stop_before_epoch')
    if stop_before is not None and (
        not isinstance(stop_before, (int, float)) or not math.isfinite(stop_before)
        or stop_before <= 0 or not local_url(config['base_url'])
    ):
        raise ValueError('scheduling deadline must be a finite positive local timestamp')
    local = local_url(config['base_url'])
    timeout_s = config.get('request_timeout_s', 600 if config.get('openrouter') else 180)
    if not isinstance(timeout_s, int) or not 1 <= timeout_s <= 1800:
        raise ValueError('request timeout must be an integer in 1..1800 seconds')
    if not local and not config.get('openrouter') and timeout_s != 180:
        raise ValueError('custom timeouts are local-only')
    if not local:
        guard(root/name)
        if urlparse(config['base_url']).scheme != 'https': raise ValueError('cloud endpoints require HTTPS')
    workers = concurrency if concurrency is not None else (1 if local else 4)
    if not 1 <= workers <= 16: raise ValueError('concurrency must be 1..16')
    cap_value = Decimal(cap)
    prices = [Decimal(str(config[k])) for k in ('input_price','output_price')]
    if not cap_value.is_finite() or cap_value < 0 or any(not p.is_finite() or p<0 for p in prices):
        raise ValueError('finite nonnegative cap and prices required')
    if not 1 <= config['max_output_tokens'] <= 65536 or not 1 <= config['max_input_tokens'] <= 262144:
        raise ValueError('token limits outside allowed bounds')
    run_dir = guard(root/'runs')
    run_dir.mkdir(exist_ok=True)
    path = guard(run_dir/f'{model}-{name}.jsonl')
    lock_path = guard(run_dir/f'{model}-{name}.lock')
    # Exclusive creation prevents competing coordinators. A crash leaves a lock for operator review.
    fd = os.open(lock_path, os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.close(fd)
    try:
        pack = read(root/'prompt.json')
        identity = {'model':model,'set':name,'extractor_version':'bench-json-1','prompt_assembly_version':'bench-prompt-2','config':_identity_config(config,name),'python':platform.python_version(),
                    'platform':platform.platform(),'manifest_sha256':sha(root/'manifest.json'),
                    'stub':stub,'seed':SEED,'temperature':0,'runtime_version':config.get('runtime_version'),
                    'quantization':config.get('quantization'),'model_sha256':None}
        if local and not stub:
            if not isinstance(config.get('server_pid'),int) or config['server_pid']<=0: raise ValueError('local server PID required')
            if config.get('runtime_version') in (None,'TODO') or config.get('quantization') in (None,'TODO'): raise ValueError('local runtime and quantization required')
            model_path = Path(config['model_file'])
            identity['model_sha256'] = sha(model_path)
        meta = guard(run_dir/f'{model}-{name}.meta.json')
        dump(guard(run_dir/f'{model}-{name}.session.json'), {'min_interval_s':min_interval_s,'http_timeout_s':timeout_s,'concurrency':workers,'campaign_model_cap_usd':str(cap_value) if config.get('openrouter') else None,'stop_before_epoch':config.get('stop_before_epoch'),'server_pid':config.get('server_pid'),'base_url':config['base_url'],'model_file':config.get('model_file'),'key_env':config.get('key_env')})
        if meta.exists():
            previous=read(meta)
            previous['config']=_identity_config(previous['config'],name)
            if previous!=identity: raise ValueError('resume identity changed; use another model id')
        dump(meta,identity)
        done = {r['id'] for r in rows(path) if not (retry_errors and r.get('error'))} if path.exists() else set()
        ledger = guard(run_dir/f'{model}-{name}.cost.jsonl')
        # Reservations are conservative and persist across crashes/retries. Never refund unknown usage.
        spent = sum((Decimal(r['reserved_usd']) for r in rows(ledger)), Decimal('0')) if ledger.exists() else Decimal('0')
        router = config.get('openrouter', False)
        campaign = None
        if router:
            from .openrouter import Budget, BASE_URL, validate
            validate(config)
            if config['base_url'].rstrip('/') != BASE_URL: raise ValueError('invalid OpenRouter base URL')
            campaign = Budget(root)
        current_interval = float(min_interval_s)
        last_request = 0.0
        rate_lock = asyncio.Lock()
        budget_stop = asyncio.Event()
        budget_lock = asyncio.Lock()
        output_lock = asyncio.Lock()
        queue = asyncio.Queue(maxsize=workers*2)
        count = 0

        async def worker(client: httpx.AsyncClient) -> None:
            nonlocal spent,count,last_request
            while True:
                row = await queue.get()
                if row is None: return
                if budget_stop.is_set(): continue
                msgs = messages(pack,row)
                # UTF-8 byte count is a conservative upper bound for supported byte-tokenizers.
                prompt_bound = sum(len(m['content'].encode())+32 for m in msgs)
                if config.get('output_mode')=='json_schema':
                    schema = pack['cat_schema'] if name=='cat' else pack['schema']
                    prompt_bound += len(json.dumps(schema).encode())+128
                reserve = (Decimal(prompt_bound)*prices[0]+Decimal(config['max_output_tokens'])*prices[1])/Decimal(1_000_000)
                if router:
                    input_bound = max(prices[0], Decimal(str(config.get('cache_write_price', prices[0]))))
                    reserve = ((Decimal(prompt_bound)+1024)*input_bound+(Decimal(config['max_output_tokens'])+1024)*prices[1])/Decimal(1_000_000)
                if prompt_bound>config['max_input_tokens']:
                    raise ValueError('input exceeds reserved token bound')
                start = time.perf_counter()
                attempts = []
                result = {}
                for attempt in range(3):
                    if current_interval > 0:
                        async with rate_lock:
                            await asyncio.sleep(max(0,last_request+current_interval-time.monotonic()))
                            last_request=time.monotonic()
                    reservation_id = None
                    async with budget_lock:
                        if campaign is not None:
                            from .openrouter import BudgetExhausted
                            try:
                                reservation_id = campaign.reserve(model,name,row['id'],attempt,reserve,cap_value)
                            except BudgetExhausted:
                                budget_stop.set(); break
                        elif spent+reserve > cap_value: raise ValueError('hard run budget exhausted before call')
                        spent += reserve
                        with ledger.open('a',encoding='utf-8') as out:
                            out.write(json.dumps({'id':row['id'],'attempt':attempt,'reserved_usd':str(reserve),'reservation_id':reservation_id,'prompt_token_bound':prompt_bound})+'\n')
                            out.flush(); os.fsync(out.fileno())
                    tick = time.perf_counter()
                    try:
                        result = {**extract(json.dumps(row['gold'])), 'finish_reason':'stop','tokens_in':0,'tokens_out':0,'mode':'stub',
                                  'ttft_s':None} if stub else await request(client,config,msgs,pack['cat_schema'] if name=='cat' else pack['schema'])
                        if campaign is not None:
                            cost = Decimal(result['api_cost_usd']) if result.get('api_cost_usd') is not None else None
                            campaign.settle(reservation_id,result.get('api_cost_usd'),result.get('generation_id'))
                            if cost is None: budget_stop.set()
                        else:
                            cost = (Decimal(result['tokens_in'])*prices[0]+Decimal(result['tokens_out'])*prices[1])/Decimal(1_000_000)
                        result['request_spacing_s']=current_interval
                        attempts.append({'attempt':attempt,'cost_usd':str(cost) if cost is not None else None,'status':'ok','latency_s':time.perf_counter()-tick})
                        break
                    except httpx.HTTPStatusError as exc:
                        if 400 <= exc.response.status_code < 500 and exc.response.status_code != 429:
                            raise ValueError('non-retryable HTTP client error; run aborted') from None
                        delay = _retry_delay(exc.response.headers.get('Retry-After',''), attempt, exc.response.status_code==429)
                        attempts.append({'attempt':attempt,'cost_usd':None,'status':'failed_reserved','http_status':exc.response.status_code,'retry_delay_s':delay if attempt<2 else None,'latency_s':time.perf_counter()-tick})
                        if attempt<2: await asyncio.sleep(delay)
                    except (httpx.HTTPError,KeyError,ValueError,TypeError) as exc:
                        attempts.append({'attempt':attempt,'cost_usd':None,'status':'failed_reserved','error_type':type(exc).__name__,'latency_s':time.perf_counter()-tick})
                        if attempt<2: await asyncio.sleep(2**attempt)
                if not attempts: continue
                record = {'id':row['id'],'model':model,'set':name,'prediction':{},'cost_usd':'0',**result,
                          'latency_s':time.perf_counter()-start,'attempts':attempts,'error':not bool(result) or bool(result.get('transport_error')),
                          'reserved_usd':str(reserve*len(attempts))}
                record['cost_usd'] = str(sum((Decimal(a['cost_usd']) if a['cost_usd'] is not None else reserve for a in attempts),Decimal('0')))
                if campaign is not None and any(a['cost_usd'] is None for a in attempts): record['cost_usd'] = None
                record['cost_source'] = 'openrouter_actual' if router else 'token_rate_estimate'
                async with output_lock:
                    with path.open('a',encoding='utf-8') as out:
                        out.write(json.dumps(record,ensure_ascii=False)+'\n'); out.flush(); os.fsync(out.fileno())
                    count += 1

        async def producer() -> None:
            selected = 0
            source = iter(selected_data)
            if 'run_order_seed' in config and name not in config.get('subsets', {}):
                # Sets are frozen and bounded (at most 5,000 benchmark examples).
                source = list(source)
                random.Random(config['run_order_seed']).shuffle(source)
            for row in source:
                if budget_stop.is_set() or (stop_before is not None and time.time() >= stop_before): break
                if row['id'] in done: continue
                if limit is not None and selected>=limit: break
                await queue.put(row); selected += 1
            for _ in range(workers): await queue.put(None)

        from .resources import Sampler
        sampler = Sampler(config.get('server_pid')) if local and not stub else None
        if sampler: sampler.start()
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(timeout_s), follow_redirects=False) as client:
                if campaign is not None:
                    from .openrouter import key_balance, BALANCE_FLOOR
                    if await key_balance(client, config) < BALANCE_FLOOR:
                        raise ValueError('OpenRouter remaining key limit is below the campaign balance floor')
                async with asyncio.TaskGroup() as group:
                    group.create_task(producer())
                    for _ in range(workers): group.create_task(worker(client))
        finally:
            if sampler: dump(guard(run_dir/f'{model}-{name}.resources.json'),sampler.finish())
        return {'completed':count,'path':str(path),'reserved_usd':str(spent),'stub':stub}
    finally:
        lock_path.unlink()


def run(model: str, name: str, root: Path = DEFAULT, registry: Path = Path('bench/models.yaml'),
        cap: str = '1', concurrency: int | None = None, limit: int | None = None,
        stub: bool = False, retry_errors: bool = False, key_file: Path | None = None, min_interval_s: float = 0) -> dict:
    return asyncio.run(execute(model,name,root,registry,cap,concurrency,limit,stub,retry_errors,key_file,min_interval_s))
