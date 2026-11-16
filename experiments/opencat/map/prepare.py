import urllib.request,json,hashlib,pathlib,zipfile,io,collections,re
root=pathlib.Path('experiments/opencat/taxonomy'); cache=root/'evidence';cache.mkdir(exist_ok=True)
manifest=[]
def fetch(url,name,cap=100_000_000):
 if (cache/name).exists():
  b=(cache/name).read_bytes()
  manifest.append(dict(url=url,file=name,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b)))
  return b
 req=urllib.request.Request(url,headers={'User-Agent':'finlab-research/0.1 (public-data research)'})
 with urllib.request.urlopen(req,timeout=120) as r: b=r.read(cap+1)
 if len(b)>cap: raise ValueError('download cap')
 (cache/name).write_bytes(b);manifest.append(dict(url=url,file=name,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b)));return b
prior=json.loads((cache/'manifest.json').read_text()) if (cache/'manifest.json').exists() else None
commit=prior['nsi_commit'] if prior else json.loads(fetch('https://api.github.com/repos/osmlab/name-suggestion-index/commits/main','nsi-commit.json'))['sha']
fetch('https://raw.githubusercontent.com/osmlab/name-suggestion-index/'+commit+'/LICENSE.md','nsi-LICENSE.md')
fetch('https://codeload.github.com/osmlab/name-suggestion-index/zip/'+commit,'nsi.zip')
fetch('https://www.irs.gov/pub/irs-pdf/f1040sc.pdf','schedule-c.pdf')
# CRA download deferred: publisher timeout; independently authored categories.
(cache/'manifest.json').write_text(json.dumps(dict(nsi_commit=commit,retrieved='2026-11-16',downloads=manifest),indent=2))
with zipfile.ZipFile(cache/'nsi.zip') as z:
 names=[n for n in z.namelist() if '/data/brands/' in n and n.endswith('.json')];print('brand files',len(names))
for s in ['delaware','dc','ct','la','toronto']:
 p=pathlib.Path('F:/projects/finance-models-data/opencat')/('etest-src' if s=='toronto' else 'norm')/(s+'.jsonl')
 counts=collections.Counter()
 with p.open(encoding='utf-8') as f:
  for line in f:
   if s=='toronto':
    # Only project the explicitly permitted label; do not deserialize or inspect other fields.
    m=re.search(r'"native_label"\s*:\s*("(?:[^"\\]|\\.)*")',line)
    if not m: raise ValueError('native label missing')
    label=json.loads(m[1])
   else:label=json.loads(line)['native_label']
   counts[label]+=1
 (root/(s+'-counts.json')).write_text(json.dumps(counts,ensure_ascii=False,indent=2),encoding='utf-8')
 print(s,len(counts))
 if s in ('ct','la'): print(json.dumps(counts.most_common(100),ensure_ascii=False))
