import cProfile,pstats,json
from itertools import islice
from v33_deadline_build import *
policy=Descriptors(read(BASE/'plan.json')['seed'])
def run():
 for row in islice(records(BASE/'tasks/llm/train.jsonl'),100):
  if defects(row,policy):continue
  old=json.loads(row['messages'][-1]['content'])
  meta=artifact(row['source_id'],row['household'],'train',row['source_sha256'],row['input_format'])
  relabel(row,meta['dialect'],mapper(meta),policy.repair)
p=cProfile.Profile();p.runcall(run);pstats.Stats(p).sort_stats('cumulative').print_stats(18)
