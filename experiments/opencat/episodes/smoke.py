"""Fictional invariant checks plus sealed-builder fixture, never sealed input."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch
from experiments.opencat.episodes.build import enrich, episodes, write_set
from experiments.opencat.map.build import VendorKeys
from experiments.opencat.etest.build import build, overlap_count
from experiments.opencat.pairs.build import mine
from experiments.opencat.eval.score import load_episodes

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    cats=[dict(cat_id='a',label='Fiction supplies',description='Made up materials'),dict(cat_id='b',label='Fiction fees',description='Made up charges')]
    rows=[dict(source='toronto',jurisdiction='FICTION',ledger_unit='Fiction unit',date='2026-01-01',row_id=str(i),vendor_raw='Fiction Marmot LLC',amount=str(10+i*10),native_label=cats[i%2]['label'],mapped=dict(guide23='a',schedc='a',t2125='a')) for i in range(3)]
    ordered=enrich(list(reversed(rows)),VendorKeys({}))
    with patch('experiments.opencat.episodes.build.taxonomy',return_value=cats):
        eps=list(episodes(ordered,'guide23',k=4))
        assert [e['memory']['vendor_seen_count'] for e in eps]==[0,1,2]
        assert [len(e['examples']) for e in eps]==[0,1,2]
        assert eps[0]['memory']['amount_zscore']==0 and eps[2]['memory']['amount_zscore']==3
        # Changing every future field cannot change the first episode or memory.
        changed=[dict(r) for r in ordered];changed[2]['amount']='900000'
        assert list(episodes(changed,'guide23',k=4))[0]==eps[0]
        assert len(list(mine(eps[0])))==2
        write_set(a.out/'episodes',eps)
        assert len(load_episodes(a.out/'episodes/episodes.jsonl'))==3
        fixture=a.out/'fictional-toronto.jsonl';fixture.write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
        class FictionMapper:
            def __init__(self,*args): self.data={'version':'fiction-v2'}
            def apply(self,*args): return dict(guide23='a',schedc='a',t2125='a')
        with patch('experiments.opencat.etest.build.Mapper',FictionMapper),patch('experiments.opencat.etest.build.taxonomy',return_value=cats):
            report=build(fixture,a.out/'etest',fixture=True,cap=3)
        assert report['unseen_taxonomy_na'] is True
        assert overlap_count(cats,[[cats[0]]])==(1,2) # exactly 50% is applicable
    print(json.dumps(dict(assertions=9,fictional_episodes=3,etest_episodes=report['main']['episodes'])))

if __name__=='__main__': main()
