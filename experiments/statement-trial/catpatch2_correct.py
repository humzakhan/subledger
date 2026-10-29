"""Single validation-diagnosed integrity correction, before training or final inference."""
from catpatch2_build import ROOT,HERE,SPLITS,lines,seed
from normalize import normalize,MOJIBAKE
from smoke_common import write,sha
import json,random,time
from collections import Counter

def main():
    start=time.monotonic();catalog=json.loads((ROOT/'brands.json').read_text())
    reserved={normalize(a) for b in catalog['brands'] if b['split']!='train' for a in b['aliases']}
    train=set();counts=Counter();cues=json.loads((ROOT/'cues.json').read_text())
    cues={c:[s.replace('Â','â') for s in cc] for c,cc in cues.items()};write(ROOT/'cues.json',cues)
    for split in SPLITS:
        p=ROOT/'tasks/categorizer'/f'{split}.jsonl';tmp=p.with_suffix('.correcting')
        with p.open('rb') as src,tmp.open('wb') as dst:
            for raw in src:
                r=json.loads(raw)
                if not r.get('merchant_id'):dst.write(raw);continue
                values=[r['descriptor'],*r['descriptor_variants']];out=[]
                for value in values:
                    s=value.replace('Â','â')
                    if s!=value:counts[split+':valid_circumflex_case_repair']+=1
                    if split=='train' and normalize(s) in reserved:
                        s=r['canonical_merchant'];counts['train:held_alias_collision_repair']+=1
                    if split!='train' and normalize(s) in train:
                        base=r['canonical_merchant']
                        s=base if r['name_tier']!='cued' else base+' '+random.Random(seed(r['id'],'collision-repair')).choice(cues[r['label']])
                        counts[split+':descriptor_collision_repair']+=1
                    if MOJIBAKE.search(s):raise ValueError(('unrepaired encoding',split,r['id']))
                    if split=='train':train.add(normalize(s))
                    elif normalize(s) in train:raise ValueError(('unrepaired descriptor collision',split,r['id']))
                    out.append(s)
                r['descriptor']=out[0];r['descriptor_variants']=out[1:]
                dst.write((json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n').encode())
        tmp.replace(p);print('corrected',split,dict(counts),flush=True)
    manifest=json.loads((ROOT/'manifest.json').read_text())
    manifest['output_hashes']={s:sha(ROOT/'tasks/categorizer'/f'{s}.jsonl') for s in SPLITS}
    manifest['code_hashes'].update({p.name:sha(p) for p in (HERE/'catpatch2_build.py',HERE/'catpatch2_correct.py')})
    manifest['correction']={'round':1,'basis':'train/val-only correction_val_diagnostics.json; no model, probe, F3 or external evaluation/errors inspected','changes':'valid uppercase Â -> lowercase â in merchant descriptors; reserve heldout alias keys against train truncation; emit full own identity for collisions','counts':dict(counts)}
    write(ROOT/'manifest.json',manifest)
    write(ROOT/'reports/correction.json',{'round':1,'counts':counts,'wall_seconds':time.monotonic()-start,'val_diagnostics_sha256':sha(ROOT/'reports/correction_val_diagnostics.json'),'no_further_fix_rounds':True})
if __name__=='__main__':main()
