exec(open('/mnt/f/projects/finance-models-lab/experiments/statement-trial/catv46_repro_diff.py',encoding='utf-8-sig').read().replace("print('COUNTS'", "print('COUNTS'"))
print('BOUND_FORMATS',[(rid,r['ticket_max'],right[rid]['ticket_max']) for rid,r in left.items() if r.get('ticket_max')!=right[rid].get('ticket_max')][:8])
