"""Manual judgments from the actually read final 240-row sample; no fixes follow."""
from catv41_common import *

SAMPLE_SHA='b285abc14188b5a8db9f73cef85f9496bae2339aa13c1dbfbd8e0f7eed8ecf4d'
BAD={
 'train':{
 10:'Oil/fuel-company payee is treated as household natural-gas utility without utility-provider evidence.',
 12:'Electrical distributor/contractor-style payee is rendered as recurring electric utility debit.',
 13:'Child day-care centre is classified as home repairs/services with repair bookkeeping route.',
 21:'Oil-and-gas industry payee is treated as recurring household natural-gas utility.'},
 'val':{
 14:'Metro division/operating facility is used as fare merchant without supported passenger billing identity.',
 31:'Complete Pharmacy Care is classified as food market/groceries.'},
 'test_unseen_city':{
 13:'Supplement-company payee is represented as ordinary food/grocery retailer; the specific grocery mapping looks unsupported.',
 31:'Rite Aid drugstore is labeled convenience_store rather than pharmacy/drug store.',
 38:'Steel/trade supplier Acier CMP is classified as household membership warehouse club.'},
 'test_unseen_chain':{
 7:'Clean Eatz meal/cafe brand is labeled coffee_shop.',
 10:'Street intersection is used as coffee merchant identity.',
 13:'Clean Eatz meal/cafe brand is labeled coffee_shop.',
 22:'Clean Eatz meal/cafe brand is labeled coffee_shop.',
 23:'Clean Eatz meal/cafe brand is labeled coffee_shop.',
 25:'Street intersection is used as coffee merchant identity.',
 26:'Clean Eatz meal/cafe brand is labeled coffee_shop.',
 33:'Street intersection is used as coffee merchant identity.',
 37:'Street intersection is used as coffee merchant identity.',
 39:'DoorDash prefix is attached to a street intersection, not a named merchant.',
 40:'Street intersection is used as coffee merchant identity.'},
 'not_in_db_control':{
 7:'Resale/liquidation-style Flip Goods payee is presented as membership warehouse club without supporting club evidence.',
 9:'Hearing-aid business Miracle-Ear is labeled food/groceries.',
 18:'Meds/medical-dispensary payee is labeled food/groceries.',
 24:'Towncar service receives an implausibly small routine transit fare.',
 32:'Vitamin/supplement retailer is given ordinary groceries budget rather than supported health/supplement treatment.'},
 'test_fr_qc':{
 19:'WIPTEC fulfillment/logistics business is labeled fashion/apparel store.',
 40:'Automotive rustproofing payee is labeled taxi/ride-share at a small fare.'}}

def main():
    p=OUT/'reports/review_rows.json'
    if sha(p)!=SAMPLE_SHA:raise ValueError('manual judgments apply only to this frozen final sample')
    rows=json.loads(p.read_text());bad=[]
    for s,items in BAD.items():
        for ordinal,reason in items.items():bad.append({'id':rows[s][ordinal-1]['id'],'split':s,'ordinal':ordinal,'reason':reason})
    write(OUT/'reports/final_judgments.json',{'row_ids_reviewed':[r['id'] for values in rows.values() for r in values],
      'unrealistic':bad,'notes':'All 240 final rows actually read. Initial 40/240 (16.67%); final 27/240 (11.25%). The ONE user-required additional VAL/integrity pass is used; no further rules or data edits follow this final sample. R6 FAIL is retained. Some judgments identify unsupported fine labels rather than independently proven business facts; this is single-agent self-review, not human gold. Final/test-specific category mistakes are listed without using them to add rules. Remote provider identity isolation was completed as structural integrity work before this final resample.'})
    print('FINAL REVIEW',len(bad),'/240')

if __name__=='__main__':main()
