"""Post-training download/convert reuse. Never creates a training job or server."""
import sys
import shutil
from pathlib import Path
from finlab.train import together as t
RUN=Path('F:/projects/finance-models-data/training/v53-full-20261029')

def download(kind):
 t.require(kind in ('adapter','merged'),'Unknown artifact')
 t.frozen(RUN)
 mh=t.digest(RUN/'manifest.json')
 events=t.history(RUN)
 jobs=[e for e in events if e['action']=='job-created' and e.get('job')=='full-4b']
 t.require(len(jobs)==1 and jobs[0]['manifest']==mh,'Ambiguous job or changed manifest')
 intent=[e for e in events if e['action']=='launch-intent']
 t.require(len(intent)==1 and intent[0]['manifest']==mh and intent[0]['config_sha256']==t.digest(RUN/'launch-config.json'),'Launch identity changed')
 t.require(shutil.disk_usage(RUN).free>=80*1024**3,'Download requires 80 GiB free')
 target=RUN/f'full-4b-{kind}.tar.zst'
 with t.lock(RUN), t.client() as sdk:
  t.require(str(sdk.fine_tuning.retrieve(jobs[0]['remote_id']).status).lower()=='completed','Job incomplete')
  with sdk.fine_tuning.with_streaming_response.content(ft_id=jobs[0]['remote_id'],checkpoint=kind) as response, target.open('xb') as out:
   size=0
   for chunk in response.iter_bytes():
    size+=len(chunk); t.require(size<=40*1024**3,'Artifact exceeds bound'); out.write(chunk)
  t.event(RUN,'downloaded',job='full-4b',checkpoint=kind,sha256=t.digest(target),bytes=size,manifest=mh)
 return {'downloaded':target.name}

def main(stage):
 t.require(stage in ('download','convert'),'download/convert only')
 t.require(any(e['action']=='job-created' and e.get('job')=='full-4b' for e in t.history(RUN)),'No completed full job recorded')
 path=Path(__file__).resolve().parents[1]/'v53'/f'pilot_{stage}.py'
 text=path.read_text().replace('from pilot import RUN','')
 if stage=='download':
  text=text.replace('pilot-4b','full-4b').replace("True,True,'4',None,kind,False","False,True,'20',None,kind,False")
  text=text.replace("t.network('download',RUN,'full-4b',False,True,'20',None,kind,False)","download(kind)")
  # Current adapter archive omits model config; mirror metadata comes from merged.
  text=text.replace("'adapter_model.safetensors','config.json','tokenizer.json'", "'adapter_model.safetensors','tokenizer.json'")
  text=text.replace("t.require(not output.exists(), 'Refuse overwrite during extraction')", "if output.exists():\n                    with tar.extractfile(member) as existing:\n                        t.require(t.hashlib.file_digest(existing, 'sha256').hexdigest()==t.digest(output), 'Existing extraction differs')\n                    found.add(name)\n                    continue")
 else: text=text.replace('pilot-f16.gguf','full-f16.gguf')
 namespace={'RUN':RUN,'download':download,'__name__':'postrun_reused','__file__':str(path)}
 exec(compile(text,str(path),'exec'),namespace)
 namespace['main']()

if __name__=='__main__': main(sys.argv[1])
