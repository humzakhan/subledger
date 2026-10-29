"""Repair only the registered pilot from hash-verified fictional checkpoints.

No original/private paths are read. Financial repricing uses the existing ledger
contract. Source checkpoints are never modified. Writes are confined to pilot.
"""
from __future__ import annotations
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import cProfile
import hashlib,json,pickle,random,re,shutil,time
from collections import Counter,defaultdict
from dataclasses import replace
from datetime import date,timedelta
from decimal import Decimal
from pathlib import Path
import v32_world
import v34_world
import v34_descriptors as descriptors
from v32_recipe import eligible_links
from v34_pilot_tasks import raw_row,transfer_candidate

DATA=Path('/mnt/f/projects/finance-models-data/synthetic')
BASE=DATA/'v3.2-full'
ROOT=DATA/'v3.4-full/batches/pilot-001'
CACHE=DATA/'.v3.2-full-checkpoints/world-52e5e4973e-07959d1fbe-366ef9b719-a3285cf92d-abd69af53f-7a245efe6f-fcce521f93'

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')

def load(hid):
    paths=list(CACHE.glob('group-*/'+hid+'.pickle'))
    if len(paths)!=1: raise ValueError('checkpoint identity missing')
    path=paths[0];receipt=read(path.with_suffix('.json'))
    if receipt['sha256']!=sha(path): raise ValueError('checkpoint hash mismatch')
    with path.open('rb') as stream: house=pickle.load(stream)
    if house.hid!=hid: raise ValueError('checkpoint household mismatch')
    house.__class__=v34_world.Household
    return house,{'path':str(path.relative_to(DATA)), 'sha256':sha(path)}

