"""OpenRouter-only credentials, accounting and atomic campaign spend reservations."""
from __future__ import annotations
import asyncio
import sqlite3
import uuid
from contextlib import closing
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
from .common import guard
BASE_URL = 'https://openrouter.ai/api/v1'
SCALE = Decimal(10**12)
class BudgetExhausted(ValueError):
    pass

def validate(config: dict) -> None:
    provider = config.get('provider', {})
    order = provider.get('order', [])
    if (config.get('base_url', '').rstrip('/') != BASE_URL or config.get('adapter') != 'openai'
        or not isinstance(order, list) or len(order) != 1 or not isinstance(order[0], str)
        or provider.get('allow_fallbacks') is not False
        or not isinstance(provider.get('quantizations'), list) or len(provider['quantizations']) != 1):
        raise ValueError('OpenRouter requires one pinned provider/quantization and no fallback')
    maximum = provider.get('max_price', {})
    if (amount(maximum.get('prompt')) > amount(config['input_price'])
        or amount(maximum.get('completion')) > amount(config['output_price'])
        or amount(maximum.get('request')) != 0 or amount(config['model_cap_usd']) <= 0):
        raise ValueError('OpenRouter requires verified token-price bounds and a positive model cap')


def credential(config: dict) -> str:
    """Read only into request memory; never include credentials in artifacts/errors."""
    import os
    path = config.get('_key_file')
    try:
        if path:
            p = Path(path)
            if p.stat().st_size > 4096: raise ValueError()
            value = p.read_text(encoding='utf-8-sig').strip()
        else: value = os.environ.get(config.get('key_env', ''), '')
        if not value or any(c.isspace() for c in value): raise ValueError()
        return value
    except (OSError, ValueError):
        raise ValueError('OpenRouter credential unavailable or invalid') from None

def amount(value: object) -> Decimal:
    result = Decimal(str(value))
    if not result.is_finite() or result < 0: raise ValueError('invalid monetary accounting value')
    return result

def units(value: object) -> int:
    return int((amount(value) * SCALE).to_integral_value(rounding=ROUND_CEILING))

class Budget:
    """SQLite transactions coordinate all model/set processes, including unknown charges."""
    def __init__(self, root: Path):
        self.path = guard(root/'openrouter-budget.sqlite')
        with closing(sqlite3.connect(self.path, timeout=30)) as db:
            db.execute('PRAGMA journal_mode=WAL')
            db.execute('CREATE TABLE IF NOT EXISTS control (id INTEGER PRIMARY KEY, halted INTEGER NOT NULL)')
            db.execute('INSERT OR IGNORE INTO control(id,halted) VALUES(1,0)')
            db.execute('CREATE TABLE IF NOT EXISTS attempts (id TEXT PRIMARY KEY, model TEXT NOT NULL, run_set TEXT NOT NULL, example TEXT NOT NULL, attempt INTEGER NOT NULL, reserved INTEGER NOT NULL, charge INTEGER, actual_usd TEXT, generation_id TEXT)')
            db.commit()
    def reserve(self, model: str, name: str, example: str, attempt: int, value: Decimal, model_cap: Decimal) -> str:
        reservation = units(value)
        with closing(sqlite3.connect(self.path, timeout=30)) as db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT halted FROM control WHERE id=1').fetchone()[0]:
                db.rollback(); raise BudgetExhausted('campaign accounting is halted')
            total = db.execute('SELECT COALESCE(SUM(COALESCE(charge,reserved)),0) FROM attempts').fetchone()[0]
            subtotal = db.execute('SELECT COALESCE(SUM(COALESCE(charge,reserved)),0) FROM attempts WHERE model=?',(model,)).fetchone()[0]
            if total+reservation > units('9') or subtotal+reservation > units(model_cap):
                db.rollback(); raise BudgetExhausted('shared campaign or model budget reached')
            key = uuid.uuid4().hex
            db.execute('INSERT INTO attempts(id,model,run_set,example,attempt,reserved) VALUES(?,?,?,?,?,?)',(key,model,name,example,attempt,reservation));db.commit();return key
    def settle(self, key: str, cost: str | None, generation: str | None) -> None:
        with closing(sqlite3.connect(self.path, timeout=30)) as db:
            db.execute('BEGIN IMMEDIATE')
            previous = db.execute('SELECT reserved FROM attempts WHERE id=?',(key,)).fetchone()
            if previous is None: raise ValueError('unknown accounting reservation')
            charge = units(cost) if cost is not None else None
            db.execute('UPDATE attempts SET charge=?,actual_usd=?,generation_id=? WHERE id=?',(charge,str(amount(cost)) if cost is not None else None,generation,key))
            if charge is not None and charge > previous[0]: db.execute('UPDATE control SET halted=1 WHERE id=1')
            db.commit()
            if charge is not None and charge > previous[0]:raise RuntimeError('provider charge exceeded conservative reservation; campaign halted')
    def summary(self) -> dict:
        with closing(sqlite3.connect(self.path, timeout=30)) as db:
            data = db.execute('SELECT model,actual_usd,charge,reserved FROM attempts').fetchall()
        result = {}
        for model,actual,charge,reserved in data:
            item = result.setdefault(model,{'actual_usd':Decimal(0),'unknown_attempts':0,'held_usd':Decimal(0)})
            if actual is not None:item['actual_usd']+=amount(actual)
            else:item['unknown_attempts']+=1;item['held_usd']+=Decimal(reserved)/SCALE
        return {model:{k:str(v) if isinstance(v,Decimal) else v for k,v in item.items()} for model,item in result.items()}

async def key_balance(client: object, config: dict) -> Decimal:
    response = await client.get(BASE_URL+'/key',headers={'Authorization':'Bearer '+credential(config)})
    if response.status_code != 200:raise ValueError('OpenRouter key balance check failed')
    return amount(response.json(parse_float=Decimal)['data']['limit_remaining'])

async def accounting(client: object, config: dict, data: dict) -> dict:
    usage = data.get('usage') or {}; cost = usage.get('cost'); generation = data.get('id')
    if cost is None and isinstance(generation,str) and len(generation)<200:
        for attempt in range(3):
            import httpx
            try:
                response = await client.get(BASE_URL+'/generation',params={'id':generation},headers={'Authorization':'Bearer '+credential(config)})
            except httpx.HTTPError:
                await asyncio.sleep(.5*(attempt+1)); continue
            if response.status_code==200:
                cost=response.json(parse_float=Decimal).get('data',{}).get('total_cost')
                if cost is not None:break
            elif response.status_code not in (404,429):break
            await asyncio.sleep(.5*(attempt+1))
    prompt_details=usage.get('prompt_tokens_details') or {};completion_details=usage.get('completion_tokens_details') or {}
    return {'api_cost_usd':str(amount(cost)) if cost is not None else None,'generation_id':generation,
            'cached_tokens':prompt_details.get('cached_tokens'),'cache_write_tokens':prompt_details.get('cache_write_tokens'),
            'reasoning_tokens':completion_details.get('reasoning_tokens'),'served_provider':data.get('provider')}
