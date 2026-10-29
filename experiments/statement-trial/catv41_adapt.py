"""One-time authoring adapter: reuse v4 build and bounded baselines verbatim except explicit deltas."""
from pathlib import Path

HERE=Path(__file__).resolve().parent

def main():
    src=(HERE/'catv4_build.py').read_text()
    src=src.replace('from catv4_common import *','from catv41_common import *')
    src=src.replace("lookup=defaultdict(Counter);sample=", "lookup=defaultdict(Counter);macro=defaultdict(lambda:defaultdict(Counter));sample=")
    src=src.replace("c['n']+=1;c['covered']", "c['n']+=1;macro[s][r['l3']]['n']+=1;macro[s][r['l3']]['correct']+=int(p==r['l3']);c['covered']")
    src=src.replace("'accuracy_l3':v['correct_l3']/n", "'macro_l3':sum(c['correct']/c['n'] for c in macro[k].values())/len(macro[k]),'macro_l3_leaves':len(macro[k]),'accuracy_l3':v['correct_l3']/n")
    src=src.replace('len(sample[split])<30','len(sample[split])<40').replace('srng.randrange(n))<30','srng.randrange(n))<40')
    src=src.replace('30 rows per split','40 rows per split').replace('No human approval implied','Agent review pending')
    src=src.replace("lines=['# Fixed-seed review sample'", "write(OUT/'reports/review_rows.json',sample)\n    lines=['# Fixed-seed review sample'")
    src=src.replace('| Descriptor | L3 | Budget | Bookkeeping | Render operations |','| Row ID | Descriptor | L3 | Budget | Bookkeeping | Render operations |')
    src=src.replace('|---|---|---|---|---|','|---|---|---|---|---|---|')
    src=src.replace("vals=[r['descriptor']", "vals=[r['id'],r['descriptor']")
    src=src.replace("HERE.glob('catv4*.py')","HERE.glob('catv41*.py')")
    src=src.replace("text=norm_key(r['descriptor'])", "text=norm_key(r['descriptor'])\n    for pattern,leaf in [(r'netflix|spotify','streaming_subscription'),(r'microsoft.*365|adobe creative cloud','software_subscription'),(r'aws amazon web services|digitalocean','cloud_hosting'),(r'audible membership|kindle unlimited','digital_content')]:\n        if re.search(pattern,text) and re.search(r'payment|paiement',text):return leaf")
    src=src.replace("text=norm_key(r['descriptor'])", "text=norm_key(r['descriptor'])\n    if re.search(r'\\b(stm opus|presto transit|compass transit|mta nyct|ventra transit|clipper transit)\\b',text):return 'public_transit_facility_or_service'")
    begin=src.index('def predict_nonmerchant(')
    financial=src.index("    if re.search(r'payment thank you",begin)
    src=src[:begin]+"def predict_nonmerchant(r: dict) -> str|None:\n    from catv41_direct_identity import direct_key,train_direct_rules\n    text=norm_key(r['descriptor'])\n    direct=train_direct_rules().get(direct_key(r['descriptor']))\n    if direct:return direct\n"+src[financial:]
    # Existing parse handles common processors; add only the two new authored tokens.
    src=src.replace("return super().parse(descriptor)","descriptor=re.sub(r'CLOVER\\s*\\*\\s*','',descriptor,flags=re.I)\n        descriptor=re.sub(r'\\bTERM\\s+\\d+\\b','',descriptor,flags=re.I)\n        return super().parse(descriptor)")
    src=src.replace("descriptor=re.sub(r'CLOVER", "descriptor=re.sub(r'^(?:BILL PAYMENT |PREAUTHORIZED DEBIT |RECURRING PAYMENT |PAIEMENT FACTURE |PRÉLÈVEMENT AUTORISÉ |PAIEMENT RÉCURRENT )','',descriptor,flags=re.I)\n        descriptor=re.sub(r'\\bREF\\s+\\d+\\b','',descriptor,flags=re.I)\n        descriptor=re.sub(r'CLOVER")
    (HERE/'catv41_build.py').write_text(src)
    src=(HERE/'catv4_baselines.py').read_text().replace('from catv4_common import *','from catv41_common import *')
    src=src.replace("HERE.glob('catv4*.py')","HERE.glob('catv41*.py')")
    src=src.replace("result[s]=d;acc=", "per=Counter(truth);correct=Counter(t for t,h in zip(truth,p) if t==h)\n        d['macro_l3']=sum(correct[k]/n for k,n in per.items())/len(per)\n        d['macro_l3_leaves']=len(per)\n        result[s]=d;acc=")
    src=src.replace("'accuracy_l3':acc,'majority_rate'", "'accuracy_l3':acc,'macro_l3':sum(sum(t==h==k for t,h in zip(truth,sp))/count for k,count in per.items())/len(per),'macro_l3_leaves':len(per),'majority_rate'")
    # Add optional comparison mode without writing anything into v4.
    src=src.replace("if __name__=='__main__':main()", """if __name__=='__main__':
    import sys
    if '--v4' in sys.argv:
        from catv41_common import OUT as V41
        OUT=V41/'comparison_v4'
        OUT.mkdir(exist_ok=True);(OUT/'reports').mkdir(exist_ok=True)
        # Read original data through a link, outputs remain in the new root.
        for name in ('data','frozen_splits.json'):
            p=OUT/name
            if not p.exists():p.symlink_to(V4/name,target_is_directory=name=='data')
        (OUT/'reports/shard_sha256.json').write_bytes((V4/'reports/shard_sha256.json').read_bytes())
        SEED=202610274
    main()""")
    (HERE/'catv41_baselines.py').write_text(src)

if __name__=='__main__':main()