def repair(h,seed):
    changes=Counter()
    # Correct institution address geography while retaining frozen bank identity.
    for a in h.accounts:
        inst=a['institution']
        if h.region=='ca' and inst.get('region_code') not in {'AB','BC','MB','NB','NL','NS','NT','NU','ON','PE','QC','SK','YT'}:
            inst.update(address='PO BOX 100', postal='H2Y 1C6' if h.assignment['language']=='FR' else 'M5V 2T6', city='MONTRÉAL' if h.assignment['language']=='FR' else 'TORONTO',region_code='QC' if h.assignment['language']=='FR' else 'ON')
            changes['institution_address']+=1
        digits=re.sub(r'\D','',a['account_number'])
        if a['product']=='credit_card' and len(digits)==16:
            a['account_number']='**** **** **** '+digits[-4:]; changes['card_mask']+=1
    catalogue,_=descriptors.heldout_catalogue(seed,h.spec['split'])
    mapping={m.merchant_id:replace(m,minimum_visible=len(m.clean_name)) for m in catalogue}
    h.merchants=[mapping.get(m.merchant_id,m) for m in h.merchants]
    h.merchant_by_id={m.merchant_id:m for m in h.merchants}
    for r in h.rows:
        old=r['description']; merchant=h.merchant_by_id.get(r.get('merchant_id'))
        if merchant is None and r['kind'] in ('purchase','refund','chargeback'):
            # Injected edge rows bypassed the merchant-ID path in v3.2. Give the
            # fictional repair a stable in-split identity before wording it.
            category = r.get('category_seed') or 'shopping_retail'
            candidates = sorted((m for m in h.merchants if m.category_seed == category), key=lambda m: m.merchant_id)
            if not candidates:
                raise ValueError('fixture merchant category has no authored identity')
            related = [link for link in h.links if r['id'] in link['txn_ids'] and link['kind'] == 'refund']
            anchor = min(related[0]['txn_ids']) if related else r['id']
            merchant = candidates[v32_world.seed_for(seed, anchor, 'fixture-merchant') % len(candidates)]
            r['merchant_id'] = merchant.merchant_id
        if merchant and r['kind'] in ('purchase','refund','chargeback'):
            account=next(a for a in h.accounts if a['id']==r['account'])
            if r['kind']=='purchase':
                r['description']=descriptors.descriptor(merchant,random.Random(v32_world.seed_for(seed,r['id'],'v33-descriptor')),{'currency':r['currency'],'language':h.assignment['language']})
            else:
                r['description']=('RETOUR ' if h.assignment['language']=='FR' else 'REFUND ')+merchant.clean_name
        # Recurring bank-authored text also passed through the legacy surface
        # sampler. Regenerate whole semantic phrases rather than repair fragments.
        phrases = {'housing': 'RENT PROPERTY MANAGEMENT', 'utilities': 'RIVER ENERGY BILL PAYMENT',
                   'subscription': 'CLOUDLARK SOFTWARE SUBSCRIPTION', 'payroll': 'PAYROLL DIRECT DEPOSIT',
                   'fee': 'ACCOUNT SERVICES FEE', 'fee_fx': 'FOREIGN EXCHANGE SERVICES FEE',
                   'nsf': 'ACCOUNT SERVICES FEE', 'reversal': 'ACCOUNT SERVICES REVERSAL',
                   'zero': 'ACCOUNT SERVICES ADJUSTMENT', 'balance_transfer': 'BALANCE TRANSFER',
                   'cash': 'ATM WITHDRAWAL', 'cash_withdrawal': 'ATM WITHDRAWAL'}
        if r['kind'] in phrases:
            r['description'] = phrases[r['kind']]
        if r['kind'] in ('transfer','fx_transfer','third_party_transfer'):
            credit=Decimal(r['amount'])>0
            r['description']=('VIREMENT DEPUIS COMPTE' if credit else 'VIREMENT VERS COMPTE') if h.assignment['language']=='FR' else ('TRANSFER FROM OWN ACCOUNT' if credit else 'TRANSFER TO OWN ACCOUNT')
        changes['descriptions']+=r['description']!=old
    # Collapse gratuitous tranches. A seeded 3% of eligible schedules retain two
    # separately posted instructions at least seven calendar days apart.
    groups=defaultdict(list)
    for link in h.links:
        if int(link.get('installments','1'))>1: groups[(link['txn_ids'][1].split('-t')[0],link.get('intended_account'),link.get('statement_cycle_id'))].append(link)
    index={r['id']:r for r in h.rows};remove_rows=set();remove_links=set()
    for key,links in groups.items():
        links.sort(key=lambda l:int(l['installment']))
        keep=links[-1]
        for side in (0,1):
            row=index[keep['txn_ids'][side]]
            row['amount']=str(sum((Decimal(index[l['txn_ids'][side]]['amount']) for l in links),Decimal(0)))
        keep.update(installment='1',installments='1')
        for link in links[:-1]:
            remove_links.add(link['id']);remove_rows.update(link['txn_ids'])
        changes['collapsed_installment_schedules']+=1
    h.rows=[r for r in h.rows if r['id'] not in remove_rows]
    h.links=[l for l in h.links if l['id'] not in remove_links]
    for row in h.rows: row['link_ids']=[lid for lid in row['link_ids'] if lid not in remove_links]
    # Interest is charged at the billing close rather than an unrelated calendar
    # month end. Existing actual/365 and grace/payment rules remain code owned.
    accounts={a['id']:a for a in h.accounts}
    for aid,a in accounts.items():
        if a['product'] not in v32_world.DEBT: continue
        events=[r for r in h.rows if r['account']==aid and r['kind']=='interest']
        next_id=1+max(int(r['id'].rsplit('-t',1)[1]) for r in h.rows)
        h.rows=[r for r in h.rows if not (r['account']==aid and r['kind']=='interest')]
        cuts=sorted([c for c in h.cuts if c['account']==aid and not c['duplicate'] and not c['overlap']],key=lambda c:c['period_end'])
        posted=set()
        for cut in cuts:
            close=cut['period_end']
            if close in posted or 'STMT-ZERO' in cut['edge_ids']:continue
            event=h.add(a,date.fromisoformat(close),'-1','interest','INTEREST CHARGED',('EVENT-INTEREST-CHARGED',),category_seed='fees_interest',interest_basis='0',interest_apr=a['apr'])
            event.update(id=f'{h.hid}-t{next_id:07d}',post_date=close,trans_date=close)
            next_id+=1;posted.add(close)
        changes['interest_billing_dates']+=len(posted)
    h.matcher_pairs=[]
    h._reprice_final_cashflow(drop_zero=True)
    # Remove inert accounts left by zero-activity calibrated generator slots.
    active={r['account'] for r in h.rows};empty=[a for a in h.accounts if a['id'] not in active]
    removed=[{'account':a['id'],'cause':'generator slot with no posted activity over its entire declared life','opening_carried':a['opening']} for a in empty]
    if empty:
        removed_ids={a['id'] for a in empty}
        h.accounts=[a for a in h.accounts if a['id'] not in removed_ids]
        h.cuts=[c for c in h.cuts if c['account'] not in removed_ids]
        if h.calibrated_account_id in removed_ids:
            h.profile=None;h.calibrated_account_id=None;h.spec['profile_source']='prior:removed-empty-artifact'
        changes['empty_accounts_removed']=len(empty)
    h.finalize()
    # Record actual availability; never fabricate matcher links to satisfy a gate.
    h.matcher_pairs=[]
    h.matcher_examples()
    v32_world.gate_inputs.decorate_rows(h)
    return dict(changes),removed

