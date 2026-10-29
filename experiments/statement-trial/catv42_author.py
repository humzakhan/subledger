"""Create v4.2 adapters; never mutate the inherited v4/v4.1 scripts or data."""
from pathlib import Path

HERE=Path(__file__).resolve().parent

def main() -> None:
    for module in ('common','build','baselines','diagnostics','direct_identity'):
        src=(HERE/f'catv41_{module}.py').read_text(encoding='utf-8')
        src=src.replace('catv41','catv42').replace('categorizer-v4.1','categorizer-v4.2').replace('202610275','202610276')
        if module=='common':
            src=src.replace('V4=OUT',"V4=OUT\nV41=DATA/'synthetic/categorizer-v4.1'")
            src=src.replace('    return events',"""    for r in events:
        r.update(acceptance_path=p['acceptance_path'],acceptance_evidence=p['acceptance_evidence'],merchant_name=p['name'])
        if p['l3']=='taxi_or_ride_share_service' and re.search(r'\\b(?:town ?car|limousine|limo|chauffeur)\\b',norm_key(p['name'])):
            r['amount']=decimal_amount(random.Random(number('chauffeur|'+r['id'])),'60.00',ranges[p['l3']]['max'])
            r['amount_subtype']='chauffeured_vehicle'
    return events""")
            src=src.replace("    r['bookkeeping_view']=", """    if p.get('biller'):
        r.update(biller=True,biller_name=p['biller_name'],biller_source=p['biller_source'],
          country=p['country'],region=p['region'],currency='CAD' if p['country']=='CA' else 'USD',
          language=p['language'],account_type='chequing',processor='',
          label_source='authored_sourced_consumer_biller',acceptance_path='authored_biller',
          acceptance_evidence=p['biller_source'],merchant_name=p['biller_name'],render_ops=['authored_consumer_bill'])
    elif p.get('digital_service') or p.get('transit_service'):
        r.update(acceptance_path='inherited_authored_provider',acceptance_evidence=p['source_file'],merchant_name=p['source']['descriptor'])
    ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text()) if not _ranges else _ranges
    if not _ranges:_ranges.update(ranges)
    lim=ranges[p['l3']]
    if not Decimal(lim['min'])<=Decimal(r['amount'])<=Decimal(lim['max']):
        r['amount']=decimal_amount(random.Random(number('range|'+r['id'])),lim['min'],lim['max'])
        r['amount_origin']='fictional_per_l3_range'
    r['bookkeeping_view']=""")
            src+='\n_ranges: dict={}\n'
        if module=='direct_identity':
            src=src.replace("(p.get('digital_service') or p.get('transit_service'))", "(p.get('digital_service') or p.get('transit_service') or p.get('biller'))")
            src=src.replace('recurring payment|paiement recurrent|purchase|achat titre','recurring payment|paiement recurrent|purchase|achat titre|bill payment|preauthorized debit|paiement facture|prelevement autorise')
            src=src.replace("norm_key(text))", "re.sub(r'\\s+ref\\s+\\d+$','',norm_key(text)))")
        if module=='diagnostics':
            src=src.replace("r.get('digital_service') or r.get('transit_service')", "r.get('digital_service') or r.get('transit_service') or r.get('biller')")
            src=src.replace("if s=='train':train[r['l3']]+=1", "if s=='train':train[r['l3']]+=1")
            src=src.replace("elif r.get('digital_service')", "elif r.get('digital_service')")
            # Coverage counts all accepted merchant recipes, not just physical POIs.
            src=src.replace("else:generic[s].add(r['descriptor_norm'])", "else:generic[s].add(r['descriptor_norm'])\n            if s=='train' and r['place_id'] is None and (r.get('digital_service') or r.get('transit_service') or r.get('biller')):train[r['l3']]+=1")
        (HERE/f'catv42_{module}.py').write_text(src,encoding='utf-8',newline='\n')

if __name__=='__main__':main()
