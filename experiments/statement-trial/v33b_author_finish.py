from pathlib import Path
p=Path('/mnt/f/projects/finance-models-lab/experiments/statement-trial');s=(p/'v33a_finish.py').read_text(encoding='utf-8-sig')
s=s.replace('v3.3a','v3.3b').replace('from v33a_build import ROOT,SOURCE','from v33b_build import ROOT,SOURCE').replace('SEED=2026102841','SEED=2026102851').replace('v33a-patch-results-1','v33b-filter-results-1').replace('v33a_results.json','v33b_results.json')
(p/'v33b_finish.py').write_text(s,encoding='utf-8')
