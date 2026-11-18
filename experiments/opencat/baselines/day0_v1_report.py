"""Day-0 numeric tables using frozen ranking and ledger-clustered percentile draws."""

import json,time

from collections import Counter,defaultdict

from pathlib import Path

import numpy as np

from experiments.opencat.eval.score import load_episodes,load_predictions

from experiments.opencat.eval.metrics import ranked

from experiments.opencat.eval.manifest import sha256

ROOT=Path('F:/projects/finance-models-data/opencat'); OUT=ROOT/'day0-v1'



def main(out: Path = OUT, report_path: Path = Path('reports/opencat/s0d-day0-v1.md')):

    OUT = out

    episodes=load_episodes(ROOT/'edev-v1/select/episodes.jsonl'); paths=[OUT/(s+'.jsonl') for s in ('rerank-0.6b','rerank-4b','tfidf','llm9b')]; systems=load_predictions(paths,episodes)

    shared=set.intersection(*(set(p) for p in systems.values())); ref=systems['rerank-4b']; result=[]

    slices={'all':lambda e:True,'k0':lambda e:e['k']==0,'k4':lambda e:e['k']==4,'canonical':lambda e:e['taxonomy_id'] in ('guide23-v1','schedc-v1','t2125-v1'),'native':lambda e:e['taxonomy_id'] not in ('guide23-v1','schedc-v1','t2125-v1'),'original':lambda e:not e['rename_of'],'renamed':lambda e:bool(e['rename_of']),'shared-ID':lambda e:e['episode_id'] in shared,'shared-ID/k0':lambda e:e['episode_id'] in shared and e['k']==0}

    for t in sorted({e['taxonomy_id'] for e in episodes}): slices[t]=lambda e,t=t:e['taxonomy_id']==t

    for s in sorted({e['source'] for e in episodes}): slices[s]=lambda e,s=s:e['source']==s

    def hits(e,p):

        order=ranked(p[e['episode_id']]); return [float(order[0]==e['gold_cat_id']),float(e['gold_cat_id'] in order[:3])]

    def stats(rows,p):

        keys=sorted({e['ledger_id'] for e in rows}); index={k:i for i,k in enumerate(keys)}; a=np.zeros((len(keys),5))

        for e in rows:

            i=index[e['ledger_id']]; a[i]+=np.array([1,*hits(e,p),*hits(e,ref)])

        rng=np.random.default_rng(20261116); draws=np.array([np.bincount(rng.integers(0,len(keys),len(keys)),minlength=len(keys))@a for _ in range(2000)])

        rates=draws[:,1:]/draws[:,:1]; point=a.sum(0); point=point[1:]/point[0]

        return dict(n=len(rows),ledgers=len(keys),top1=point[0],top3=point[1],ci95=np.quantile(rates[:,:2],[.025,.975],axis=0).T.tolist(),delta=point[0]-point[2],delta_ci95=np.quantile(rates[:,0]-rates[:,2],[.025,.975]).tolist(),delta_top3=point[1]-point[3],delta_top3_ci95=np.quantile(rates[:,1]-rates[:,3],[.025,.975]).tolist())

    lines=['# Day-0 edev-v1 select','',f'2026-11-16. Frozen select manifest `{sha256(ROOT/"edev-v1/select/manifest.json")}`; 5,120 episodes. E-test remains sealed.','', 'Eligible subsets per system; shared-ID is the intersection of all four systems. Top-1/recall@3 and 95% percentile CIs use 2,000 ledger-clustered draws (seed 20261116). Deltas are paired top-1 / recall@3 minus stock 4B on exactly the row IDs in that table row. Canonical includes renamed canonical twins; native includes native twins. Frozen eval ranking breaks score ties by cat_id.','', '| System | Slice | n | Top-1 [95% CI] | R@3 [95% CI] | Delta@1 vs 4B [95% CI], pp | Delta@3 vs 4B [95% CI], pp |','|---|---|---:|---|---|---|---|']

    def fmt(x,ci): return f'{100*x:.2f} [{100*ci[0]:.2f},{100*ci[1]:.2f}]'

    for system,pred in systems.items():

        for name,predicate in slices.items():

            rows=[e for e in episodes if predicate(e) and e['episode_id'] in pred and e['episode_id'] in ref]

            if not rows: continue

            r=stats(rows,pred); result.append(dict(system=system,slice=name,**r)); lines.append(f'| {system} | {name} | {r["n"]} | {fmt(r["top1"],r["ci95"][0])} | {fmt(r["top3"],r["ci95"][1])} | {fmt(r["delta"],r["delta_ci95"])} | {fmt(r["delta_top3"],r["delta_top3_ci95"])} |')

    positions=Counter(); first_positions=Counter(); labels=Counter(); taxonomy_labels=defaultdict(Counter); ties=0; unique=[]; spread=[]

    for e in episodes:

        p=systems['rerank-0.6b'][e['episode_id']]; scores=p['scores']; values=list(scores.values()); order=ranked(p); best=order[0]; first_positions[max(range(len(e['candidates'])),key=lambda i:scores[e['candidates'][i]['cat_id']])]+=1; positions[next(i for i,c in enumerate(e['candidates']) if c['cat_id']==best)]+=1; labels[best]+=1; taxonomy_labels[e['taxonomy_id']][best]+=1; ties+=values.count(max(values))>1; unique.append(len(set(values))); spread.append(max(values)-min(values))

    diag=dict(argmax_position_counts=dict(first_positions),frozen_tiebreak_position_counts=dict(positions),top_score_ties=ties,tie_fraction=ties/len(episodes),median_unique_scores=float(np.median(unique)),top10_predicted_labels=labels.most_common(10),score_spread_quantiles=dict(zip(['min','p25','median','p75','max'],np.quantile(spread,[0,.25,.5,.75,1]).tolist())))

    taxonomy_dominance={t:dict(label=c.most_common(1)[0][0],count=c.most_common(1)[0][1],n=sum(c.values())) for t,c in taxonomy_labels.items()}
    diag['taxonomy_top_label_counts']=taxonomy_dominance
    local_dominance=any(r['count']/r['n']>.5 for r in taxonomy_dominance.values())
    dominant=max(positions.values())/len(episodes)>.5 or labels.most_common(1)[0][1]/len(episodes)>.5; flat=np.median(spread)<1e-6

    lines+=['','## Runtime and scope']

    for path in paths:

        m=json.loads(path.with_suffix('.metadata.json').read_text()); lines.append(f'- {path.stem}: {m.get("seconds","unrecorded")} seconds; predictions SHA256 `{sha256(path)}`.')

    lines+=['- Timing scope: rerankers measure inference only (exclude weight loading); TF-IDF includes pool loading/fitting; 9B includes server startup. The provisional prefix TF-IDF fit took 1741.11s and is excluded from the final table. The abandoned full-batch 4B attempt is excluded.', '- TF-IDF/LR: per canonical taxonomy, all distinct text/label original k0 positives from the shuffled hash-stratified pilot mix; exact training/source counts and mix hash are in metadata. The LR fit is bounded at 300 iterations with actual iteration counters in metadata; labels absent from the fit receive zero score; no eval rows are fitted.','- Stock rerankers: bf16, frozen orientation A, max length 1024. 0.6B uses whole-episode candidate batches; 4B uses batches of 8 after an abandoned whole-episode attempt spilled 1.74 GB into shared GPU memory. Batch-dependent floating-point differences remain possible.', '- 9B: local b11972 Q4_K_M, seed-stratified 512-episode subset (8 per source/taxonomy/k/rename stratum), orientation A transaction query; existing H3 list-choice prompt. Three constrained choices support recall@3.','', '## 0.6B counts-only diagnostic',f'- First-position argmax counts (zero-based): `{dict(sorted(first_positions.items()))}`. Frozen cat_id tie-break prediction positions: `{dict(sorted(positions.items()))}`.',f'- Tied maxima: {ties}/{len(episodes)} ({ties/len(episodes):.2%}); median unique score count {np.median(unique):g}.',f'- Ten most predicted labels (stable category IDs, counts): `{labels.most_common(10)}`.',f'- Episode score-spread min/p25/median/p75/max: `{np.quantile(spread,[0,.25,.5,.75,1]).tolist()}`.',f'- Per-taxonomy most frequent label counts: `{taxonomy_dominance}`.',f'- Degenerate by majority label/position (global or within taxonomy) or median spread <1e-6: **{dominant or flat or local_dominance}** (global dominance={dominant}, taxonomy-local majority={local_dominance}, flat={flat}). This diagnostic describes this task, not general model quality.','', 'No new tests or full validation suite. Frozen eval modules were used for ranking/input contracts and the standard scorer; supplementary 95% intervals are computed from ledger sufficient statistics.']

    (OUT/'day0-tables.json').write_text(json.dumps(dict(rows=result,diagnostic=diag),indent=2)); report_path.write_text('\n'.join(lines)+'\n',encoding='utf-8')



if __name__=='__main__': main()

