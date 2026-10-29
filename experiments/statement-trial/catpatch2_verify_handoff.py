from catpatch2_build import ROOT,HERE
from smoke_common import sha
import json
r=json.loads((ROOT/'reports/eval.json').read_text());f=r['frozen']
for name,digest in f['code'].items():assert sha(HERE/name)==digest,(name,'code changed')
for key,path in [('model','models/categorizer-v2.joblib'),('control_model','models/shuffle.joblib'),('brands','brands.json'),('lookup','lookup_brands.json'),('mapping','mapping.json'),('ambiguity_registry','ambiguous_brands.json'),('manifest','manifest.json'),('f3_test','f3_test.jsonl')]:assert sha(ROOT/path)==f[key],path
assert sha(HERE/'catpatch2_correct.py')==f['correction_code']
assert sha(ROOT.parent/'v3.1-catpatch1-probe/probe.jsonl')==r['F1']['probe_sha256']=='14a95c814bea3899ab040da1cefd48174eb7e822f22374b0234718511c396760'
e=json.loads((ROOT/'reports/errors.json').read_text());print('Frozen hashes unchanged; saved error bucket counts:',{k:len(v) for k,v in e.items()})
