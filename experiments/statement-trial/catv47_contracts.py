"""Canonical leaf merges preserve the union of existing valid monetary bounds."""
from catv47_patch import *
def main():
 ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text());base=json.loads((BASE/'contracts/amount_ranges.json').read_text());ranges['automotive_service']['min']=str(min(Decimal(base[k]['min']) for k in ('automotive_service','vehicle_service')));ranges['automotive_service']['max']=str(max(Decimal(base[k]['max']) for k in ('automotive_service','vehicle_service')));ranges['automotive_service']['rationale']='v4.7 canonical garage merge: union of frozen automotive_service and vehicle_service bounds; amounts preserved';dump(OUT/'contracts/amount_ranges.json',ranges)
 p=OUT/'reports/precision_audit.json'
 if p.exists():
  a=json.loads(p.read_text());old=a.get('violations',{}).get('amount_outside_l3_range',0);outside=[]
  for leaf,v in a['amounts_by_l3'].items():
   v['allowed_min']=ranges[leaf]['min'];v['allowed_max']=ranges[leaf]['max']
   if Decimal(v['min'])<Decimal(v['allowed_min']) or Decimal(v['max'])>Decimal(v['allowed_max']):outside.append(leaf)
  # Min/max are sufficient statistics for the all-row closed-range predicate.
  if not outside:a['violations'].pop('amount_outside_l3_range',None)
  dump(p,a);dump(OUT/'reports/merged_range_recheck.json',{'previous_violations':old,'remaining_outside_leaves':outside,'method':'Re-evaluate closed-range predicate from full-population exact per-leaf min/max, after union of frozen garage contracts. No transaction amounts changed.'})
if __name__=='__main__':main()
