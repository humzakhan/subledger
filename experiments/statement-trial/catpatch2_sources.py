"""Public, bounded snapshot acquisition for catpatch2; no private input paths."""
from pathlib import Path
import json, urllib.request, hashlib, tarfile, io, re
ROOT=Path('/mnt/f/projects/finance-models-data/synthetic/v3.1-catpatch2')
RAW=ROOT/'sources'; RAW.mkdir(parents=True,exist_ok=True)
records=[]
def fetch(url,name,limit=120_000_000):
    req=urllib.request.Request(url,headers={'User-Agent':'FinanceModelsLab-catpatch2/1.0 (public research)'})
    with urllib.request.urlopen(req,timeout=90) as f: data=f.read(limit+1)
    if len(data)>limit: raise ValueError('download bound')
    (RAW/name).write_bytes(data)
    records.append({'url':url,'file':str((RAW/name).relative_to(ROOT)),'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
    return data
nsi=json.loads(fetch('https://api.github.com/repos/osmlab/name-suggestion-index/commits/main','nsi-commit.json'))['sha']
archive=fetch(f'https://codeload.github.com/osmlab/name-suggestion-index/tar.gz/{nsi}','nsi.tar.gz')
entries=[]
with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as tf:
    for m in tf:
        if '/data/brands/' in m.name and m.name.endswith('.json') and m.size<5_000_000:
            raw=tf.extractfile(m).read().decode('utf-8')
            # NSI uses trailing commas in otherwise JSON brand records.
            entries.append({'path':m.name.split('/data/')[1],'data':json.loads(re.sub(r',\s*([}\]])',r'\1',raw))})
        if m.name.endswith('/LICENSE.md') or m.name.endswith('/LICENSE'):
            (RAW/'nsi-LICENSE.txt').write_bytes(tf.extractfile(m).read())
(ROOT/'nsi-raw.json').write_text(json.dumps(entries,ensure_ascii=False),encoding='utf-8')
hf=json.loads(fetch('https://huggingface.co/api/datasets/DoDataThings/us-bank-transaction-categories','external-info.json'))
rev=hf['sha']
fetch(f'https://huggingface.co/datasets/DoDataThings/us-bank-transaction-categories/resolve/{rev}/README.md','external-README.md')
print('NSI',nsi,'paths',len(entries),'sample',entries[:1],flush=True)
print('HF',rev,[x['rfilename'] for x in hf['siblings']],flush=True)
for x in hf['siblings']:
    if x['rfilename'].endswith('.csv'):
        fetch(f"https://huggingface.co/datasets/DoDataThings/us-bank-transaction-categories/resolve/{rev}/{x['rfilename']}",Path(x['rfilename']).name)
for r in records:
    r.update(version=nsi if 'nsi' in r['file'] else rev,license='BSD-3-Clause' if 'nsi' in r['file'] else 'MIT (dataset card)',purpose='brands/training/lookup' if 'nsi' in r['file'] else 'test-only; never training or threshold tuning')
(ROOT/'sources.json').write_text(json.dumps({'sources':records,'private_data_accessed':False,'optional_wikidata_queries':'not used','formats':'public knowledge: SQ *, TST*, PAYPAL *, SP, AMZN Mktp, Uber/DoorDash, e-transfer, store/ref, location, truncation 22-25 chars'},indent=2),encoding='utf-8')
