"""Repair concrete pilot gate findings without rebuilding the whole pilot."""
from __future__ import annotations
from v33_batch_world import *
import v32_realism_gates as gates

def main():
    if (ROOT/'reports/v33_results.json').exists() and read(ROOT/'reports/v33_results.json').get('all_automated_gates_pass'):raise SystemExit('Passing pilot is frozen; register a new batch.')
    plan=read(ROOT/'plan.json');digest=sha(ROOT/'plan.json');stage=ROOT/('world-followup-'+str(time.time_ns()));stage.mkdir()
    changes={}
    for spec in plan['households']:
        hid=spec['hid'];hp=ROOT/'households'/hid
        h,source=load(hid);w=read(hp/'world.json')
        h.accounts=w['accounts'];h.spec['profile_source']=w['profile_source']
        if h.calibrated_account_id not in {a['id'] for a in h.accounts}:h.profile=None;h.calibrated_account_id=None
        h.rows=[json.loads(line) for line in (hp/'ledger.jsonl').read_text().splitlines()]
        h.links=[json.loads(line) for line in (hp/'links.jsonl').read_text().splitlines()]
        h.cuts=[json.loads(line) for line in (hp/'cuts.jsonl').read_text().splitlines()]
        h.merchants=[descriptors.Merchant(**m) for m in w['merchants']]
        fixes=Counter();mapping={}
        for m in h.merchants:
            if any(descriptors._has_repeated_8gram(prefix+m.clean_name) for prefix in ('','REFUND ','RETOUR ')):
                words=m.clean_name.split();brand=max(words[:2],key=len)
                noun=descriptors.CATEGORY_NAMES[m.category_seed]
                name=f'{brand} {noun} STORE {1000+v32_world.seed_for(m.merchant_id,"branch")%9000}'
                mapping[m.merchant_id]=replace(m,clean_name=name,descriptor_stem=brand,minimum_visible=len(name))
        for r in h.rows:
            old=r['description']
            if r['kind']=='housing':
                en=('HARBOURVIEW PROPERTY MANAGEMENT','CEDAR HAVEN RENTALS','STONEGATE PROPERTY GROUP','PARKSIDE RESIDENTIAL','RIVERBEND APARTMENTS','MAPLE COURT PROPERTIES','NORTHPOINT PROPERTY MANAGEMENT','OAKRIDGE RENTALS')
                fr=('GESTION IMMOBILIERE DU PARC','LOGIS DES PINS','GESTION RESIDENTIELLE DES RIVES','HABITATIONS BELLEVUE','IMMEUBLES DU MOULIN','GESTION IMMOBILIERE LAURENTIENNE','LOGIS DU VERGER','HABITATIONS DES ERABLES')
                index=v32_world.seed_for(hid,'landlord')%len(en)
                r['description']=('LOYER '+fr[index]) if h.assignment['language']=='FR' else ('RENT '+en[index])
            location='OTTAWA ON' if r['currency']=='CAD' else 'BUFFALO NY' if r['currency']=='USD' else 'MEXICO CITY'
            replacements={'FICTIONAL SHOP, BRANCH':'HARBOUR GENERAL STORE, '+location,
                          'FICTIONAL SHOP\nSECOND DESCRIPTION LINE':'HARBOUR GENERAL STORE\n'+location,
                          'MIXED SIGN EXAMPLE':'BAYVIEW HARDWARE',
                          'FOREIGN FICTIONAL MERCHANT':'NORTHVIEW GIFT SHOP',
                          'FICTIONAL OVERLIMIT POSTING':'NORTHVIEW ELECTRONICS',
                          'AURORA FICTIONAL SERVICES':'AURORA BUSINESS SERVICES'}
            for original,replacement in replacements.items():
                r['description']=r['description'].replace(original,replacement)
            if re.search(r'FICTIONAL|SYNTHETIC|FIXTURE|MIXED SIGN EXAMPLE',r['description'],re.I):
                if r['kind']=='purchase':
                    if 'CSV-QUOTED-COMMA' in r['edge_ids']:r['description']='HARBOUR GENERAL STORE, '+location
                    elif 'CSV-MULTILINE' in r['edge_ids']:r['description']='HARBOUR GENERAL STORE\n'+location
                    else:r['description']='NORTHVIEW GIFT SHOP' if r.get('fx') else 'BAYVIEW HARDWARE'
                else:
                    r['description']=re.sub(r'\bFICTIONAL\b','BUSINESS',r['description'],flags=re.I)
            if r['kind']=='third_party_transfer':
                incoming=Decimal(r['amount'])>0
                r['description']=('VIREMENT INTERAC RECU DE RILEY MORGAN' if incoming else 'VIREMENT INTERAC ENVOYE A RILEY MORGAN') if h.assignment['language']=='FR' else ('INTERAC E-TRANSFER FROM RILEY MORGAN' if incoming else 'INTERAC E-TRANSFER TO RILEY MORGAN')
            fixes['provenance_and_counterparty']+=r['description']!=old
            if r['merchant_id'] in mapping:
                merchant=mapping[r['merchant_id']]
                r['description']=('RETOUR ' if h.assignment['language']=='FR' else 'REFUND ') + merchant.clean_name if r['kind'] in ('refund','chargeback') else merchant.clean_name
                fixes['descriptor_repetition']+=1
            if r['kind']=='interest' and not gates.business_day(date.fromisoformat(r['post_date'])):
                new=v32_world.business_before(date.fromisoformat(r['post_date'])).isoformat()
                if new < next(a['open_date'] for a in h.accounts if a['id']==r['account']):raise ValueError('interest before account opening')
                r['post_date']=r['trans_date']=new;fixes['business_day_interest']+=1
        if not any(fixes.values()):continue
        h.merchants=[mapping.get(m.merchant_id,m) for m in h.merchants];h.merchant_by_id={m.merchant_id:m for m in h.merchants}
        h.matcher_pairs=[];h._reprice_final_cashflow(drop_zero=True);h.finalize();h.matcher_examples();v32_world.gate_inputs.decorate_rows(h)
        h.write(stage,digest);changes[hid]=dict(fixes)
        print(json.dumps({'household':hid,'followup':dict(fixes)}),flush=True)
    counts=Counter()
    for path in stage.rglob('*'):
        if not path.is_file():continue
        dest=ROOT/path.relative_to(stage)
        same=dest.exists() and path.read_bytes()==dest.read_bytes()
        if not same and path.name.endswith('.truth.json') and dest.exists():
            new,old=read(path),read(dest)
            new.pop('created_at_ns',None);old.pop('created_at_ns',None)
            same=new==old
        if same:counts['unchanged_files_reused']+=1;continue
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest);counts['changed_files_published']+=1
    dump(ROOT/'reports/world_followup.json',{'changes':changes,**counts})
    print(json.dumps(dict(counts)),flush=True)
if __name__=='__main__':main()
