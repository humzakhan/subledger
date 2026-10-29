"""Manual judgments after reading all 240 initial sample rows; no test-derived fixes."""
from catv41_common import *

BAD={
 'train':{
 1:'Line locating contractor is not a retail hardware/home store.',
 2:'Bank BILL PAYMENT profile is assigned to a credit-card account rather than the bill-paying bank account.',
 11:'Bus sales/dealer is labeled public transit and charged a small routine fare.',
 19:'Sporting-goods retailer is labeled sports_complex.',
 21:'Smash It Therapy is an experiential/therapy business, not a superstore.',
 26:'Transit centre/depot site is used as a merchant without billing-operator evidence.',
 34:'LCBO alcohol-only purchase is rolled into food.groceries.',
 36:'Network cabling/fiber installation service is rendered as a routine telecom bill.',
 38:'SQ prefix on AMPM fuel/convenience chain looks implausible; processor relationship is unsupported.',
 39:'Northern LIQ suggests liquor/liquidation, with unsupported specific apparel label.'},
 'val':{
 1:'Charter coach operator is assigned an ordinary public-transit fare profile.',
 2:'PREAUTHORIZED DEBIT is on a credit-card account; PAD is a bank debit format.',
 4:'Worldwide chauffeured transportation has an implausibly small ordinary taxi fare.',
 12:'Greyhound bus station is used as fare merchant with a small local-transit fare rather than supported operator/product context.',
 17:'Luxury limousine service is charged a small ordinary transit fare.',
 21:'Inspiring the Individual has no visible public passenger-operator evidence; transit classification looks unsupported.',
 23:'Gas/welding trade supplier is labeled warehouse_club_store.',
 31:'Swamp tour business is labeled amusement_park.',
 40:'National Wildlife Refuge is a protected-area POI, not a merchant for this charge.'},
 'test_unseen_city':{
 16:'Liquor store is given food.groceries rollup.',
 21:'Dry-ice industrial supplier is labeled natural-gas utility; BILL PAYMENT also uses credit-card account.',
 23:'Ford parts retailer is labeled taxi/ride-share with tiny fare.',
 38:'CAT Scale truck weighing is labeled gas-station fuel expenditure.'},
 'test_unseen_chain':{
 1:'Street intersection without merchant identity is a coffee payee.',
 13:'Clean Eatz meal/cafe brand is mislabeled coffee_shop.',
 21:'Clean Eatz meal/cafe brand is mislabeled coffee_shop.',
 23:'Street intersection without merchant identity is a coffee payee.',
 25:'Clean Eatz meal/cafe brand is mislabeled coffee_shop.',
 26:'Clean Eatz meal/cafe brand is mislabeled coffee_shop.',
 31:'Street intersection without merchant identity is a coffee payee.',
 38:'DoorDash prefix is attached to street intersection rather than a merchant name.'},
 'not_in_db_control':{
 10:'Liquor store is given food.groceries rollup.',
 11:'Bottled-water delivery supplier is labeled utility, and bank bill payment uses credit-card account.',
 22:'Generic trading supplier is treated as household membership warehouse club without supporting merchant evidence.',
 25:'Wine/spirits retailer is assigned groceries budget.',
 26:'Intercity coach stop is a merchant at a routine small urban fare.',
 39:'Spa/hot-tub depot is labeled apparel store.'},
 'test_fr_qc':{
 5:'Winemaking/brewing retailer is rolled into ordinary groceries.',
 32:'Transit terminal site is used as merchant without billing-operator identity.',
 37:'Automotive rustproofing service is labeled taxi/ride-share with a small fare.'}}

def main():
    registration=json.loads((OUT/'reports/val_fix_registration.json').read_text())
    if sha(OUT/'reports/shard_sha256.json')!=registration['initial_shards_manifest_sha256']:raise ValueError('manual judgments apply only to the initial frozen sample population')
    rows=json.loads((OUT/'reports/review_rows.json').read_text());bad=[]
    for s,items in BAD.items():
        for ordinal,reason in items.items():bad.append({'id':rows[s][ordinal-1]['id'],'split':s,'ordinal':ordinal,'reason':reason})
    write(OUT/'reports/initial_judgments.json',{'row_ids_reviewed':[r['id'] for values in rows.values() for r in values],
      'unrealistic':bad,'notes':'All 240 initial rows were read. Forty judged unrealistic (16.67%), triggering the user-required single additional VAL/integrity fix pass. Candidate rules were frozen from VAL/contract evidence before any test sample was read (val_fix_registration.json). Test-specific failures are recorded but do not add rules. This is agent self-review, not independent human gold.'})
    print('INITIAL REVIEW',len(bad),'/240')

if __name__=='__main__':main()
