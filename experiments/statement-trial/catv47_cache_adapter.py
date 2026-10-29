"""Replace only per-file cache reads with byte-identical local bundled records."""
import base64,hashlib,inspect,json
from catv47_patch import OUT,dump

def adapt(module):
 path=OUT/'reports/audit_cache_bundle.tsv'
 if path.stat().st_size>4*1024**3:raise ValueError('audit bundle exceeds 4 GiB')
 records={};digest=hashlib.sha256();n=0
 with path.open('rb') as handle:
  for line in handle:
   if len(line)>12*1024**2:raise ValueError('oversize audit cache record')
   digest.update(line);key,encoded=line.rstrip(b'\r\n').split(b'\t',1);records[key.decode('ascii')]=json.loads(base64.b64decode(encoded,validate=True));n+=1
 module._cache_bundle=records
 source=inspect.getsource(module.main);start=source.index("        p=OUT/'audit/cache'/(key+'.json')");end=source.index("        if r['identity']",start)
 source=source[:start]+"        r=_cache_bundle.get(key)\n        if r is None:invalid['missing']+=1;continue\n        v=r['verdict']\n"+source[end:]
 exec(source,module.__dict__)
 dump(OUT/'reports/audit_bundle_receipt.json',{'sha256':digest.hexdigest(),'records_in_bundle':n,'unique_records':len(records),'precedence':'v4.6 overrides v4.5, matching original fallback','change':'Only cache-file lookup/read replaced. Original complete schema, identity, input, model, prompt, verdict and population checks remain unchanged.'})
