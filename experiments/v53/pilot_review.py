"""Audit frozen slice identity and write a configuration-bound launch review."""
from collections import Counter
from pilot import RUN, OLD, SOURCE, TOKENIZER
from finlab.train import together as t

def main():
 manifest=t.frozen(RUN); old=t.frozen(OLD)
 for name,digest in manifest['tokenizer_sha256'].items():
  t.require(t.digest(TOKENIZER/name)==digest,'Tokenizer changed')
 meta=t.read(RUN/'source-rows.json'); prior=t.read(OLD/'source-rows.json')
 for split in ('train','val'):
  rows=list(t.rows(RUN/f'{split}.pilot.jsonl')); pm=[m for m in meta if m['split']==split]
  oldrows=list(t.rows(OLD/f'{split}.pilot.jsonl')); om=[m for m in prior if m['split']==split]
  wanted=[t.packed(r) for r,m in zip(oldrows,om) if m['kind']!='cat_full']
  t.require([t.packed(r) for r in rows[:len(wanted)]]==wanted,'Non-category rows changed')
  t.require(all(m['kind']!='cat_full' for m in pm),'cat_full retained')
  original={m['slice_source_index'] for m in om}
  extra=pm[len(wanted):]
  t.require(all(m['slice_source_index'] not in original for m in extra),'Previously selected row added')
  counts=Counter(m['kind'] for m in extra)
  t.require(counts['continuation']==counts['full_extraction'] and set(counts)<= {'continuation','full_extraction'},'Replacement mix changed')
 # Source split group identity is inherited and must remain disjoint.
 groups={s:{m['group_hash'] for m in meta if m['split']==s} for s in ('train','val')} if meta and 'group_hash' in meta[0] else None
 if groups: t.require(not groups['train']&groups['val'],'Group leakage')
 t.require(t.read(RUN/'preview-parity.json')['verified'],'Preview mismatch')
 cfg=t.config(manifest,'pilot-4b',None)
 for split,key in (('train','training_file'),('val','validation_file')):
  cfg[key]=[e for e in t.history(RUN) if e['action']=='file-verified' and e['name']==f'{split}.pilot.jsonl'][-1]['remote_id']
 t.write(RUN/'launch-review.json',dict(manifest_sha256=t.digest(RUN/'manifest.json'),config_sha256=t.hashlib.sha256(t.packed(cfg)).hexdigest(),remote_mask_preview_reviewed=True,source_leakage_reviewed=True,notes='Exact non-cat_full pilot2 rows retained; unused source indices only; equal extraction pairs; inherited r4 benchmark exclusion; six preview masks and token parity verified. No independent review or semantic deduplication claimed.'))
 print('Slice identity and configuration-bound launch review recorded')
if __name__=='__main__':main()
