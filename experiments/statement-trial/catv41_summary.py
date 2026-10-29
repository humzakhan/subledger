"""Small read-only handoff summary; Python supports empty JSON metadata keys."""
from catv41_common import *

def main():
    a=json.loads((OUT/'reports/readback_audit.json').read_text());t=json.loads((OUT/'reports/tokens.json').read_text())
    print(json.dumps({'rows_per_split':a['counts']['split'],'rows':a['rows'],
      'group_overlaps':a['train_eval_group_overlaps'],'merchant_descriptor_overlaps':a['merchant_descriptor_overlaps'],
      'coverage':{k:a['coverage'][k] for k in ('eligible_source_l3','at_200','fraction','literal_v4_at_200','literal_v4_denominator')},
      'government':a['government'],'uncertain_bookkeeping_l3':len(a['uncertain_bookkeeping_l3']),
      'identifier_max_rows':t['after']['max_identifier_rows'],'identifier_max_share':t['after']['max_identifier_share'],
      'source_places':a['selected_source_places'],'physical_rows':a['physical_merchant_rows']},indent=2))
    for name in ('quality.json','baseline_comparison.json'):
        p=OUT/'reports'/name
        if p.exists():print(name,p.read_text())

if __name__=='__main__':main()
