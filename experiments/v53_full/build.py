"""Reuse frozen v52 screening pipeline; retain its selected rows, add continuation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v52'))
import build as b

def main():
    text=Path(b.__file__).read_text()
    required=("OUT = BASE / 'training/v52-20261029-r4'", "'cat_full':400", "'cat_full':40", "'continuation':1600", 'sample = rng.sample(buckets[k],n)', 'max(lengths)')
    if any(fragment not in text for fragment in required):
        raise ValueError('v52 builder contract changed; review adaptation before running')
    text=text.replace("OUT = BASE / 'training/v52-20261029-r4'","OUT = BASE / 'training/v53-full-20261029'")
    text=text.replace("'cat_full':400","'cat_full':0").replace("'continuation':1600","'continuation':2400").replace("'cat_full':40","'cat_full':0")
    text=text.replace("sample = rng.sample(buckets[k],n)", """
            old = read(BASE/'training/v52-20261029-r4/source-rows.json')
            wanted = [r['source_row'] for r in old if r['split']==split and r['kind']==k]
            indexed = {r[2]:r for r in buckets[k]}
            sample = [indexed[i] for i in wanted] if n else []
            if len(sample)<n:
                extra = sorted((digest(f'{SEED}:{split}:{r[2]}'),r) for r in buckets[k] if r[2] not in set(wanted))
                sample.extend(r for _,r in extra[:n-len(sample)])
            if len(sample)!=n: raise ValueError('retention/quota mismatch')
""")
    text=text.replace('max(lengths)','max(lengths,default=0)')
    text=text.replace("'version':'v5.2'","'version':'v5.3-full'")
    namespace={'__file__':b.__file__,'__name__':'v53_reused_builder'}
    exec(compile(text,b.__file__,'exec'),namespace)
    namespace['main']()
if __name__=='__main__': main()
