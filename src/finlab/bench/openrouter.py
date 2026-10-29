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
CAMPAIGN_CAP = Decimal('14.50')
BALANCE_FLOOR = Decimal('0.50')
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
            db.execute('CREATE TABLE IF NOT EXISTS wallet_checkpoints (id INTEGER PRIMARY KEY, attempt_mark INTEGER NOT NULL, spend INTEGER NOT NULL, usage_usd TEXT NOT NULL, receipt_sha256 TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS attempts (id TEXT PRIMARY KEY, model TEXT NOT NULL, run_set TEXT NOT NULL, example TEXT NOT NULL, attempt INTEGER NOT NULL, reserved INTEGER NOT NULL, charge INTEGER, actual_usd TEXT, generation_id TEXT)')
            if 'ordinal' not in {row[1] for row in db.execute('PRAGMA table_info(attempts)')}:
                db.execute('ALTER TABLE attempts ADD COLUMN ordinal INTEGER')
            db.execute('UPDATE attempts SET ordinal=rowid WHERE ordinal IS NULL')
            db.execute('CREATE UNIQUE INDEX IF NOT EXISTS attempts_ordinal ON attempts(ordinal)')
            if 'unknown_upper' not in {row[1] for row in db.execute('PRAGMA table_info(wallet_checkpoints)')}:
                db.execute('ALTER TABLE wallet_checkpoints ADD COLUMN unknown_upper INTEGER')
            for ident,mark,usage in db.execute('SELECT id,attempt_mark,usage_usd FROM wallet_checkpoints WHERE unknown_upper IS NULL').fetchall():
                known=sum((amount(row[0]) for row in db.execute('SELECT actual_usd FROM attempts WHERE ordinal<=? AND actual_usd IS NOT NULL',(mark,))),Decimal(0))
                count=db.execute('SELECT COUNT(*) FROM attempts WHERE ordinal<=?',(mark,)).fetchone()[0]
                upper=max(Decimal(0),amount(usage)-known)+Decimal(count+1)/Decimal(10**9)
                db.execute('UPDATE wallet_checkpoints SET unknown_upper=? WHERE id=?',(units(upper),ident))
            db.commit()
    def reserve(self, model: str, name: str, example: str, attempt: int, value: Decimal, model_cap: Decimal) -> str:
        reservation = units(value)
        with closing(sqlite3.connect(self.path, timeout=30)) as db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT halted FROM control WHERE id=1').fetchone()[0]:
                db.rollback(); raise BudgetExhausted('campaign accounting is halted')
            watermark = db.execute('SELECT attempt_mark,spend,unknown_upper FROM wallet_checkpoints ORDER BY id DESC LIMIT 1').fetchone()
            mark, confirmed, unknown_upper = watermark if watermark else (0,0,0)
            total = confirmed + db.execute('SELECT COALESCE(SUM(COALESCE(charge,reserved)),0) FROM attempts WHERE ordinal>?',(mark,)).fetchone()[0]
            prior_known=db.execute('SELECT COALESCE(SUM(charge),0) FROM attempts WHERE model=? AND ordinal<=? AND actual_usd IS NOT NULL',(model,mark)).fetchone()[0]
            prior_unknown=db.execute('SELECT COALESCE(SUM(reserved),0) FROM attempts WHERE model=? AND ordinal<=? AND actual_usd IS NULL',(model,mark)).fetchone()[0]
            later=db.execute('SELECT COALESCE(SUM(COALESCE(charge,reserved)),0) FROM attempts WHERE model=? AND ordinal>?',(model,mark)).fetchone()[0]
            subtotal=prior_known+min(prior_unknown,unknown_upper)+later
            if total+reservation > units(CAMPAIGN_CAP) or subtotal+reservation > units(model_cap):
                db.rollback(); raise BudgetExhausted('shared campaign or model budget reached')
            key = uuid.uuid4().hex
            ordinal=db.execute('SELECT COALESCE(MAX(ordinal),0)+1 FROM attempts').fetchone()[0]
            db.execute('INSERT INTO attempts(id,model,run_set,example,attempt,reserved,ordinal) VALUES(?,?,?,?,?,?,?)',(key,model,name,example,attempt,reservation,ordinal));db.commit();return key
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
            watermark = db.execute('SELECT attempt_mark FROM wallet_checkpoints ORDER BY id DESC LIMIT 1').fetchone()
            mark = watermark[0] if watermark else 0
            data = db.execute('SELECT model,actual_usd,charge,reserved,ordinal FROM attempts').fetchall()
        result = {}
        for model,actual,charge,reserved,ordinal in data:
            item = result.setdefault(model,{'actual_usd':Decimal(0),'unknown_attempts':0,'held_usd':Decimal(0)})
            if actual is not None:item['actual_usd']+=amount(actual)
            else:
                item['unknown_attempts']+=1
                if ordinal>mark:item['held_usd']+=Decimal(reserved)/SCALE
        return {model:{k:str(v) if isinstance(v,Decimal) else v for k,v in item.items()} for model,item in result.items()}

    def checkpoint_wallet(self, usage: Decimal, expected_attempts: int, receipt_sha256: str) -> None:
        """Replace global exposure for a quiescent prefix with the key's actual debit.

        Original reservations and unknown per-attempt costs remain unchanged. Global admission uses the account watermark; each model also retains
        the full possible unattributed balance (plus a nano-dollar per attempt
        rounding allowance) rather than guessing individual failed-call costs.
        The campaign key started at zero usage, as recorded before inference.
        """
        if list((self.path.parent/'runs').glob('*openrouter*.lock')):
            raise ValueError('wallet reconciliation requires no active API runs')
        with closing(sqlite3.connect(self.path,timeout=30)) as db:
            db.execute('BEGIN IMMEDIATE')
            count,mark=db.execute('SELECT COUNT(*),COALESCE(MAX(ordinal),0) FROM attempts').fetchone()
            if count!=expected_attempts:raise ValueError('accounting changed during wallet reconciliation')
            known=sum((amount(row[0]) for row in db.execute('SELECT actual_usd FROM attempts WHERE actual_usd IS NOT NULL')),Decimal(0))
            rounding=Decimal(count+1)/Decimal(10**9)
            if amount(usage)+rounding<known:raise ValueError('account watermark lags known returned charges')
            previous=db.execute('SELECT spend FROM wallet_checkpoints ORDER BY id DESC LIMIT 1').fetchone()
            # Add a nano-dollar for wallet serialization; never reduce a previous watermark.
            spend=max(units(usage)+1000,previous[0] if previous else 0)
            if spend>units(CAMPAIGN_CAP):raise ValueError('account debit exceeds campaign cap')
            upper=units(max(Decimal(0),amount(usage)-known)+rounding)
            db.execute('INSERT INTO wallet_checkpoints(attempt_mark,spend,usage_usd,receipt_sha256,unknown_upper) VALUES(?,?,?,?,?)',(mark,spend,str(usage),receipt_sha256,upper));db.commit()

    def campaign_summary(self) -> dict:
        with closing(sqlite3.connect(self.path,timeout=30)) as db:
            row=db.execute('SELECT attempt_mark,spend,usage_usd,receipt_sha256 FROM wallet_checkpoints ORDER BY id DESC LIMIT 1').fetchone()
            mark,confirmed,usage,receipt=row if row else (0,0,None,None)
            after=db.execute('SELECT COALESCE(SUM(COALESCE(charge,reserved)),0) FROM attempts WHERE ordinal>?',(mark,)).fetchone()[0]
        return {'admission_exposure_usd':str(Decimal(confirmed+after)/SCALE),
                'last_reconciled_key_usage_usd':usage,'receipt_sha256':receipt}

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