def main():
    if (ROOT/'reports/v33_results.json').exists() and read(ROOT/'reports/v33_results.json').get('all_automated_gates_pass'):raise SystemExit('Passing pilot is frozen; register a new batch.')
    registration=read(ROOT/'registration.json'); ids=set(registration['households']);plan=read(BASE/'plan.json')
    plan['households']=[s for s in plan['households'] if s['hid'] in ids]
    plan['requested_households']=len(ids)
    plan['target_transactions']=sum(1 for hid in ids for _ in (BASE/'households'/hid/'ledger.jsonl').open())
    plan['frozen_household_selection']=plan['households']
    plan['household_acceptance']={'accepted':len(ids),'rejected':[],'pass':True,'scope':'registered pilot only'}
    plan['documents']=[d for d in plan['documents'] if d['household'] in ids]
    plan['account_assignments']=[a for a in plan['account_assignments'] if a['household'] in ids]
    selected={d['id'] for d in plan['documents']}
    plan['render_pdf_ids']=[i for i in plan['render_pdf_ids'] if i in selected]
    plan.update(version='v3.4-pilot-001',incremental_base_plan_sha256=sha(BASE/'plan.json'))
    receipts={};removed=[];live_accounts=set();live_cuts=set()
    stage=ROOT/('world-staging-'+str(time.time_ns()))
    stage.mkdir(exist_ok=True)
    for hid in sorted(ids):
        h,source=load(hid)
        changes,empty=repair(h,plan['seed'])
        removed.extend({'household':hid,**e} for e in empty)
        live_accounts.update(a['id'] for a in h.accounts)
        live_cuts.update(c['id'] for c in h.cuts if not c['withheld'] and not c.get('component_only'))
        # Temporary source-independent identity replaced by final plan binding below.
        h.write(stage,'pending-final-plan')
        receipts[hid]={'source':source,'changes':changes,'genuine_link_count':eligible_links(h)}
        print(json.dumps({'household':hid,'changes':changes,'genuine_links':receipts[hid]['genuine_link_count']}),flush=True)
    plan['documents']=[d for d in plan['documents'] if d['id'] in live_cuts]
    plan['account_assignments']=[a for a in plan['account_assignments'] if a['id'] in live_accounts]
    plan['render_pdf_ids']=[i for i in plan['render_pdf_ids'] if i in live_cuts]
    dump(ROOT/'plan.json',plan);digest=sha(ROOT/'plan.json')
    for path in stage.glob('statements/*/*.truth.json'):
        t=read(path);t['plan_sha256']=digest;dump(ROOT/path.relative_to(stage),t)
    for path in stage.glob('households/*/*'):
        if path.name=='world.json':
            obj=read(path);obj['plan_sha256']=digest;dump(ROOT/path.relative_to(stage),obj)
        else:
            dest=ROOT/path.relative_to(stage);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
    shutil.copy2(BASE/'edge_cases.yaml',ROOT/'edge_cases.yaml')
    dump(ROOT/'build_summary.json',{'households':len(ids),'accepted':len(ids),'transactions':sum(1 for p in (ROOT/'households').glob('*/ledger.jsonl') for _ in p.open())})
    dump(ROOT/'build_receipt.json',{'schema':'v33-incremental-world-1','plan_sha256':digest,'households':receipts})
    dump(ROOT/'reports/empty_accounts.json',{'removed':len(removed),'accounts':removed})
    dump(ROOT/'reports/world_repairs.json',{'households':receipts,'source_base_read_only':True,'private_paths_read':0})

if __name__=='__main__':main()
