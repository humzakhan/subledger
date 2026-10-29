"""Materialize the pre-frozen curated Q6 read; never open precision sample."""
from catv44_common import *
import heapq

def main() -> None:
    spec=json.loads((OUT/'contracts/q6_informational_review.json').read_text());anchor=Path(spec['anchor_root'])/'reports/review_rows.json'
    if sha(anchor)!=spec['anchor_sha256']:raise ValueError('Q6 anchor changed')
    old=json.loads(anchor.read_text());wanted={r['id'] for pool in old.values() for r in pool};found={};pool={s:[] for s in SPLITS}
    for path in sorted((OUT/'data').glob('*/*.jsonl')):
        with path.open(encoding='utf-8') as f:
            for line in f:
                r=json.loads(line);s=r['split']
                if r['id'] in wanted:found[r['id']]=r;continue
                rank=int.from_bytes(hashlib.sha256((str(spec['seed'])+'|q6-replacement|'+r['id']).encode()).digest(),'big')
                item=(-rank,r['id'],r)
                if len(pool[s])<40:heapq.heappush(pool[s],item)
                elif item>pool[s][0]:heapq.heapreplace(pool[s],item)
    result={};replaced={}
    for s in SPLITS:
        keep=[found[r['id']] for r in old[s] if r['id'] in found and found[r['id']]['split']==s]
        additions=[x[2] for x in sorted(pool[s],reverse=True)][:40-len(keep)]
        result[s]=keep+additions;replaced[s]=[r['id'] for r in additions]
        if len(result[s])!=40:raise ValueError('Q6 split count')
    write(OUT/'reports/review_rows.json',result)
    digest=sha(OUT/'reports/review_rows.json')
    write(OUT/'reports/review_sample.json',{'seed':spec['seed'],'rows_per_split':{s:len(v) for s,v in result.items()},'protocol':'curated informational anchor; not unbiased precision','sample_sha256':digest})
    lines=['# Q6 curated informational review','',f'Seed {spec["seed"]}; 40 rows per split. This anchored read is not an unbiased precision estimate. SHA-256 {digest}.','']
    for s,rows in result.items():
        lines+=['## '+s,'','| ID | Descriptor | Amount | Currency | L3 |','|---|---|---|---|---|']
        for r in rows:lines.append('| '+' | '.join(str(r[k]).replace('|','\\|') for k in ('id','descriptor','amount','currency','l3'))+' |')
        lines.append('')
    (OUT/'reports/review_sample.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    write(OUT/'reports/q6_anchor_receipt.json',{'seed':spec['seed'],'anchor_sha256':spec['anchor_sha256'],'final_sample_sha256':digest,'replacement_ids':replaced,'rows':240,'interpretation':'curated informational review, not unbiased precision; no independent precision sample read'})
    print('Q6 anchored replacements',{s:len(v) for s,v in replaced.items()},flush=True)

if __name__=='__main__':main()
