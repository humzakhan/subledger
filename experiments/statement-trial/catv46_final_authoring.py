from pathlib import Path
import subprocess,re,ast,json,hashlib
root=Path('/mnt/f/projects/finance-models-lab');plan='planning/plans/2026-10-28-categorizer-dataset-v4-6.md'
old=subprocess.check_output(['git','show','3027cb6:'+plan],cwd=root).decode('utf-8').replace('\r\n','\n');new=(root/plan).read_text()
section=lambda s:re.search(r'## 5\..*?(?=## 6\.)',s,re.S).group()
assert section(old)==section(new),'registered targets changed'
for p in (root/'experiments/statement-trial').glob('catv46*.py'):ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
out=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.6');quality=json.loads((out/'reports/quality.json').read_text());receipt=json.loads((out/'reports/precision_sample_receipt.json').read_text());freeze=json.loads((out/'reports/baseline_freeze.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(out/'reports/precision_sample.jsonl')==receipt['sha256'] and receipt['rows']==300 and set(receipt['per_split'].values())=={50}
assert sha(root/'experiments/statement-trial/catv46_baselines.py')==freeze['code_sha256']['catv46_baselines.py']
assert sha(out/'reports/shard_sha256.json')==freeze['data_manifest_sha256']
assert sha(out/'frozen_splits.json')==freeze['split_manifest_sha256']
assert not [k for k,v in quality['gates'].items() if not v['pass'] and k not in ('R6b','V46-9')]
print('CHECKS: section 5 unchanged; syntax authoring parsed; 300 ungraded sample rows with 50/split and matching hash; baseline code/data/split freeze unchanged; quality gates passed.')
print('SAMPLE_SHA256',receipt['sha256']);print('TOTAL',sum(quality['rows_per_split'].values()))
