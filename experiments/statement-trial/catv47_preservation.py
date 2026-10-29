"""Full-population frozen-row and field-preservation evidence."""
from catv47_patch import *
def main():
 from catv47_cohort_filter import main as cohort_filter
 cohort_filter()
 from catv47_amount_fix import main as correct_amounts
 correct_amounts()
 from catv47_samples import main as draw_samples
 draw_samples()
 from catv47_pilot_gates import main as pilot_gates
 pilot_gates()
 result={};allowed={'amount','amount_origin','ticket_min','ticket_max','ticket_contract','city','descriptor','descriptor_norm','l1','l2','l3','budget_view','bookkeeping_view','bookkeeping_rule_id','needs_context'}
 hashes={}
 for split in ('val','train','test_unseen_city','test_unseen_chain','not_in_db_control','test_fr_qc'):
  remaining={r['id']:r for r in rows(OUT,split)};n=len(remaining);bad=collections.Counter();changed=collections.Counter()
  for r in rows(BASE,split):
   new=remaining.pop(r['id'],None)
   if new is None:continue
   if new['split']!=r['split']:bad['split_move']+=1
   diff={k for k in r.keys()|new.keys() if r.get(k)!=new.get(k)}
   if diff-allowed:bad['unrelated_field_change']+=1
   changed.update(diff)
  bad['new_row_id']=len(remaining);result[split]={'retained':n,'violations':dict(bad),'changed_fields':dict(changed)}
 for p in sorted((BASE/'data').glob('*/*.jsonl')):
  with p.open('rb') as f:hashes[str(p.relative_to(BASE))]=hashlib.file_digest(f,'sha256').hexdigest()
 actions=json.loads((OUT/'reports/actions.json').read_text())
 for split,res in result.items():
  a=actions[split]
  for k in list(a):
   if k.startswith(('relabel:','redraw:','remap:')):a['candidate_'+k]=a.pop(k)
  a['retained_remap:postal_city']=res['changed_fields'].get('city',0);a['retained_relabel:leaf']=res['changed_fields'].get('l3',0);a['retained_redraw:amount']=res['changed_fields'].get('amount',0)
 dump(OUT/'reports/actions.json',actions)
 dump(OUT/'reports/frozen_row_readback.json',result);dump(OUT/'reports/parent_shard_sha256.json',hashes)
 print('FROZEN',result,flush=True)
if __name__=='__main__':main()





