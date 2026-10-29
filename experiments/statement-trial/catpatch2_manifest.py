from catpatch2_build import ROOT,HERE
from smoke_common import sha,write
import json
p=ROOT/'manifest.json';m=json.loads(p.read_text())
m['code_hashes'].update({name:sha(HERE/name) for name in ('catpatch2_sources.py','catpatch2_catalog.py','catpatch2_build.py','catpatch2_correct.py','normalize.py','lookup.py','catpatch2_train.py','catpatch2_eval.py')})
m['derived_source_hashes']={'nsi-raw.json':sha(ROOT/'nsi-raw.json'),'cues.json':sha(ROOT/'cues.json'),'ambiguous_brands.json':sha(ROOT/'ambiguous_brands.json'),'lookup_brands.json':sha(ROOT/'lookup_brands.json'),'mapping.json':sha(ROOT/'mapping.json'),'heldout_val.jsonl':sha(ROOT/'heldout_val.jsonl'),'f3_test.jsonl':sha(ROOT/'f3_test.jsonl')}
m['cue_lexicon_sha256']=sha(HERE/'merchant_lexicon.yaml')
m['scope']='Public data only; categorizer-only descriptors, not PDF evidence; no private roots opened.'
write(p,m)
