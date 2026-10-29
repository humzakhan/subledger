from pathlib import Path
p=Path('/mnt/f/projects/finance-models-lab/experiments/statement-trial')
s=(p/'v33_deadline_finish.py').read_text(encoding='utf-8-sig')
s=s.replace('v3.3','v3.3a').replace('SEED=2026102830','SEED=2026102841')
s=s.replace('from v33_deadline_build import ROOT,BASE,SPLITS,read,records,dump,sha','from v33_deadline_build import BASE,SPLITS,read,records,dump,sha\nfrom v33a_build import ROOT,SOURCE')
s=s.replace('across 1,000 frozen households','from the frozen household population')
s=s.replace("'The separate earlier pilot workspace is superseded and excluded from the release export. '","''")
s=s.replace('v33-deadline-results-1','v33a-patch-results-1').replace('v33-text-only-task-manifest-1','v33a-text-only-task-manifest-1')
s=s.replace("reports/v33_results.json","reports/v33a_results.json")
# Existing writer uses Path components rather than one combined string.
s=s.replace("'reports/v33_results.json'","'reports/v33a_results.json'")
(p/'v33a_finish.py').write_text(s,encoding='utf-8')
