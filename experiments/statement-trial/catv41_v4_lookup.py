"""Read-only v4 full-population lookup macro comparison, outputs only in v4.1."""
from catv41_common import *
from catv4_build import Predictor
from collections import Counter,defaultdict
import time

def main():
    start=time.time();native=Path('/home/humza/tickmark-train/categorizer-v4/train_visible.sqlite')
    if sha(native)!=sha(V4/'train_visible.sqlite'):raise ValueError('native index receipt mismatch')
    pred=Predictor(native);out={}
    for split in SPLITS:
        per=defaultdict(Counter);n=correct=0
        for p in sorted((V4/'data'/split).glob('*.jsonl')):
            with p.open() as f:
                for line in f:
                    r=json.loads(line);guess,_=pred.predict(r);ok=guess==r['l3']
                    n+=1;correct+=ok;per[r['l3']]['n']+=1;per[r['l3']]['correct']+=ok
        out[split]={'n':n,'accuracy_l3':correct/n,'macro_l3':sum(c['correct']/c['n'] for c in per.values())/len(per),
          'macro_l3_leaves':len(per),'per_l3':dict(per)}
        print('v4 lookup',split,n,out[split]['accuracy_l3'],out[split]['macro_l3'],flush=True)
    pred.lookup.close();write(OUT/'comparison_v4/reports/lookup_macro.json',{'splits':out,'wall_seconds':time.time()-start,
      'source':'unchanged v4 Predictor on original v4 index/data; complete population; abstentions incorrect'})

if __name__=='__main__':main()
