"""Record the implementation agent's completed, informational final Q6 read.

Reasons are plausibility concerns from the separate draw, not sourced business
truth or independent WRONG/MINOR judgments. Never opens the R6b draw.
"""
from pathlib import Path
import hashlib
import json
import os

DRIVE=Path('F:/') if os.name=='nt' else Path('/mnt/f')
ROOT=DRIVE/'projects/finance-models-data/synthetic/categorizer-v4.5/reports'
EXPECTED='395dc9583d4ec2a377bc8b2b026aba84a2a6c5efa4ea6c59e3dd27ca746d8b0f'
FLAGS={
 'train':{
  23:'Transit descriptor duplicates OMNY: MTA OMNY OMNY STORED VALUE LOAD.',
  26:'Subway Centre Sicard: casual_eatery versus fast_food_restaurant remains a sibling concern; not independently adjudicated.',
 },
 'val':{
  10:'Blinds To Go: window-furnishings purpose versus hardware/home-and-garden label needs independent review; same-L2 audit cannot repair out-of-L2 proposals.',
  14:'Blinds To Go: window-furnishings purpose versus hardware/home-and-garden label needs independent review.',
  26:'Blinds To Go: window-furnishings purpose versus hardware/home-and-garden label needs independent review.',
  33:'Omitted unreliable city leaves double spacing after the locality delimiter.',
 },
 'test_unseen_city':{
  10:'Tyee Coffee + Goods - The River retains verbose listing/branch suffix after a spaced hyphen; no cuisine-list pattern matched.',
  33:'Omitted unreliable city leaves double spacing after the locality delimiter.',
 },
 'test_unseen_chain':{
  12:'Omitted unreliable city leaves double spacing after the locality delimiter.',
  20:'Merle Norman: beauty-service versus retail purpose is ambiguous from the displayed identity; independent business evidence needed.',
  30:'Omitted unreliable city leaves double spacing after the locality delimiter.',
  33:'Omitted unreliable city leaves double spacing after the locality delimiter.',
  35:'Merle Norman: beauty-service versus retail purpose is ambiguous from the displayed identity; independent business evidence needed.',
 },
 'not_in_db_control':{
  3:'Gentry Stadium USD461.72: broad stadium band may greatly overstate a typical local-venue ticket; no independent venue/admission evidence was fetched.',
 },
 'test_fr_qc':{
  4:'Poulet Rouge: broad restaurant versus fast/casual sibling remains a concern; independent business evidence needed.',
  5:'Chocolato: casual_eatery versus dessert/chocolate-cafe classification remains a concern; independent evidence needed.',
  8:'Omitted city leaves double spacing; Sakura Sushi Express restaurant versus fast/casual classification and CAD109.61 ticket remain review concerns.',
  19:'Ecole de Yoga Shantaya de ends with a dangling preposition; accepted token-subsequence name edit may be incomplete.',
  20:'Omitted city leaves double spacing; Sakura Sushi Express restaurant versus fast/casual classification and CAD90.26 ticket remain review concerns.',
  27:'MAXI SHAWINIGAN D YOUVILLE retains branch/locality wording inside the merchant display.',
  35:'Maxi Quebec Wilfrid-Hamel retains branch/locality wording then repeats Quebec after the delimiter.',
  36:'Chocolato: casual_eatery versus dessert/chocolate-cafe classification remains a concern; independent evidence needed.',
  40:'Super C Sherbrooke Ascot retains branch/locality wording then repeats Sherbrooke after the delimiter.',
 },
}

def main() -> None:
    path=ROOT/'review_rows.json';raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=EXPECTED:raise ValueError('Q6 draw changed; actual re-read required')
    sample=json.loads(raw)
    if len(sample)!=6 or any(len(v)!=40 for v in sample.values()):raise ValueError('incomplete Q6 draw')
    flags=[]
    for split,items in FLAGS.items():
        for ordinal,reason in items.items():
            r=sample[split][ordinal-1]
            flags.append({'split':split,'ordinal':ordinal,**{k:r[k] for k in ('id','descriptor','l3','amount','currency')},'reason':reason,'status':'informational plausibility flag; not independent WRONG/MINOR'})
    result={'seed':202610288,'sample_sha256':EXPECTED,'sample_rows':240,
      'per_split':{s:len(v) for s,v in sample.items()},'agent_read_complete':True,
      'fields_read':['id','descriptor','l3','amount','currency','country','region','language','account_type','client_type'],
      'row_ids_reviewed':[r['id'] for rows in sample.values() for r in rows],
      'unrealistic':flags,'unrealistic_rate':len(flags)/240,
      'interpretation':'Legacy unrealistic field records both visible formatting issues and unresolved plausibility concerns; rate is not an independently adjudicated semantic error rate.',
      'prior_partial_read':'Prior populations were read during development. The final 240 rows were re-read after the mechanical R12/R18 corrections; no label, amount, name or generation-policy changes follow this final read.',
      'status':'Q6 informational only; cannot satisfy R6b; independent precision sample not opened or judged'}
    (ROOT/'self_review.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf-8')
    print('Q6 actually read 240 rows; informational flags',len(flags))

if __name__=='__main__':main()
