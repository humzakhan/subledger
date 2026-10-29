"""Informational judgments of the separate actually-read Q6 sample only."""
from catv42_common import *

EXPECTED_REVIEW_SHA='5ebc3f451e8edb79ef627b127bb5c95e3b4ad49efffe7a8178b97ea9ea6790a1'
BAD: dict[str,dict[int,str]]={
 'train':{38:'Ceramic-cafe name suggests a pottery/painting experience; primary cafe label and ordinary coffee ticket are insufficiently supported by the visible hybrid name. This is a plausibility concern, not independently verified merchant ground truth.'},
 'test_unseen_city':{18:'ATM cash withdrawal of CAD 22.50 is not a plausible ordinary banknote withdrawal denomination; range membership alone misses this.'},
 'test_unseen_chain':{
  3:'Popeyes is a fast-food chain; generic restaurant leaf loses the available specific fast_food_restaurant label.',
  7:'Popeyes fast-food identity is assigned generic restaurant rather than fast_food_restaurant.',
  23:'Popeyes fast-food identity is assigned generic restaurant rather than fast_food_restaurant.',
  34:'Popeyes fast-food identity is assigned generic restaurant rather than fast_food_restaurant.',
  38:'Popeyes fast-food identity is assigned generic restaurant rather than fast_food_restaurant.',
  39:'Popeyes fast-food identity remains generic restaurant even with a delivery wrapper.'},
 'not_in_db_control':{
  11:'Chinese restaurant descriptor is mapped to the cafe/coffee leaf based on a hybrid cafe name; a primary beverage category is insufficiently supported.',
  28:'Guitar Build Workshop describes a workshop/teaching or construction activity; the guitar keyword does not substantiate a musical-instrument retail-store label.',
  33:'Coffee Tuning and Rentals indicates coffee-equipment service/rental rather than a coffee-shop beverage purchase.'},
 'test_fr_qc':{
  26:'Valentine is a Quebec fast-food chain, mapped to generic restaurant instead of fast_food_restaurant.',
  34:'Valentine fast-food identity is mapped to generic restaurant instead of fast_food_restaurant.'},
}

def main() -> None:
    path=OUT/'reports/review_rows.json'
    if sha(path)!=EXPECTED_REVIEW_SHA:raise ValueError('judgments require the actually-read frozen informational sample')
    rows=json.loads(path.read_text(encoding='utf-8'));judgments=[]
    for split,items in BAD.items():
        for ordinal,reason in items.items():
            r=rows[split][ordinal-1]
            judgments.append({'split':split,'ordinal':ordinal,'id':r['id'],'descriptor':r['descriptor'],'l3':r['l3'],'reason':reason})
    n=sum(map(len,rows.values()))
    write(OUT/'reports/self_review.json',{'sample_sha256':EXPECTED_REVIEW_SHA,'seed':SEED+9,
      'sample_rows':n,'per_split':{s:len(v) for s,v in rows.items()},'agent_read_complete':True,
      'row_ids_reviewed':[r['id'] for values in rows.values() for r in values],
      'unrealistic':judgments,'unrealistic_rate':len(judgments)/n,
      'status':'informational only; cannot satisfy R6b',
      'notes':'All separate informational Q6 rows actually read by implementation agent. No browsing to adjudicate merchants; judgments concern visible descriptor/label/context plausibility and unsupported fine labels, not independently verified business facts. No label/render/amount/rule changes follow these judgments. Independent precision_sample.jsonl was neither read nor judged by this agent.'})
    print('INFORMATIONAL SELF REVIEW',len(judgments),'/',n,flush=True)

if __name__=='__main__':main()
